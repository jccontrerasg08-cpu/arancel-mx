"""Read-only reconciliation of inherited NICO duties at a published cut."""

from __future__ import annotations

from datetime import date
from itertools import product
from pathlib import Path
from typing import Any, Mapping, Sequence

import duckdb

from arancel_mx.consumer.integrity import sha256_file

_DUTIES = {"UPDATE_IGI": "igi", "UPDATE_IGE": "ige"}


def _read_snapshot(
    snapshot: tuple[Path, str], fractions: list[str],
) -> tuple[str, date, dict[str, tuple[str, str, str | None, str | None]]]:
    path, digest = snapshot
    if not path.is_file() or sha256_file(path) != digest:
        raise ValueError(f"NICO snapshot missing or SHA-256 mismatch: {path}")
    with duckdb.connect(str(path), read_only=True) as connection:
        (version, as_of, validation), = connection.execute(
            "SELECT dataset_version, effective_as_of, validation_status FROM dataset_release"
        ).fetchall()
        if validation != "passed" or not isinstance(as_of, date):
            raise ValueError(f"NICO snapshot lacks validated release metadata: {path}")
        rows = connection.execute(
            """
            SELECT code, fraccion8, level, values_from_level, igi_text, ige_text
            FROM canonical_record
            WHERE is_current AND (code IN (SELECT unnest(?))
              OR (level = 'nico10' AND fraccion8 IN (SELECT unnest(?))))
            ORDER BY code
            """,
            [fractions, fractions],
        ).fetchall()
    indexed = {}
    for code, parent, level, origin, igi, ige in rows:
        if code in indexed or origin != "fraccion8":
            raise ValueError(f"Invalid or duplicate inherited tariff row {code} in snapshot {version}")
        indexed[code] = (parent, level, igi, ige)
    return version, as_of, indexed


def _ordered_duty_changes(operations: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Return duty changes in a stable legal identity order, independent of input order."""
    return sorted(
        (operation for operation in operations if operation["kind"] in _DUTIES),
        key=lambda operation: (
            str(operation["effective_from"]),
            str(operation["instrument_id"]),
            str(operation["operation_id"]),
        ),
    )


def _duty_at(
    history: Sequence[tuple[date, date | None, str | None]], day: date, *, fraction: str, field: str,
) -> str | None:
    active = [value for start, end, value in history if start <= day and (end is None or day < end)]
    if len(active) != 1:
        raise ValueError(f"No unique replayed duty at {day} for {fraction}.{field}")
    return active[0]


def reconcile_inherited_nico(
    connection: duckdb.DuckDBPyConnection,
    operations: Sequence[Mapping[str, Any]],
    *,
    effective_as_of: date,
    baseline: tuple[Path, str],
    reference: tuple[Path, str],
    fractions: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Compare applied fraction duties with NICO children at two pinned cuts."""
    changes = _ordered_duty_changes(operations)
    first_change: dict[tuple[str, str], Mapping[str, Any]] = {}
    for operation in changes:
        first_change.setdefault((operation["code"], _DUTIES[operation["kind"]]), operation)
    scoped = {code for code, _ in first_change}
    if fractions is not None:
        scoped.update(fractions)
    fractions = sorted(scoped)
    before_version, before_date, before = _read_snapshot(baseline, fractions)
    after_version, after_date, after = _read_snapshot(reference, fractions)
    if after_date != effective_as_of or before_date >= after_date:
        raise ValueError("NICO snapshots must bracket the replay and end at its effective date")

    expected: dict[tuple[str, str, str], str | None] = {}
    observed: dict[tuple[str, str, str], str | None] = {}
    without_nico: set[str] = set()
    parent_differences = []
    for fraction, (field, index) in product(fractions, (("igi", 2), ("ige", 3))):
        parent = before.get(fraction)
        if parent is None or parent[1] != "fraccion8":
            raise ValueError(f"NICO baseline lacks a fraction parent for {fraction}")
        applied_change = first_change.get((fraction, field))
        baseline_duty = parent[index]
        if applied_change is not None:
            if (
                before_date >= date.fromisoformat(applied_change["effective_from"])
                or baseline_duty != applied_change["before"]
            ):
                raise ValueError(f"NICO baseline does not support the first change for {fraction}.{field}")
        history = connection.execute(
            """
            SELECT effective_from, effective_to, value FROM legal_shadow_state
            WHERE code = ? AND field = ? AND effective_from <= ?
              AND (effective_to IS NULL OR ? < effective_to)
            ORDER BY effective_from
            """,
            [fraction, field, after_date, before_date],
        ).fetchall()
        if _duty_at(history, before_date, fraction=fraction, field=field) != baseline_duty:
            raise ValueError(f"NICO baseline duty differs from replay for {fraction}.{field}")
        value = _duty_at(history, after_date, fraction=fraction, field=field)
        if applied_change is None and (
            any(rate != baseline_duty for _, _, rate in history)
            or any(previous[1] != current[0] for previous, current in zip(history, history[1:], strict=False))
        ):
            raise ValueError(f"NICO replay changed duty or coverage without an operation: {fraction}.{field}")
        reference_parent = after.get(fraction)
        if reference_parent is None or reference_parent[1] != "fraccion8" or reference_parent[index] != value:
            parent_differences.append({
                "fraction": fraction, "field": field, "expected": value,
                "observed": reference_parent[index] if reference_parent else None,
                "observed_present": reference_parent is not None and reference_parent[1] == "fraccion8",
            })
        current = {code: row for code, row in before.items() if row[0] == fraction and row[1] == "nico10"}
        if not current:
            without_nico.add(fraction)
        for code, row in current.items():
            if row[index] != parent[index]:
                raise ValueError(f"NICO baseline duty differs from its parent: {code}.{field}")
            expected[(fraction, code, field)] = value
        for code, row in after.items():
            if row[0] == fraction and row[1] == "nico10":
                observed[(fraction, code, field)] = row[index]

    keys = expected.keys() | observed.keys()
    differences = []
    for key in sorted(keys):
        if key in expected and key in observed and expected[key] == observed[key]:
            continue
        fraction, code, field = key
        differences.append({
            "fraction": fraction, "code": code, "field": field,
            "expected_present": key in expected, "observed_present": key in observed,
            "expected": expected.get(key), "observed": observed.get(key),
        })
    return {
        "baseline": {"dataset_version": before_version, "duckdb_sha256": baseline[1]},
        "reference": {"dataset_version": after_version, "duckdb_sha256": reference[1]},
        "expected_fields": len(expected),
        "observed_fields": len(observed),
        "matched_fields": len(keys) - len(differences),
        "fractions_without_baseline_nico": sorted(without_nico),
        "parent_differences": parent_differences,
        "differences": differences,
        "matches": bool(expected) and not without_nico and not parent_differences and not differences,
    }
