from dataclasses import replace
from datetime import date

import pytest

from arancel_mx.pipeline.semantic_reconciliation import (
    Difference,
    LegalTransition,
    TariffState,
    compare_snapshots,
    replay_transitions,
)

BASE = TariffState("17011205", "De remolacha.", "Kg", "156", "Ex.")


def test_identical_snapshots() -> None:
    assert compare_snapshots([BASE], [BASE]) == ()


def test_all_field_changes_are_reported() -> None:
    changed = replace(BASE, description="Otra", unit="L", igi="15", ige=None)
    assert compare_snapshots([BASE], [changed]) == (
        Difference(BASE.code, "description", "De remolacha.", "Otra"),
        Difference(BASE.code, "unit", "Kg", "L"),
        Difference(BASE.code, "igi", "156", "15"),
        Difference(BASE.code, "ige", "Ex.", None),
    )


def test_additions_and_removals() -> None:
    removed = replace(BASE, code="17011206")
    added = replace(BASE, code="1701120501")
    assert compare_snapshots([BASE, removed], [BASE, added]) == (
        Difference(added.code, "presence", None, "present"),
        Difference(removed.code, "presence", "present", None),
    )


@pytest.mark.parametrize(
    "rows",
    [[], [BASE, BASE], [replace(BASE, code="123")], [replace(BASE, description="")]],
)
def test_invalid_snapshots_are_rejected(rows: list[TariffState]) -> None:
    with pytest.raises(ValueError):
        compare_snapshots([BASE], rows)


BASELINE = date(2026, 1, 1)
EFFECTIVE = date(2026, 2, 1)
CHANGED = replace(BASE, igi="15")
OP = LegalTransition("op-1", EFFECTIVE, 0, "a" * 64, "page 1", BASE, CHANGED)


def test_replay_respects_effective_date() -> None:
    assert replay_transitions(
        [BASE], [OP], baseline_on=BASELINE, as_of=BASELINE
    ) == (BASE,)
    assert replay_transitions(
        [BASE], [OP], baseline_on=BASELINE, as_of=EFFECTIVE
    ) == (CHANGED,)


def test_replay_adds_and_removes_codes() -> None:
    added = replace(BASE, code="17011206")
    operations = [
        replace(OP, before=None, after=added),
        replace(OP, operation_id="op-2", sequence=1, after=None),
    ]
    assert replay_transitions(
        [BASE], operations, baseline_on=BASELINE, as_of=EFFECTIVE
    ) == (added,)


@pytest.mark.parametrize(
    "operations",
    [
        [OP, OP],
        [OP, replace(OP, operation_id="op-2")],
        [replace(OP, source_sha256="invalid")],
        [replace(OP, evidence_locator="")],
        [replace(OP, before=CHANGED, after=BASE)],
        [replace(OP, effective_on=BASELINE)],
    ],
)
def test_replay_rejects_invalid_operations(
    operations: list[LegalTransition],
) -> None:
    with pytest.raises(ValueError):
        replay_transitions(
            [BASE], operations, baseline_on=BASELINE, as_of=EFFECTIVE
        )


def test_replay_rejects_orphan_nico() -> None:
    nico = replace(BASE, code="1701120501")
    other = replace(BASE, code="17011206")
    with pytest.raises(ValueError, match="Orphan NICO"):
        replay_transitions(
            [BASE, nico, other],
            [replace(OP, after=None)],
            baseline_on=BASELINE,
            as_of=EFFECTIVE,
        )
