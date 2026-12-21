"""certify_bundle rejects every disagreement between the downloads and the manifest.

Each case edits one public file (CSV, JSON or DuckDB) or the manifest of an
otherwise valid bundle, then refreshes the artifact hashes so the checksum
gates pass and only the targeted cross-format check can fire.
"""
from __future__ import annotations

from collections.abc import Callable
import csv
import io
import json
from pathlib import Path

import pytest

from arancel_mx.certification.bundle import certify_bundle
from arancel_mx.storage.duckdb import connect
from tests.certification.test_bundle import (
    _bundle,
    _refresh_manifest_artifact_hashes,
    _write_publication_checksums,
)


def _dump(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def _edit_json(release: Path, edit: Callable[[list], object]) -> None:
    path = release / "arancel_mx.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    result = edit(rows)
    path.write_text(_dump(rows if result is None else result), encoding="utf-8")


def _edit_csv(release: Path, edit: Callable[[list[list[str]]], None]) -> None:
    path = release / "arancel_mx.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        table = list(csv.reader(stream))
    edit(table)
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="\n").writerows(table)
    path.write_text(buffer.getvalue(), encoding="utf-8")


def _csv_id_column(table: list[list[str]]) -> int:
    return table[0].index("record_id")


def _csv_drop_last_column(table: list[list[str]]) -> None:
    for row in table:
        row.pop()


def _csv_extra_field(table: list[list[str]]) -> None:
    table[1].append("extra")


def _csv_duplicate_id(table: list[list[str]]) -> None:
    column = _csv_id_column(table)
    table[2][column] = table[1][column]


def _csv_blank_id(table: list[list[str]]) -> None:
    table[1][_csv_id_column(table)] = ""


def _json_duplicate_id(rows: list) -> None:
    rows[1]["record_id"] = rows[0]["record_id"]


def _json_numeric_id(rows: list) -> None:
    rows[0]["record_id"] = 7


def _json_renamed_id(rows: list) -> None:
    rows[0]["record_id"] = "renamed-in-json-only"


def _rename_first_id_in_downloads(release: Path) -> None:
    def rename_csv(table: list[list[str]]) -> None:
        table[1][_csv_id_column(table)] = "renamed-in-downloads"

    def rename_json(rows: list) -> None:
        rows[0]["record_id"] = "renamed-in-downloads"

    _edit_csv(release, rename_csv)
    _edit_json(release, rename_json)


def _drop_last_row_from_downloads(release: Path) -> None:
    _edit_csv(release, lambda table: table.pop())
    _edit_json(release, lambda rows: rows.pop() and None)


def _write_invalid_json(release: Path) -> None:
    (release / "arancel_mx.json").write_text("[{", encoding="utf-8")


def _write_json_object(release: Path) -> None:
    (release / "arancel_mx.json").write_text(_dump({"rows": []}), encoding="utf-8")


DOWNLOAD_BREAKS: list[tuple[str, Callable[[Path], None], str]] = [
    (
        "csv header missing a column",
        lambda release: _edit_csv(release, _csv_drop_last_column),
        "CSV columns do not match the public contract",
    ),
    (
        "csv row with an extra field",
        lambda release: _edit_csv(release, _csv_extra_field),
        "CSV row 0 does not match the public columns",
    ),
    ("json not parseable", _write_invalid_json, "arancel_mx.json is invalid JSON"),
    ("json object, not array", _write_json_object, "arancel_mx.json must contain a JSON array"),
    (
        "row dropped from csv and json",
        _drop_last_row_from_downloads,
        "CSV/JSON row count does not match manifest.row_count",
    ),
    (
        "csv duplicate record_id",
        lambda release: _edit_csv(release, _csv_duplicate_id),
        "CSV contains invalid or duplicate record_id",
    ),
    (
        "csv blank record_id",
        lambda release: _edit_csv(release, _csv_blank_id),
        "CSV contains invalid or duplicate record_id",
    ),
    (
        "json duplicate record_id",
        lambda release: _edit_json(release, _json_duplicate_id),
        "JSON contains invalid or duplicate record_id",
    ),
    (
        "json numeric record_id",
        lambda release: _edit_json(release, _json_numeric_id),
        "JSON contains invalid or duplicate record_id: 7",
    ),
    (
        "json record_id differs from csv",
        lambda release: _edit_json(release, _json_renamed_id),
        "CSV/JSON record_id sets do not match",
    ),
    (
        "duckdb record_id absent from downloads",
        _rename_first_id_in_downloads,
        "Unexpected DuckDB record_id",
    ),
]


@pytest.mark.parametrize(
    ("break_release", "message"),
    [(fn, msg) for _, fn, msg in DOWNLOAD_BREAKS],
    ids=[name for name, _, _ in DOWNLOAD_BREAKS],
)
def test_certify_bundle_rejects_downloads_that_disagree(
    tmp_path: Path, break_release: Callable[[Path], None], message: str
):
    release = _bundle(tmp_path)
    break_release(release)
    _refresh_manifest_artifact_hashes(release)

    with pytest.raises(ValueError, match=message):
        certify_bundle(release)


def _set_documents(value: Callable[[list], object]) -> Callable[[dict], None]:
    def edit(manifest: dict) -> None:
        manifest["source_documents"] = value(manifest["source_documents"])

    return edit


def _blank_first_id(documents: list) -> list:
    documents[0]["source_document_id"] = "  "
    return documents


def _duplicate_first(documents: list) -> list:
    return [*documents, dict(documents[0])]


MANIFEST_BREAKS: list[tuple[str, Callable[[dict], None], str]] = [
    (
        "source_documents empty",
        _set_documents(lambda documents: []),
        "manifest.source_documents must be a non-empty list",
    ),
    (
        "source_documents entry not an object",
        _set_documents(lambda documents: ["source-ligie", *documents[1:]]),
        r"manifest.source_documents\[0\] must be an object",
    ),
    (
        "source_documents blank id",
        _set_documents(_blank_first_id),
        r"manifest.source_documents\[0\] has invalid source_document_id",
    ),
    (
        "source_documents duplicate id",
        _set_documents(_duplicate_first),
        "manifest.source_documents contains duplicate",
    ),
]


@pytest.mark.parametrize(
    ("edit_manifest", "message"),
    [(fn, msg) for _, fn, msg in MANIFEST_BREAKS],
    ids=[name for name, _, _ in MANIFEST_BREAKS],
)
def test_certify_bundle_rejects_malformed_manifest_source_documents(
    tmp_path: Path, edit_manifest: Callable[[dict], None], message: str
):
    release = _bundle(tmp_path)
    path = release / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    edit_manifest(manifest)
    path.write_text(_dump(manifest), encoding="utf-8")
    _write_publication_checksums(release)

    with pytest.raises(ValueError, match=message):
        certify_bundle(release)


def test_certify_bundle_rejects_duckdb_missing_a_downloaded_record(tmp_path: Path):
    """The consumer row-count gate fires before the cross-format comparison.

    With equal counts, unique DuckDB ids and no unexpected id, no CSV record can
    be left over, so "Missing DuckDB records from CSV" in bundle.py is unreachable.
    """
    release = _bundle(tmp_path)
    with connect(release / "arancel_mx.duckdb") as db:
        record_id = db.execute(
            "SELECT record_id FROM canonical_record WHERE level = 'nico10' LIMIT 1"
        ).fetchone()[0]
        db.execute("DELETE FROM record_provenance WHERE record_id = ?", [record_id])
        db.execute("DELETE FROM canonical_record WHERE record_id = ?", [record_id])
    _refresh_manifest_artifact_hashes(release)

    with pytest.raises(ValueError, match="public DuckDB row count mismatch: view=4 manifest=5"):
        certify_bundle(release)


def _add_identity(**fields: str) -> Callable[[dict], None]:
    def edit(manifest: dict) -> None:
        extra = dict(manifest["source_identity"][0])
        extra.update(fields)
        manifest["source_identity"].append(extra)

    return edit


def _set_first_identity(**fields: str) -> Callable[[dict], None]:
    def edit(manifest: dict) -> None:
        manifest["source_identity"][0].update(fields)

    return edit


def _drop_key(key: str) -> Callable[[dict], None]:
    def edit(manifest: dict) -> None:
        manifest.pop(key)

    return edit


def _set_key(key: str, value: object) -> Callable[[dict], None]:
    def edit(manifest: dict) -> None:
        manifest[key] = value

    return edit


# A missing or invalid effective_as_of never reaches the amendment checks: the
# DuckDB release gate runs first and requires it to equal the database's date.
PROVENANCE_BREAKS: list[tuple[str, Callable[[dict], None], str]] = [
    (
        "effective_as_of missing",
        _drop_key("effective_as_of"),
        "public DuckDB release metadata mismatch",
    ),
    (
        "effective_as_of not a date",
        _set_key("effective_as_of", "2026-13-40"),
        "public DuckDB release metadata mismatch",
    ),
    (
        "unregistered amendment role",
        _add_identity(document_role="amendment_0000000", dataset_key="dof_amendment_0000000"),
        "manifest.source_identity contains an unregistered amendment role",
    ),
    (
        "registered amendment under the wrong dataset key",
        _add_identity(document_role="amendment_5788992", dataset_key="ligie"),
        "manifest.source_identity amendment provenance mismatch",
    ),
    (
        "source registry version drift",
        _set_first_identity(registry_version="other-registry"),
        "manifest.source_identity registry_version mismatch",
    ),
]


@pytest.mark.parametrize(
    ("edit_manifest", "message"),
    [(fn, msg) for _, fn, msg in PROVENANCE_BREAKS],
    ids=[name for name, _, _ in PROVENANCE_BREAKS],
)
def test_certify_bundle_rejects_inconsistent_source_provenance(
    tmp_path: Path, edit_manifest: Callable[[dict], None], message: str
):
    release = _bundle(tmp_path)
    path = release / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    edit_manifest(manifest)
    path.write_text(_dump(manifest), encoding="utf-8")
    _write_publication_checksums(release)

    with pytest.raises(ValueError, match=message):
        certify_bundle(release)
