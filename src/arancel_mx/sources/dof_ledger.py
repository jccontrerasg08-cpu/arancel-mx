"""Versioned, tamper-evident ledger primitives for daily SIDOF discovery.

Events are hash chained and appended under an inter-process lock. The local
filesystem provides fsync durability; CI artifacts remain transport/backup only.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from filelock import FileLock

GENESIS = "0" * 64
VALID_STATUSES = {"complete", "degraded", "failed"}


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class DiscoveryEvent:
    day: str
    status: str
    editions: tuple[str, ...]
    notes: tuple[Mapping[str, Any], ...]
    failures: tuple[Mapping[str, str], ...]
    previous_hash: str
    event_hash: str

    @property
    def is_complete(self) -> bool:
        # Earlier watcher versions recorded an empty title on complete days.
        return self.status == "complete" and all(
            note.get("title") != "" or self._has_index_evidence(note)
            for note in self.notes
        )

    @staticmethod
    def _has_index_evidence(note: Mapping[str, Any]) -> bool:
        evidence = note.get("index_heading")
        if not isinstance(evidence, Mapping):
            return False
        url, digest = evidence.get("url"), evidence.get("sha256")
        return (
            isinstance(url, str)
            and url.startswith("https://dof.gob.mx/index.php?")
            and isinstance(digest, str)
            and len(digest) == 64
            and all(character in "0123456789abcdef" for character in digest)
        )

    @classmethod
    def create(
        cls, *, day: date, status: str, editions: Iterable[str],
        notes: Iterable[Mapping[str, Any]], failures: Iterable[Mapping[str, str]],
        previous_hash: str,
    ) -> "DiscoveryEvent":
        if status not in VALID_STATUSES:
            raise ValueError(f"unsupported discovery status: {status}")
        payload: dict[str, Any] = {
            "day": day.isoformat(),
            "status": status,
            "editions": sorted(set(editions)),
            "notes": sorted((dict(n) for n in notes), key=lambda n: (str(n.get("cod_nota", "")), str(n.get("sha256", "")))),
            "failures": sorted((dict(f) for f in failures), key=lambda f: (f.get("edition", ""), f.get("error", ""))),
            "previous_hash": previous_hash,
        }
        return cls(
            day=payload["day"], status=status, editions=tuple(payload["editions"]),
            notes=tuple(payload["notes"]), failures=tuple(payload["failures"]),
            previous_hash=previous_hash, event_hash=_digest(payload),
        )

    def payload(self) -> dict[str, Any]:
        return {
            "day": self.day, "status": self.status, "editions": list(self.editions),
            "notes": [dict(n) for n in self.notes], "failures": [dict(f) for f in self.failures],
            "previous_hash": self.previous_hash,
        }

    def to_record(self) -> dict[str, Any]:
        return {**self.payload(), "event_hash": self.event_hash}


class DiscoveryLedger:
    """Validate, append and recover SIDOF day events without skipping gaps."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @property
    def lock_path(self) -> Path:
        return self.path.with_name(self.path.name + ".lock")

    def read(self) -> list[DiscoveryEvent]:
        with FileLock(str(self.lock_path)):
            return self._read_unlocked()

    def _read_unlocked(self) -> list[DiscoveryEvent]:
        if not self.path.exists():
            return []
        events: list[DiscoveryEvent] = []
        previous = GENESIS
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                record = json.loads(line)
                payload: dict[str, Any] = {
                    k: record[k]
                    for k in ("day", "status", "editions", "notes", "failures", "previous_hash")
                }
                day = date.fromisoformat(payload["day"])
                if payload["status"] not in VALID_STATUSES:
                    raise ValueError("invalid status")
                if payload["previous_hash"] != previous:
                    raise ValueError("broken hash-chain predecessor")
                expected = _digest(payload)
                if record.get("event_hash") != expected:
                    raise ValueError("event hash mismatch")
                event = DiscoveryEvent(
                    day=day.isoformat(),
                    status=cast(str, payload["status"]),
                    editions=tuple(cast(list[str], payload["editions"])),
                    notes=tuple(cast(list[Mapping[str, Any]], payload["notes"])),
                    failures=tuple(cast(list[Mapping[str, str]], payload["failures"])),
                    previous_hash=previous,
                    event_hash=expected,
                )
            except Exception as exc:
                raise ValueError(f"invalid discovery ledger line {line_number}: {exc}") from exc
            events.append(event)
            previous = event.event_hash
        return events

    def append(
        self, *, day: date, status: str, editions: Iterable[str] = (),
        notes: Iterable[Mapping[str, Any]] = (), failures: Iterable[Mapping[str, str]] = (),
    ) -> DiscoveryEvent:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Serialize read/chain-head/write across processes. This prevents two
        # scheduled/manual workers from forking the hash chain from one head.
        with FileLock(str(self.lock_path)):
            events = self._read_unlocked()
            event = DiscoveryEvent.create(
                day=day, status=status, editions=editions, notes=notes, failures=failures,
                previous_hash=events[-1].event_hash if events else GENESIS,
            )
            encoded = (
                json.dumps(event.to_record(), ensure_ascii=False, sort_keys=True) + "\n"
            ).encode("utf-8")
            # Append only the new event; do not rewrite the entire history on
            # every poll. fsync makes the append durable on the local filesystem.
            with self.path.open("ab") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            directory_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        return event

    def confirmed_checkpoint(self) -> date | None:
        """Return the newest contiguous complete day; never cross a missing/failed day."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Serialize chain-head selection and append across processes.
        with FileLock(str(self.lock_path)):
            events = self._read_unlocked()
            event = DiscoveryEvent.create(
                day=day, status=status, editions=editions, notes=notes, failures=failures,
                previous_hash=events[-1].event_hash if events else GENESIS,
            )
            encoded = (
                json.dumps(event.to_record(), ensure_ascii=False, sort_keys=True) + "\n"
            ).encode("utf-8")
            # Append only the new event instead of rewriting the complete history.
            with self.path.open("ab") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            directory_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        return eventr-evident ledger primitives for daily SIDOF discovery.

Events are hash chained and appended under an inter-process lock. The local
filesystem provides fsync durability; CI artifacts remain transport/backup only.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from filelock import FileLock

GENESIS = "0" * 64
VALID_STATUSES = {"complete", "degraded", "failed"}


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


@dataclass(frozen=True)
class DiscoveryEvent:
    day: str
    status: str
    editions: tuple[str, ...]
    notes: tuple[Mapping[str, Any], ...]
    failures: tuple[Mapping[str, str], ...]
    previous_hash: str
    event_hash: str

    @property
    def is_complete(self) -> bool:
        # Earlier watcher versions recorded an empty title on complete days.
        return self.status == "complete" and all(
            note.get("title") != "" or self._has_index_evidence(note)
            for note in self.notes
        )

    @staticmethod
    def _has_index_evidence(note: Mapping[str, Any]) -> bool:
        evidence = note.get("index_heading")
        if not isinstance(evidence, Mapping):
            return False
        url, digest = evidence.get("url"), evidence.get("sha256")
        return (
            isinstance(url, str)
            and url.startswith("https://dof.gob.mx/index.php?")
            and isinstance(digest, str)
            and len(digest) == 64
            and all(character in "0123456789abcdef" for character in digest)
        )

    @classmethod
    def create(
        cls, *, day: date, status: str, editions: Iterable[str],
        notes: Iterable[Mapping[str, Any]], failures: Iterable[Mapping[str, str]],
        previous_hash: str,
    ) -> "DiscoveryEvent":
        if status not in VALID_STATUSES:
            raise ValueError(f"unsupported discovery status: {status}")
        payload: dict[str, Any] = {
            "day": day.isoformat(),
            "status": status,
            "editions": sorted(set(editions)),
            "notes": sorted((dict(n) for n in notes), key=lambda n: (str(n.get("cod_nota", "")), str(n.get("sha256", "")))),
            "failures": sorted((dict(f) for f in failures), key=lambda f: (f.get("edition", ""), f.get("error", ""))),
            "previous_hash": previous_hash,
        }
        return cls(
            day=payload["day"], status=status, editions=tuple(payload["editions"]),
            notes=tuple(payload["notes"]), failures=tuple(payload["failures"]),
            previous_hash=previous_hash, event_hash=_digest(payload),
        )

    def payload(self) -> dict[str, Any]:
        return {
            "day": self.day, "status": self.status, "editions": list(self.editions),
            "notes": [dict(n) for n in self.notes], "failures": [dict(f) for f in self.failures],
            "previous_hash": self.previous_hash,
        }

    def to_record(self) -> dict[str, Any]:
        return {**self.payload(), "event_hash": self.event_hash}


class DiscoveryLedger:
    """Validate, append and recover SIDOF day events without skipping gaps."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @property
    def lock_path(self) -> Path:
        return self.path.with_name(self.path.name + ".lock")

    def read(self) -> list[DiscoveryEvent]:
        with FileLock(str(self.lock_path)):
            return self._read_unlocked()

    def _read_unlocked(self) -> list[DiscoveryEvent]:
        if not self.path.exists():
            return []
        events: list[DiscoveryEvent] = []
        previous = GENESIS
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                record = json.loads(line)
                payload: dict[str, Any] = {
                    k: record[k]
                    for k in ("day", "status", "editions", "notes", "failures", "previous_hash")
                }
                day = date.fromisoformat(payload["day"])
                if payload["status"] not in VALID_STATUSES:
                    raise ValueError("invalid status")
                if payload["previous_hash"] != previous:
                    raise ValueError("broken hash-chain predecessor")
                expected = _digest(payload)
                if record.get("event_hash") != expected:
                    raise ValueError("event hash mismatch")
                event = DiscoveryEvent(
                    day=day.isoformat(),
                    status=cast(str, payload["status"]),
                    editions=tuple(cast(list[str], payload["editions"])),
                    notes=tuple(cast(list[Mapping[str, Any]], payload["notes"])),
                    failures=tuple(cast(list[Mapping[str, str]], payload["failures"])),
                    previous_hash=previous,
                    event_hash=expected,
                )
            except Exception as exc:
                raise ValueError(f"invalid discovery ledger line {line_number}: {exc}") from exc
            events.append(event)
            previous = event.event_hash
        return events

    def append(
        self, *, day: date, status: str, editions: Iterable[str] = (),
        notes: Iterable[Mapping[str, Any]] = (), failures: Iterable[Mapping[str, str]] = (),
    ) -> DiscoveryEvent:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Serialize read/chain-head/write across processes. This prevents two
        # scheduled/manual workers from forking the hash chain from one head.
        with FileLock(str(self.lock_path)):
            events = self._read_unlocked()
            event = DiscoveryEvent.create(
                day=day, status=status, editions=editions, notes=notes, failures=failures,
                previous_hash=events[-1].event_hash if events else GENESIS,
            )
            encoded = (
                json.dumps(event.to_record(), ensure_ascii=False, sort_keys=True) + "\n"
            ).encode("utf-8")
            # Append only the new event; do not rewrite the entire history on
            # every poll. fsync makes the append durable on the local filesystem.
            with self.path.open("ab") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            directory_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        return event

    def confirmed_checkpoint(self) -> date | None:
        """Return the newest contiguous complete day; never cross a missing/failed day."""
        events = self.read()
        if not events:
            return None
        # The last event for a date is its current discovery outcome. Earlier
        # attempts remain in the hash chain for audit/replay, while a successful
        # retry can close a previously degraded day without rewriting history.
        latest_by_day: dict[str, DiscoveryEvent] = {}
        for event in events:
            latest_by_day[event.day] = event

        checkpoint: date | None = None
        for day_text in sorted(latest_by_day):
            current = date.fromisoformat(day_text)
            event = latest_by_day[day_text]
            if not event.is_complete:
                break
            if checkpoint is not None and current != checkpoint + timedelta(days=1):
                break
            checkpoint = current
        return checkpoint
