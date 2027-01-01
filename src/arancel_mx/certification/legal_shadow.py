"""Independent integrity checks for legal-automation shadow reports.

This module verifies accounting and provenance only. It is not a legal review,
a dataset certification, or permission to publish.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping
from urllib.parse import parse_qs, urlsplit

from arancel_mx.sources.dof_edition_catalog import (
    DOF_EDITION_CATALOG_URL,
    MAX_EDITION_CATALOG_BYTES,
    DofEdition,
    parse_edition_catalog,
)
from arancel_mx.sources.dof_index import DOF_EDITION_NAMES, parse_edition_index
from arancel_mx.sources.dof_ledger import DiscoveryEvent, DiscoveryLedger
from arancel_mx.sources.http import decode_official_text
from arancel_mx.sources.sidof import SIDOF_DAY_MAX_BYTES, is_tariff_relevant, notes_by_date_url, parse_notes

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_OPERATION_ID = re.compile(r"^op-[0-9a-f]{64}$")
_OUTCOME_STATES = frozenset({"applied", "future", "out_of_scope", "blocked"})


def deterministic_fingerprint(inputs: Mapping[str, Any]) -> str:
    """Fingerprint source/parser/schema/config inputs without timestamps or secrets."""
    if not inputs:
        raise ValueError("fingerprint inputs cannot be empty")
    canonical = json.dumps(dict(inputs), ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _note_ids(values: Iterable[object]) -> list[int]:
    identifiers: list[int] = []
    for note in values:
        if type(note) is not int or note <= 0:
            raise ValueError("invalid note ID in DOF discovery coverage")
        identifiers.append(note)
    return identifiers


def _heading_receipts(value: object, checked_days: set[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ValueError("invalid DOF index heading receipts")
    receipts = []
    editions = set()
    seen_ids: set[int] = set()
    for row in value:
        if not isinstance(row, Mapping):
            raise ValueError("invalid DOF index heading receipt")
        day, edition = row.get("date"), row.get("edition")
        url, digest, ids = row.get("url"), row.get("sha256"), row.get("ids")
        charset = row.get("charset")
        if (not isinstance(day, str) or day not in checked_days or edition not in ("MAT", "VES", "EXT")
                or not isinstance(url, str) or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
                or not isinstance(ids, list)
                or (charset is not None and (not isinstance(charset, str) or not charset))):
            raise ValueError("invalid DOF index heading receipt")
        parsed = urlsplit(url)
        year, month, day_of_month = day.split("-")
        if (parsed.scheme, parsed.netloc, parsed.path, parse_qs(parsed.query), parsed.fragment) != (
            "https", "dof.gob.mx", "/index.php",
            {"year": [year], "month": [month], "day": [day_of_month], "edicion": [edition]}, "",
        ):
            raise ValueError("DOF index heading receipt URL differs from its date or edition")
        note_ids = _note_ids(ids)
        if (day, edition) in editions or len(note_ids) != len(set(note_ids)) or seen_ids.intersection(note_ids):
            raise ValueError("duplicate DOF index heading receipt")
        editions.add((day, edition))
        seen_ids.update(note_ids)
        receipts.append({
            "date": day, "edition": edition, "url": url, "sha256": digest, "ids": sorted(note_ids),
            **({"charset": charset} if charset is not None else {}),
        })
    return sorted(receipts, key=lambda receipt: (receipt["date"], receipt["edition"]))


def _check_heading_evidence(receipt: Mapping[str, Any], evidence_dir: Path) -> tuple[list[int], str | None]:
    try:
        content = (evidence_dir / receipt["sha256"]).read_bytes()
    except FileNotFoundError:
        return [], "missing_index"
    except OSError:
        return [], "unreadable_index"
    if hashlib.sha256(content).hexdigest() != receipt["sha256"]:
        return [], "index_sha256_mismatch"
    try:
        html = decode_official_text(content, charset=receipt.get("charset"))
        index = parse_edition_index(html, date.fromisoformat(receipt["date"]), receipt["edition"])
    except (ValueError, LookupError):
        return [], "invalid_index_identity_or_encoding"
    if not set(receipt["ids"]).issubset(index.confirmed_heading_ids()):
        return [], "unconfirmed_heading_ids"
    return sorted(index.note_links), None


def _reviewed_operation_ids(
    instruments: Iterable[Mapping[str, Any]],
) -> tuple[dict[int, set[str]], dict[int, str]]:
    reviewed: dict[int, set[str]] = {}
    blocked: dict[int, str] = {}
    used_ids: set[str] = set()
    for item in instruments:
        if not isinstance(item, Mapping):
            raise ValueError("invalid reviewed instrument record")
        keys = set(item)
        if keys not in (
            {"note_id", "operation_ids"},
            {"note_id", "operation_ids", "disposition"},
            {"note_id", "operation_ids", "disposition", "reason"},
        ):
            raise ValueError("invalid reviewed instrument record")
        note_id, = _note_ids([item["note_id"]])
        ids = item["operation_ids"]
        disposition = item.get("disposition", "operations")
        reason = item.get("reason")
        blocked_reason: str | None = None
        if disposition not in ("operations", "no_change", "blocked"):
            raise ValueError(f"invalid reviewed disposition for DOF note {note_id}")
        if disposition == "blocked":
            if not isinstance(reason, str) or not reason.strip() or reason != reason.strip():
                raise ValueError(f"blocked disposition requires a non-empty canonical reason for DOF note {note_id}")
            blocked_reason = reason
        elif reason is not None:
            raise ValueError(f"review reason is only valid for blocked disposition on DOF note {note_id}")
        if (
            not isinstance(ids, list)
            or (disposition == "operations" and not ids)
            or (disposition in ("no_change", "blocked") and ids)
            or any(not isinstance(value, str) or _OPERATION_ID.fullmatch(value) is None for value in ids)
        ):
            raise ValueError(f"invalid reviewed operation IDs for DOF note {note_id}")
        ids_set = set(ids)
        if note_id in reviewed or len(ids_set) != len(ids) or used_ids.intersection(ids_set):
            raise ValueError("duplicate note or operation in instrument review")
        reviewed[note_id] = ids_set
        if blocked_reason is not None:
            blocked[note_id] = blocked_reason
        used_ids.update(ids_set)
    return reviewed, blocked


def _discovery_window_coverage(
    checked_days: Counter[str], expected_window: tuple[date, date] | None,
) -> dict[str, Any]:
    duplicate_days = sorted(day for day, count in checked_days.items() if count > 1)
    missing: list[tuple[int, int]] = []
    unexpected: list[str] = []
    expected = None
    if expected_window is not None:
        start, end = expected_window
        if start > end:
            raise ValueError("DOF discovery window starts after it ends")
        expected = {"start": start.isoformat(), "end": end.isoformat()}
        first_expected = start.toordinal()
        last_expected = end.toordinal()
        next_expected = first_expected
        for day in sorted(checked_days):
            ordinal = date.fromisoformat(day).toordinal()
            if ordinal < first_expected or ordinal > last_expected:
                unexpected.append(day)
                continue
            if ordinal > next_expected:
                missing.append((next_expected, ordinal - 1))
            next_expected = ordinal + 1
        if next_expected <= last_expected:
            missing.append((next_expected, last_expected))
    return {
        "matches": expected is not None and not duplicate_days and not missing and not unexpected,
        "expected": expected,
        "missing_ranges": [
            {"start": date.fromordinal(first).isoformat(), "end": date.fromordinal(last).isoformat()}
            for first, last in missing
        ],
        "unexpected_days": unexpected,
        "duplicate_days": duplicate_days,
    }


def _sidof_edition_checks(
    candidates: Mapping[int, Mapping[str, Any]], verified_editions: Mapping[int, set[tuple[int, str]]],
) -> list[dict[str, Any]]:
    checks = []
    for note_id in sorted(candidates.keys() & verified_editions.keys()):
        candidate = candidates[note_id]
        edition_code = candidate.get("edition")
        edition_id = candidate.get("cod_diario")
        discovery = {
            "edition_id": edition_id if type(edition_id) is int and edition_id > 0 else None,
            "edition_name": DOF_EDITION_NAMES.get(edition_code) if isinstance(edition_code, str) else None,
        }
        for official_id, official_name in sorted(verified_editions[note_id]):
            source = {"edition_id": official_id, "edition_name": official_name}
            checks.append({"note_id": note_id, "discovery": discovery, "source": source, "matches": discovery == source})
    return checks


def _compare_ledger_candidates(
    ledger_candidates: Mapping[int, Mapping[str, Any]], candidates: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    reported: dict[int, Mapping[str, Any]] = {}
    for candidate in candidates:
        note_id, = _note_ids([candidate.get("cod_nota")])
        if note_id in reported:
            raise ValueError("duplicate candidate note in DOF discovery report")
        reported[note_id] = candidate
    missing = sorted(ledger_candidates.keys() - reported.keys())
    unexpected = sorted(reported.keys() - ledger_candidates.keys())
    different_fields = []
    for note_id in sorted(ledger_candidates.keys() & reported.keys()):
        expected = ledger_candidates[note_id]
        observed = reported[note_id]
        fields = [
            name for name in ("published_on", "cod_diario", "edition", "title")
            if expected[name] != observed.get(name) or type(expected[name]) is not type(observed.get(name))
        ]
        if fields:
            different_fields.append({"note_id": note_id, "fields": fields})
    return {
        "matches": not missing and not unexpected and not different_fields,
        "missing_from_report": missing,
        "unexpected_in_report": unexpected,
        "different_fields": different_fields,
    }


def _compare_sidof_captures(
    captures: object, events: Mapping[str, DiscoveryEvent], *, evidence_dir: Path, window: tuple[date, date],
) -> dict[str, Any]:
    if not isinstance(captures, list):
        raise ValueError("invalid daily SIDOF capture receipts")
    checks: dict[str, dict[str, Any]] = {}
    for receipt in captures:
        if not isinstance(receipt, Mapping):
            raise ValueError("invalid daily SIDOF capture receipt")
        day, url, digest, charset = (receipt.get(key) for key in ("date", "url", "sha256", "charset"))
        if (
            not isinstance(day, str) or date.fromisoformat(day).isoformat() != day or day in checks
            or url != notes_by_date_url(date.fromisoformat(day))
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or (charset is not None and (not isinstance(charset, str) or not charset))
        ):
            raise ValueError("invalid or duplicate daily SIDOF capture receipt")
        with (evidence_dir / digest).open("rb") as handle:
            content = handle.read(SIDOF_DAY_MAX_BYTES + 1)
        if len(content) > SIDOF_DAY_MAX_BYTES or hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"daily SIDOF capture size or SHA-256 mismatch for {day}")
        try:
            payload = json.loads(decode_official_text(content, charset=charset))
            if not isinstance(payload, Mapping):
                raise ValueError("SIDOF response must be a JSON object")
            source_notes = parse_notes(payload)
        except (TypeError, ValueError, LookupError, OverflowError) as error:
            raise ValueError(f"invalid archived SIDOF payload for {day}") from error
        captured = {
            note.cod_nota: {**asdict(note), "published_on": note.published_on.isoformat()}
            for note in source_notes
        }
        if len(captured) != len(source_notes) or any(note.published_on.isoformat() != day for note in source_notes):
            raise ValueError(f"duplicate or wrong-date SIDOF note in capture for {day}")
        recorded = {note["cod_nota"]: note for note in events[day].notes} if day in events else {}
        missing = sorted(captured.keys() - recorded.keys())
        unexpected = sorted(recorded.keys() - captured.keys())
        changed = []
        for note_id in sorted(captured.keys() & recorded.keys()):
            fields = sorted(
                key for key, expected in captured[note_id].items()
                if type(expected) is not type(recorded[note_id].get(key)) or expected != recorded[note_id].get(key)
            )
            if fields:
                changed.append({"note_id": note_id, "fields": fields})
        checks[day] = {
            "date": day, "url": url, "sha256": digest, "note_count": len(captured),
            "missing_from_ledger": missing, "unexpected_in_ledger": unexpected, "different_fields": changed,
            "matches": day in events and not missing and not unexpected and not changed,
        }
    scope = _discovery_window_coverage(Counter(checks.keys()), window)
    expected_days = {
        day.isoformat()
        for ordinal in range(window[0].toordinal(), window[1].toordinal() + 1)
        for day in (date.fromordinal(ordinal),)
    }
    captured_days = set(checks)
    missing_capture_days = sorted(expected_days - captured_days)
    unexpected_capture_days = sorted(captured_days - expected_days)
    return {
        "matches": (
            scope["matches"] and not missing_capture_days and not unexpected_capture_days
            and all(check["matches"] for check in checks.values())
        ),
        "window": scope,
        "missing_capture_days": missing_capture_days,
        "unexpected_capture_days": unexpected_capture_days,
        "days": [checks[day] for day in sorted(checks)],
    }


def verify_edition_catalog_coverage(
    *, catalog_digest: str, evidence_dir: Path, ledger: DiscoveryLedger, window: tuple[date, date],
    discovery_candidates: Iterable[Mapping[str, Any]] | None = None,
    verified_indexes: Iterable[Mapping[str, Any]] = (),
    require_index_coverage: bool = False,
    sidof_captures: object = None,
    require_sidof_captures: bool = False,
) -> dict[str, Any]:
    """Compare the latest ledger event per checked day with the official rolling catalog."""
    if not _SHA256.fullmatch(catalog_digest):
        raise ValueError("DOF edition catalog pin must be a lowercase SHA-256")
    with (evidence_dir / catalog_digest).open("rb") as handle:
        content = handle.read(MAX_EDITION_CATALOG_BYTES + 1)
    if len(content) > MAX_EDITION_CATALOG_BYTES or hashlib.sha256(content).hexdigest() != catalog_digest:
        raise ValueError("DOF edition catalog size or SHA-256 mismatch")
    catalog = parse_edition_catalog(content)
    oldest, newest = catalog[-1].day, catalog[0].day
    start, end = (day.isoformat() for day in window)
    within_catalog = oldest < start <= end < newest
    events = {event.day: event for event in ledger.read() if start <= event.day <= end}
    ledger_window = _discovery_window_coverage(Counter(events.keys()), window)
    incomplete_days = []
    expected = {item for item in catalog if start <= item.day <= end}
    observed: set[DofEdition] = set()
    seen_notes: set[int] = set()
    notes_by_edition: dict[tuple[str, str], set[int]] = {}
    ledger_candidates: dict[int, Mapping[str, Any]] = {}
    for day, event in sorted(events.items()):
        daily = set()
        for note in event.notes:
            if not isinstance(note, Mapping):
                raise ValueError(f"invalid note in DOF discovery ledger on {day}")
            note_day, code, edition = note.get("published_on"), note.get("cod_diario"), note.get("edition")
            title = note.get("title")
            if (note_day != day or type(code) is not int or code <= 0
                    or not isinstance(edition, str) or edition not in DOF_EDITION_NAMES
                    or not isinstance(title, str)):
                raise ValueError(f"invalid edition identity in DOF discovery ledger on {day}")
            note_id, = _note_ids([note.get("cod_nota")])
            if note_id in seen_notes:
                raise ValueError(f"duplicate note ID {note_id} in DOF discovery ledger")
            seen_notes.add(note_id)
            notes_by_edition.setdefault((day, edition), set()).add(note_id)
            if is_tariff_relevant(title):
                ledger_candidates[note_id] = note
            daily.add(DofEdition(day, edition, code))
        if set(event.editions) != {item.edition for item in daily}:
            raise ValueError(f"DOF discovery ledger edition summary differs from its notes on {day}")
        if not event.is_complete or event.failures:
            incomplete_days.append(day)
        observed.update(daily)
    missing = sorted(expected - observed)
    unexpected = sorted(observed - expected)
    candidates_check = (
        _compare_ledger_candidates(ledger_candidates, discovery_candidates)
        if discovery_candidates is not None else None
    )
    expected_index_counts = Counter((item.day, item.edition) for item in expected)
    checked_index_keys = set()
    index_checks = []
    for index in verified_indexes:
        key = (index["date"], index["edition"])
        visible = set(index["visible_note_ids"])
        missing_notes = sorted(visible - notes_by_edition.get(key, set()))
        edition_count = expected_index_counts[key]
        if edition_count == 1:
            checked_index_keys.add(key)
        index_checks.append({
            "date": key[0], "edition": key[1], "sha256": index["sha256"],
            "visible_note_count": len(visible), "missing_note_ids": missing_notes,
            "catalog_edition_count": edition_count,
            "matches": edition_count == 1 and not missing_notes,
        })
    unverified_editions = [
        asdict(item) for item in sorted(expected) if (item.day, item.edition) not in checked_index_keys
    ]
    index_matches = all(check["matches"] for check in index_checks)
    index_coverage_complete = within_catalog and index_matches and not unverified_editions
    captures_check = (
        _compare_sidof_captures(
            [] if sidof_captures is None else sidof_captures, events, evidence_dir=evidence_dir, window=window,
        )
        if sidof_captures is not None or require_sidof_captures else None
    )
    return {
        "matches": (
            within_catalog and ledger_window["matches"] and not incomplete_days
            and not missing and not unexpected and (candidates_check is None or candidates_check["matches"])
            and index_matches and (not require_index_coverage or index_coverage_complete)
            and (captures_check is None or captures_check["matches"])
        ),
        "source_url": DOF_EDITION_CATALOG_URL,
        "sha256": catalog_digest,
        "catalog_oldest_day": oldest,
        "catalog_newest_day": newest,
        "within_catalog": within_catalog,
        "ledger_window": ledger_window,
        "incomplete_ledger_days": incomplete_days,
        "ledger_event_hashes": {day: event.event_hash for day, event in sorted(events.items())},
        "missing_editions": [asdict(item) for item in missing],
        "unexpected_editions": [asdict(item) for item in unexpected],
        "index_note_checks": sorted(index_checks, key=lambda check: (check["date"], check["edition"])),
        "editions_without_verified_index": unverified_editions,
        "index_coverage_complete": index_coverage_complete,
        "require_index_coverage": require_index_coverage,
        **({"ledger_candidates": candidates_check} if candidates_check is not None else {}),
        **({"sidof_captures": captures_check} if captures_check is not None else {}),
    }


def verify_discovery_coverage(
    report: Mapping[str, Any],
    operations: Iterable[Mapping[str, Any]],
    *,
    evidence_dir: Path,
    verified_editions: Mapping[int, set[tuple[int, str]]],
    expected_window: tuple[date, date] | None = None,
    reviewed_instruments: Iterable[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Compare the watcher's explicit note inventory with the shadow batch."""
    checked_days = report["days_checked"]
    candidates = report["candidates"]
    untitled = report["unclassified_untitled_notes"]
    failures = report["failures"]
    backfill = report["backfill_remaining"]
    if (
        not isinstance(checked_days, list)
        or any(not isinstance(day, str) for day in checked_days)
        or not isinstance(candidates, list)
        or not isinstance(untitled, list)
        or not isinstance(failures, list)
        or not isinstance(backfill, bool)
    ):
        raise ValueError("invalid DOF discovery coverage report")
    if any(not isinstance(candidate, Mapping) for candidate in candidates):
        raise ValueError("invalid candidate in DOF discovery report")
    days = set(checked_days)
    if any(date.fromisoformat(day).isoformat() != day for day in days):
        raise ValueError("invalid date in DOF discovery report")
    window = _discovery_window_coverage(Counter(checked_days), expected_window)
    if any(candidate.get("published_on") not in days for candidate in candidates):
        raise ValueError("candidate note is outside checked DOF dates")
    candidate_ids = _note_ids(candidate.get("cod_nota") for candidate in candidates)
    untitled_ids = _note_ids(untitled)
    heading_receipts = _heading_receipts(report.get("verified_index_headings", []), days)
    reported_heading_ids = {note for receipt in heading_receipts for note in receipt["ids"]}
    verified_headings = []
    heading_failures = []
    for receipt in heading_receipts:
        note_ids, reason = _check_heading_evidence(receipt, evidence_dir)
        if reason is None:
            verified_headings.append({**receipt, "visible_note_ids": note_ids})
        else:
            heading_failures.append({**receipt, "reason": reason})
    batch = list(operations)
    operation_ids = _note_ids(operation.get("note_id") for operation in batch)

    candidates_by_id = set(candidate_ids)
    if len(candidates_by_id) != len(candidate_ids):
        raise ValueError("duplicate candidate note in DOF discovery report")
    note_dates = {candidate["cod_nota"]: candidate["published_on"] for candidate in candidates}
    edition_checks = _sidof_edition_checks(
        {candidate["cod_nota"]: candidate for candidate in candidates}, verified_editions,
    )
    date_mismatches = sorted({
        operation["note_id"] for operation in batch
        if operation["note_id"] in note_dates and operation["published_at"] != note_dates[operation["note_id"]]
    })
    reviewed, blocked = _reviewed_operation_ids(reviewed_instruments)
    reviewed_no_change = {
        note_id for note_id, ids in reviewed.items() if not ids and note_id not in blocked
    }
    missing = sorted(candidates_by_id - set(operation_ids) - reviewed_no_change - set(blocked))
    unexpected = sorted(set(operation_ids) - candidates_by_id)
    conflicting_headings = sorted(reported_heading_ids.intersection(candidates_by_id.union(untitled_ids, operation_ids)))
    missing_reviews = sorted(candidates_by_id - reviewed.keys())
    unexpected_reviews = sorted(reviewed.keys() - candidates_by_id)
    observed_by_note: dict[int, set[str]] = {}
    for operation in batch:
        observed_by_note.setdefault(operation["note_id"], set()).add(operation["operation_id"])
    operation_differences = []
    for note_id in sorted(candidates_by_id & reviewed.keys()):
        expected = reviewed[note_id]
        observed = observed_by_note.get(note_id, set())
        if expected != observed:
            operation_differences.append({
                "note_id": note_id,
                "missing_operation_ids": sorted(expected - observed),
                "unexpected_operation_ids": sorted(observed - expected),
            })
    # Discovery alone: every edition and note was found and read. Whether each candidate has a reviewed disposition
    # is separate, so a run can tell a missed edition (a real failure) from a decree still waiting for review.
    discovered = (
        report.get("status") == "ok" and window["matches"] and not failures and not backfill
        and not untitled_ids and not unexpected and not date_mismatches
        and not conflicting_headings and not heading_failures
        and all(check["matches"] for check in edition_checks)
    )
    complete = (
        discovered and not missing and not missing_reviews and not unexpected_reviews
        and not operation_differences and not blocked
    )
    return {
        "matches": complete,
        "discovery_complete": discovered,
        "window": window,
        "days_checked": sorted(days),
        "failures": len(failures),
        "backfill_remaining": backfill,
        "candidate_note_ids": sorted(candidates_by_id),
        "unclassified_untitled_notes": sorted(set(untitled_ids)),
        "verified_index_headings": verified_headings,
        "heading_evidence_failures": heading_failures,
        "conflicting_heading_note_ids": conflicting_headings,
        "candidate_notes_without_operations": missing,
        "candidate_notes_reviewed_no_change": sorted(reviewed_no_change),
        "candidate_notes_blocked": [
            {"note_id": note_id, "reason": blocked[note_id]} for note_id in sorted(blocked)
        ],
        "candidate_notes_without_review": missing_reviews,
        "reviewed_notes_outside_discovery": unexpected_reviews,
        "instrument_operation_differences": operation_differences,
        "reviewed_instrument_operations": [
            {
                "note_id": note_id,
                "operation_ids": sorted(ids),
                "disposition": "blocked" if note_id in blocked else ("no_change" if not ids else "operations"),
                **({"reason": blocked[note_id]} if note_id in blocked else {}),
            }
            for note_id, ids in sorted(reviewed.items())
        ],
        "operation_notes_outside_discovery": unexpected,
        "operation_note_date_mismatches": date_mismatches,
        "sidof_edition_checks": edition_checks,
    }


def verify_shadow_accounting(
    expected_operations: Iterable[Mapping[str, Any]],
    outcomes: Iterable[Mapping[str, Any]],
    *,
    fingerprint: str,
) -> dict[str, Any]:
    """Require exactly one evidence-matched outcome for every discovered operation."""
    if not _SHA256.fullmatch(fingerprint):
        raise ValueError("fingerprint must be a lowercase SHA-256 digest")
    expected: dict[str, str] = {}
    for operation in expected_operations:
        operation_id = str(operation.get("operation_id", ""))
        source_hash = str(operation.get("sha256", ""))
        if not operation_id or operation_id in expected:
            raise ValueError("expected operations contain an empty or duplicate operation_id")
        if not _SHA256.fullmatch(source_hash):
            raise ValueError(f"invalid evidence SHA-256 for {operation_id}")
        expected[operation_id] = source_hash

    observed: dict[str, str] = {}
    states: Counter[str] = Counter()
    for outcome in outcomes:
        operation_id = str(outcome.get("operation_id", ""))
        state = str(outcome.get("status", ""))
        source_hash = str(outcome.get("sha256", ""))
        if operation_id not in expected:
            raise ValueError(f"unexpected operation outcome: {operation_id or '<empty>'}")
        if operation_id in observed:
            raise ValueError(f"duplicate outcome for operation: {operation_id}")
        if state not in _OUTCOME_STATES:
            raise ValueError(f"unsupported outcome status for {operation_id}: {state}")
        if source_hash != expected[operation_id]:
            raise ValueError(f"evidence hash mismatch for operation: {operation_id}")
        observed[operation_id] = state
        states[state] += 1

    missing = sorted(set(expected) - set(observed))
    if missing:
        raise ValueError(f"unaccounted legal operations: {', '.join(missing)}")
    total = len(expected)
    accounted = len(observed)
    return {
        "mode": "shadow",
        "fingerprint": fingerprint,
        "operations_expected": total,
        "operations_accounted": accounted,
        # A zero denominator is unknown coverage, not evidence of 100% coverage.
        "coverage": None if total == 0 else accounted / total,
        "outcomes": {state: states.get(state, 0) for state in sorted(_OUTCOME_STATES)},
        "blocked_operation_ids": sorted(key for key, state in observed.items() if state == "blocked"),
        "complete": accounted == total,
        # A shadow report can never authorize publication, even when internally complete.
        "release_gate_passed": False,
        "publishable": False,
    }
