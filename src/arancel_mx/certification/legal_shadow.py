"""Independent integrity checks for legal-automation shadow reports.

This module verifies accounting and provenance only. It is not a legal review,
a dataset certification, or permission to publish.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
import hashlib
import json
import re
from typing import Any, Iterable, Mapping

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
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


def verify_discovery_coverage(
    report: Mapping[str, Any], operations: Iterable[Mapping[str, Any]]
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
    if any(candidate.get("published_on") not in days for candidate in candidates):
        raise ValueError("candidate note is outside checked DOF dates")
    candidate_ids = _note_ids(candidate.get("cod_nota") for candidate in candidates)
    untitled_ids = _note_ids(untitled)
    batch = list(operations)
    operation_ids = _note_ids(operation.get("note_id") for operation in batch)

    candidates_by_id = set(candidate_ids)
    if len(candidates_by_id) != len(candidate_ids):
        raise ValueError("duplicate candidate note in DOF discovery report")
    note_dates = {candidate["cod_nota"]: candidate["published_on"] for candidate in candidates}
    date_mismatches = sorted({
        operation["note_id"] for operation in batch
        if operation["note_id"] in note_dates and operation["published_at"] != note_dates[operation["note_id"]]
    })
    missing = sorted(candidates_by_id - set(operation_ids))
    unexpected = sorted(set(operation_ids) - candidates_by_id)
    complete = (
        report.get("status") == "ok" and bool(checked_days) and not failures and not backfill
        and not untitled_ids and not missing and not unexpected and not date_mismatches
    )
    return {
        "matches": complete,
        "days_checked": sorted(days),
        "failures": len(failures),
        "backfill_remaining": backfill,
        "candidate_note_ids": sorted(candidates_by_id),
        "unclassified_untitled_notes": sorted(set(untitled_ids)),
        "candidate_notes_without_operations": missing,
        "operation_notes_outside_discovery": unexpected,
        "operation_note_date_mismatches": date_mismatches,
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
