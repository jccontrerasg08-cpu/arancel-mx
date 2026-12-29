"""Versioned, tamper-evident ledger primitives for daily SIDOF discovery.

The ledger is an append-only JSONL stream. Events are hash chained and appended
under an inter-process lock with fsync on the file and parent directory. This
protects local writes; persistence across CI runners requires external storage.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping, cast

from filelock import FileLock

GENESIS = "0" * 64
LEDGER_SCHEMA_VERSION = 1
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
    schema_version: int = LEDGER_SCHEMA_VERSION

    @property
    def is_complete(self) -> bool:
        # Earlier watcher versions recorded an empty title on complete days.
        return self.status == "complete" and all(
            (
                isinstance(note.get("title"), str)
                and bool(note["title"].strip())
            )
            or self._has_index_evidence(note)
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
            "schema_version": LEDGER_SCHEMA_VERSION,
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
            schema_version=LEDGER_SCHEMA_VERSION,
        )

    def payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "day": self.day, "status": self.status, "editions": list(self.editions),
            "notes": [dict(n) for n in self.notes], "failures": [dict(f) for f in self.failures],
            "previous_hash": self.previous_hash,
        }
        if self.schema_version == LEDGER_SCHEMA_VERSION:
            payload = {"schema_version": self.schema_version, **payload}
        return payload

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
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self.lock_path)):
            return self._read_unlocked()

    def _read_unlocked(self) -> list[DiscoveryEvent]:
        if not self.path.exists():
            return []
        events: list[DiscoveryEvent] = []
        previous = GENESIS
        legacy_fields = {
            "day", "status", "editions", "notes", "failures",
            "previous_hash", "event_hash",
        }
        versioned_fields = legacy_fields | {"schema_version"}
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError("record must be an object")
                schema_version = record.get("schema_version", 0)
                if type(schema_version) is not int or schema_version not in {0, LEDGER_SCHEMA_VERSION}:
                    raise ValueError(f"unsupported ledger schema version: {schema_version!r}")
                expected_fields = versioned_fields if schema_version else legacy_fields
                if set(record) != expected_fields:
                    raise ValueError("record fields do not match the versioned ledger schema")
                payload: dict[str, Any] = {
                    k: record[k]
                    for k in ("day", "status", "editions", "notes", "failures", "previous_hash")
                }
                if schema_version:
                    payload = {"schema_version": schema_version, **payload}
                day_text = payload["day"]
                if not isinstance(day_text, str):
                    raise ValueError("day must be an ISO date string")
                day = date.fromisoformat(day_text)
                if day.isoformat() != day_text:
                    raise ValueError("day must use canonical ISO date format")
                status = payload["status"]
                if not isinstance(status, str) or status not in VALID_STATUSES:
                    raise ValueError("invalid status")
                editions = payload["editions"]
                if not isinstance(editions, list) or any(not isinstance(item, str) for item in editions):
                    raise ValueError("editions must be a list of strings")
                notes = payload["notes"]
                if not isinstance(notes, list) or any(not isinstance(item, dict) for item in notes):
                    raise ValueError("notes must be a list of objects")
                failures = payload["failures"]
                if not isinstance(failures, list) or any(
                    not isinstance(item, dict)
                    or any(not isinstance(key, str) or not isinstance(value, str) for key, value in item.items())
                    for item in failures
                ):
                    raise ValueError("failures must be a list of string-valued objects")
                if payload["previous_hash"] != previous:
                    raise ValueError("broken hash-chain predecessor")
                expected = _digest(payload)
                if record["event_hash"] != expected:
                    raise ValueError("event hash mismatch")
                event = DiscoveryEvent(
                    day=day.isoformat(),
                    status=status,
                    editions=tuple(editions),
                    notes=tuple(cast(list[Mapping[str, Any]], notes)),
                    failures=tuple(cast(list[Mapping[str, str]], failures)),
                    previous_hash=previous,
                    event_hash=expected,
                    schema_version=schema_version,
                )
            except Exception as exc:
                raise ValueError(f"invalid discovery ledger line {line_number}: {exc}") from exc
            events.append(event)
            previous = event.event_hash
        return events

    def merge_extension(self, incoming_path: Path) -> int:
        """Atomically merge a verified append-only ledger snapshot.

        The incoming chain must contain the current chain as an exact event-hash
        prefix. Replays are idempotent; truncation, divergence and tampering fail
        closed. This is intended for a separate, low-privilege ledger-writer job.
        """
        incoming_path = Path(incoming_path)
        if incoming_path.resolve() == self.path.resolve():
            raise ValueError("incoming and current discovery ledgers must be different files")
        incoming_bytes = incoming_path.read_bytes()
        with tempfile.TemporaryDirectory() as temporary_dir:
            snapshot_path = Path(temporary_dir) / "incoming.jsonl"
            snapshot_path.write_bytes(incoming_bytes)
            incoming_events = DiscoveryLedger(snapshot_path).read()
        if incoming_bytes and not incoming_bytes.endswith(b"\n"):
            raise ValueError("incoming discovery ledger must end with a newline")

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self.lock_path)):
            current_events = self._read_unlocked()
            current_hashes = [event.event_hash for event in current_events]
            incoming_hashes = [event.event_hash for event in incoming_events]
            if len(incoming_hashes) < len(current_hashes):
                raise ValueError("incoming discovery ledger would truncate the durable ledger")
            if incoming_hashes[:len(current_hashes)] != current_hashes:
                raise ValueError("incoming discovery ledger does not extend the durable hash chain")
            appended = len(incoming_hashes) - len(current_hashes)
            if appended == 0:
                return 0

            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent,
            )
            try:
                if not self.path.exists():
                    os.close(os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o666))
                os.fchmod(descriptor, self.path.stat().st_mode & 0o777)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(incoming_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary_name, self.path)
                directory_fd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            finally:
                try:
                    os.unlink(temporary_name)
                except FileNotFoundError:
                    pass
        return appended

    def append(
        self, *, day: date, status: str, editions: Iterable[str] = (),
        notes: Iterable[Mapping[str, Any]] = (), failures: Iterable[Mapping[str, str]] = (),
    ) -> DiscoveryEvent:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Serialize chain-head selection and append across processes. This prevents
        # concurrent scheduled/manual workers from forking the hash chain.
        with FileLock(str(self.lock_path)):
            events = self._read_unlocked()
            event = DiscoveryEvent.create(
                day=day, status=status, editions=editions, notes=notes, failures=failures,
                previous_hash=events[-1].event_hash if events else GENESIS,
            )
            encoded = (
                json.dumps(event.to_record(), ensure_ascii=False, sort_keys=True) + "\n"
            ).encode("utf-8")
            # Replace atomically so a short write or process crash cannot leave
            # a truncated JSONL tail that makes the ledger permanently unreadable.
            existing = self.path.read_bytes() if self.path.exists() else b""
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent,
            )
            try:
                # mkstemp creates 0600; keep the ledger's permissions. A new ledger
                # gets the process umask, as a plain open() would have given it.
                if not self.path.exists():
                    os.close(os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o666))
                os.fchmod(descriptor, self.path.stat().st_mode & 0o777)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(existing)
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary_name, self.path)
                directory_fd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            finally:
                try:
                    os.unlink(temporary_name)
                except FileNotFoundError:
                    pass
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
