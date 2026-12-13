import pytest

import duckdb

from arancel_mx.pipeline.legal_field_reconciliation import (
    reconcile_duckdb_relations,
    reconcile_projected_fields,
)


def row(value="10", **overrides):
    return {"code": "72091601", "field": "igi", "value": value,
            "effective_from": "2026-01-01", "effective_to": None, **overrides}


def test_identical_projected_snapshots_are_deterministic_and_complete():
    rows = [row(), row("Ex.", code="9803.00.01", field="igi")]
    first = reconcile_projected_fields(rows, reversed(rows))
    second = reconcile_projected_fields(rows, rows)
    assert first == second
    assert first.publishable is True
    assert first.coverage == 1.0
    assert first.matched_rows == 2


def test_field_value_mismatch_is_reported_without_numeric_coercion():
    result = reconcile_projected_fields([row("10.0")], [row("10")])
    assert result.publishable is False
    assert result.discrepancies[0].kind == "field_value_mismatch"
    assert result.discrepancies[0].expected == "10.0"
    assert result.discrepancies[0].observed == "10"


def test_missing_and_unexpected_rows_are_distinct_and_sorted():
    expected = [row(), row("5", field="ige")]
    observed = [row("7", code="72091602")]
    result = reconcile_projected_fields(expected, observed)
    assert [item.kind for item in result.discrepancies] == [
        "missing_expected_field", "missing_expected_field", "unexpected_observed_field"
    ]
    assert result.coverage == 0.0


def test_duplicate_field_interval_fails_closed():
    with pytest.raises(ValueError, match="duplicate field interval"):
        reconcile_projected_fields([row(), row()], [row()])


def test_invalid_half_open_interval_and_non_text_values_are_rejected():
    with pytest.raises(ValueError, match="invalid half-open interval"):
        reconcile_projected_fields([row(effective_to="2025-12-31")], [])
    with pytest.raises(ValueError, match="value must be text or null"):
        reconcile_projected_fields([row(10)], [])


def test_null_and_special_tariff_text_are_preserved():
    expected = [row(None), row("Ex.", code="9803.00.01")]
    result = reconcile_projected_fields(expected, expected)
    assert result.publishable is True
    assert result.matched_rows == 2

def test_empty_projection_has_undefined_coverage_and_is_not_publishable():
    result = reconcile_projected_fields([], [])
    assert result.expected_rows == 0
    assert result.observed_rows == 0
    assert result.coverage is None
    assert result.publishable is False


def test_overlapping_effective_intervals_for_same_field_are_rejected():
    expected = [
        row("10", effective_from="2025-01-01", effective_to="2026-07-01"),
        row("12", effective_from="2026-06-01", effective_to=None),
    ]
    with pytest.raises(ValueError, match="overlapping field intervals"):
        reconcile_projected_fields(expected, [])


def test_duckdb_relations_reconcile_real_snapshot_rows_without_mutation():
    connection = duckdb.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE expected AS SELECT "
            "'72091601' code, 'igi' field, '10' value, "
            "DATE '2026-01-01' effective_from, "
            "CAST(NULL AS DATE) effective_to"
        )
        connection.execute(
            "CREATE TABLE observed AS SELECT "
            "'72091601' code, 'igi' field, '10' value, "
            "DATE '2026-01-01' effective_from, "
            "CAST(NULL AS DATE) effective_to"
        )
        result = reconcile_duckdb_relations(
            connection.sql("SELECT * FROM expected"),
            connection.sql("SELECT * FROM observed"),
        )
        assert result.publishable is True
        assert result.coverage == 1.0
        assert connection.execute("SELECT count(*) FROM expected").fetchone()[0] == 1
    finally:
        connection.close()


def test_duckdb_relation_projection_must_include_all_legal_fields():
    connection = duckdb.connect(":memory:")
    try:
        relation = connection.sql(
            "SELECT '72091601' code, 'igi' field, '10' value"
        )
        with pytest.raises(ValueError, match="missing columns"):
            reconcile_duckdb_relations(relation, relation)
    finally:
        connection.close()


def test_missing_effective_to_cannot_hide_a_different_expiry():
    with duckdb.connect(":memory:") as connection:
        connection.execute(
            "CREATE TABLE expected AS SELECT '72091601' code, 'igi' field, '10' value, "
            "DATE '2026-01-01' effective_from, DATE '2026-07-01' effective_to"
        )
        connection.execute(
            "CREATE TABLE observed AS SELECT * REPLACE (DATE '2026-08-01' AS effective_to) FROM expected"
        )
        result = reconcile_duckdb_relations(connection.sql("FROM expected"), connection.sql("FROM observed"))
        assert not result.publishable
        with pytest.raises(ValueError, match="missing columns: effective_to"):
            reconcile_duckdb_relations(
                connection.sql("SELECT * EXCLUDE (effective_to) FROM expected"),
                connection.sql("SELECT * EXCLUDE (effective_to) FROM observed"),
            )

    omitted = row()
    del omitted["effective_to"]
    with pytest.raises(ValueError, match="missing fields: effective_to"):
        reconcile_projected_fields([omitted], [omitted])


@pytest.mark.parametrize("malformed_end", ["", False])
def test_projected_end_date_must_be_a_date_or_explicit_null(malformed_end):
    with pytest.raises(ValueError, match="observed row 0 effective_to"):
        reconcile_projected_fields([row()], [row(effective_to=malformed_end)])
