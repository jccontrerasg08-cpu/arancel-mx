"""Exact snapshot comparison for the legal automation shadow pipeline.

Expected rows must be independently derived from verified legal operations.
This module does not establish legal completeness or authorize publication.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import re
from typing import Iterable, Mapping


@dataclass(frozen=True)
class TariffState:
    code: str
    description: str
    unit: str | None
    igi: str | None
    ige: str | None


@dataclass(frozen=True)
class Difference:
    code: str
    field: str
    expected: str | None
    observed: str | None


def _index(rows: Iterable[TariffState]) -> dict[str, TariffState]:
    result: dict[str, TariffState] = {}
    for row in rows:
        if not re.fullmatch(r"[0-9]{8}|[0-9]{10}", row.code):
            raise ValueError(f"Invalid tariff code: {row.code}")
        if row.code in result:
            raise ValueError(f"Duplicate tariff code: {row.code}")
        if not row.description.strip():
            raise ValueError(f"Missing description: {row.code}")
        result[row.code] = row
    if not result:
        raise ValueError("Empty tariff snapshot")
    return result


def compare_snapshots(
    expected: Iterable[TariffState], observed: Iterable[TariffState]
) -> tuple[Difference, ...]:
    """Return every discrepancy, preserving literal field values."""
    left, right = _index(expected), _index(observed)
    differences: list[Difference] = []
    for code in sorted(left.keys() | right.keys()):
        before, after = left.get(code), right.get(code)
        if before is None:
            differences.append(Difference(code, "presence", None, "present"))
        elif after is None:
            differences.append(Difference(code, "presence", "present", None))
        else:
            for field in ("description", "unit", "igi", "ige"):
                a, b = getattr(before, field), getattr(after, field)
                if a != b:
                    differences.append(Difference(code, field, a, b))
    return tuple(differences)


@dataclass(frozen=True)
class LegalTransition:
    """A permanent, evidence-bound change with an explicit precondition.

    Temporary measures and unresolved legal ordering are not supported here.
    """
    operation_id: str
    effective_on: date
    sequence: int
    source_sha256: str
    evidence_locator: str
    before: TariffState | None
    after: TariffState | None


def replay_transitions(
    baseline: Iterable[TariffState],
    transitions: Iterable[LegalTransition],
    *,
    baseline_on: date,
    as_of: date,
) -> tuple[TariffState, ...]:
    """Replay permanent changes atomically in memory; never mutate the baseline."""
    if as_of < baseline_on:
        raise ValueError("Target predates baseline")
    state = _index(baseline)
    seen: set[str] = set()
    positions: set[tuple[date, int]] = set()
    operations = list(transitions)
    for op in operations:
        if not op.operation_id.strip() or op.operation_id in seen:
            raise ValueError("Missing or duplicate operation identity")
        seen.add(op.operation_id)
        position = (op.effective_on, op.sequence)
        if op.sequence < 0 or position in positions:
            raise ValueError("Ambiguous legal ordering")
        positions.add(position)
        if op.effective_on <= baseline_on:
            raise ValueError("Operation predates or overlaps baseline")
        if not re.fullmatch(r"[0-9a-f]{64}", op.source_sha256):
            raise ValueError("Invalid evidence hash")
        if not op.evidence_locator.strip():
            raise ValueError("Missing evidence locator")
        if op.before == op.after:
            raise ValueError("Empty legal transition")
        for row in (op.before, op.after):
            if row is not None:
                _index([row])
        if op.before and op.after and op.before.code != op.after.code:
            raise ValueError("Code changes require explicit removal and addition")

    for op in sorted(operations, key=lambda item: (item.effective_on, item.sequence)):
        if op.effective_on > as_of:
            continue
        row = op.before or op.after
        if row is None:
            raise ValueError("Missing transition row")
        if state.get(row.code) != op.before:
            raise ValueError(f"Legal precondition mismatch: {op.operation_id}")
        if op.after is None:
            del state[row.code]
        else:
            state[row.code] = op.after

    _index(state.values())
    for code in state:
        if len(code) == 10 and code[:8] not in state:
            raise ValueError(f"Orphan NICO after replay: {code}")
    return tuple(state[code] for code in sorted(state))


def reconcile_verified_transitions(
    baseline: Iterable[TariffState],
    observed: Iterable[TariffState],
    transitions: Iterable[LegalTransition],
    evidence: Mapping[str, bytes],
    *,
    baseline_on: date,
    as_of: date,
) -> tuple[Difference, ...]:
    """Verify captured bytes, replay changes and compare the candidate.

    Evidence integrity is necessary but does not certify legal interpretation.
    """
    operations = tuple(transitions)
    for digest in {op.source_sha256 for op in operations}:
        document = evidence.get(digest)
        if not document or hashlib.sha256(document).hexdigest() != digest:
            raise ValueError(f"Missing or corrupted legal evidence: {digest}")
    expected = replay_transitions(
        baseline, operations, baseline_on=baseline_on, as_of=as_of
    )
    return compare_snapshots(expected, observed)
