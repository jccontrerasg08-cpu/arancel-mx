from dataclasses import replace

import pytest

from arancel_mx.pipeline.semantic_reconciliation import (
    Difference,
    TariffState,
    compare_snapshots,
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
