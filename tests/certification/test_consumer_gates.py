"""One negative test per ``certify_duckdb`` reject path that had none.

Each case starts from a real exported public DuckDB (the fixture in
``test_consumer``), breaks exactly one thing and expects that check's own
error message, so a check that stops firing cannot hide behind a later one.
"""

from collections.abc import Callable
from pathlib import Path

import duckdb
import pytest

from arancel_mx.certification.consumer import certify_duckdb
from arancel_mx.domain.normalization import PUBLIC_COLUMNS
from tests.certification.test_consumer import _public_release


def _replace_view_with_snapshot(connection, edit_sql: str | None = None) -> None:
    """Freeze the public view into a table, optionally edit it, and re-point the view.

    ``canonical_record`` has a primary key, so a duplicate or blank record_id can
    only reach the public view through a hand-edited view; this is that edit.
    """
    connection.execute("CREATE TABLE snapshot AS SELECT * FROM arancel_mx")
    if edit_sql:
        connection.execute(edit_sql)
    connection.execute("DROP VIEW arancel_mx")
    connection.execute("CREATE VIEW arancel_mx AS SELECT * FROM snapshot")


def _drop_view(connection) -> None:
    connection.execute("DROP VIEW arancel_mx")


def _drop_last_public_column(connection) -> None:
    connection.execute("CREATE TABLE snapshot AS SELECT * FROM arancel_mx")
    connection.execute("DROP VIEW arancel_mx")
    connection.execute(
        f'CREATE VIEW arancel_mx AS SELECT * EXCLUDE ("{PUBLIC_COLUMNS[-1]}") FROM snapshot'  # noqa: S608 - fixed column name from code, not input
    )


def _empty_release_table(connection) -> None:
    connection.execute("DELETE FROM dataset_release")


def _unvalidated_release(connection) -> None:
    connection.execute("UPDATE dataset_release SET validation_status = 'failed'")


def _duplicate_record_id(connection) -> None:
    _replace_view_with_snapshot(
        connection,
        """
        UPDATE snapshot SET record_id = (SELECT min(record_id) FROM snapshot)
        WHERE record_id = (SELECT max(record_id) FROM snapshot)
        """,
    )


def _blank_record_id(connection) -> None:
    _replace_view_with_snapshot(
        connection,
        "UPDATE snapshot SET record_id = '  ' "
        "WHERE record_id = (SELECT max(record_id) FROM snapshot)",
    )


DATABASE_BREAKS: list[tuple[str, Callable[..., None], str]] = [
    ("public view missing", _drop_view, r"missing core DuckDB objects: arancel_mx \(view\)"),
    (
        "public column dropped",
        _drop_last_public_column,
        "public DuckDB columns do not match PUBLIC_COLUMNS",
    ),
    (
        "no release row",
        _empty_release_table,
        "public DuckDB must contain exactly one dataset_release row, got 0",
    ),
    (
        "release not validated",
        _unvalidated_release,
        "public DuckDB dataset_release is not validated",
    ),
    (
        "duplicate record_id in view",
        _duplicate_record_id,
        "record_id integrity failure: duplicates=1 invalid=0",
    ),
    (
        "blank record_id in view",
        _blank_record_id,
        "record_id integrity failure: duplicates=0 invalid=1",
    ),
]


@pytest.mark.parametrize(
    ("break_database", "message"),
    [(fn, msg) for _, fn, msg in DATABASE_BREAKS],
    ids=[name for name, _, _ in DATABASE_BREAKS],
)
def test_certify_duckdb_rejects_a_broken_database(
    tmp_path: Path, break_database: Callable[..., None], message: str
):
    database, manifest = _public_release(tmp_path)
    with duckdb.connect(str(database)) as connection:
        break_database(connection)

    with pytest.raises(ValueError, match=message):
        certify_duckdb(database, manifest)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("dataset_version", "2099.01.01", "public DuckDB release metadata mismatch"),
        ("schema_version", "99", "public DuckDB release metadata mismatch"),
        ("ligie_version", "LIGIE-1900", "public DuckDB release metadata mismatch"),
        ("effective_as_of", "2099-01-01", "public DuckDB release metadata mismatch"),
        ("row_count", "5", "manifest row count must be an integer"),
        ("row_count", True, "manifest row count must be an integer"),
    ],
    ids=[
        "dataset_version",
        "schema_version",
        "ligie_version",
        "effective_as_of",
        "row_count_string",
        "row_count_bool",
    ],
)
def test_certify_duckdb_rejects_a_manifest_that_disagrees(
    tmp_path: Path, key: str, value: object, message: str
):
    database, manifest = _public_release(tmp_path)
    manifest[key] = value

    with pytest.raises(ValueError, match=message):
        certify_duckdb(database, manifest)


def test_certify_duckdb_rejects_a_missing_database(tmp_path: Path):
    with pytest.raises(ValueError, match="public DuckDB does not exist"):
        certify_duckdb(tmp_path / "absent.duckdb", {})


def test_certify_duckdb_rejects_a_manifest_that_is_not_a_mapping(tmp_path: Path):
    database, _manifest = _public_release(tmp_path)

    with pytest.raises(ValueError, match="manifest must be a mapping"):
        certify_duckdb(database, [])  # type: ignore[arg-type]


def test_certify_duckdb_reports_an_unreadable_file_as_a_value_error(tmp_path: Path):
    database = tmp_path / "not-a-database.duckdb"
    database.write_bytes(b"this is not a DuckDB file")

    with pytest.raises(ValueError, match="public DuckDB is not readable"):
        certify_duckdb(database, {})
