"""Independent integrity checks for legal-automation shadow reports.

This module verifies accounting and provenance only. It is not a legal review,
a dataset certification, or permission to publish.
"""
from __future__ import annotations

from collections import Counter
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
