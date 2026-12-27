"""The OpenAPI document of ``/data/v1`` describes exactly what ``build_static_api`` writes.

A small validator covers the JSON Schema subset the document uses, with standard semantics: an object
without ``additionalProperties`` is open. The document closes every object it describes, so a key a
file carries but the schema does not document fails and the contract cannot fall behind the export.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

import pytest

from arancel_mx.consumer.dataset import Dataset
from arancel_mx.consumer.release_diff import release_diff_report
from arancel_mx.diff_pages import release_diff_files
from arancel_mx.static_api import build_static_api, verify_static_api
from arancel_mx.static_openapi import OPENAPI_FILE, build_static_openapi
from scripts.legal_history import history_files
from tests.consumer.conftest import create_consumer_duckdb

_TYPES: dict[str, Any] = {
    "object": dict, "array": list, "string": str, "boolean": bool, "null": type(None),
}


def _is_type(value: Any, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def validate(value: Any, schema: dict[str, Any], document: dict[str, Any], where: str = "$") -> list[str]:
    """Return the problems of ``value`` against ``schema`` (empty when valid)."""

    if "$ref" in schema:
        name = schema["$ref"].removeprefix("#/components/schemas/")
        return validate(value, document["components"]["schemas"][name], document, where)
    if "anyOf" in schema:
        if any(not validate(value, option, document, where) for option in schema["anyOf"]):
            return []
        return [f"{where}: matches no anyOf option"]
    problems: list[str] = []
    if "const" in schema and value != schema["const"]:
        problems.append(f"{where}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{where}: {value!r} not in {schema['enum']}")
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, name) for name in names):
            return [*problems, f"{where}: {type(value).__name__} is not {names}"]
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        problems.append(f"{where}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        problems += [f"{where}: missing {key}" for key in schema.get("required", []) if key not in value]
        extra = schema.get("additionalProperties")
        for key, item in value.items():
            if key in properties:
                problems += validate(item, properties[key], document, f"{where}.{key}")
            elif isinstance(extra, dict):
                problems += validate(item, extra, document, f"{where}.{key}")
            elif extra is False:
                problems.append(f"{where}: undocumented key {key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append(f"{where}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append(f"{where}: more than {schema['maxItems']} items")
        prefix = schema.get("prefixItems", [])
        for index, item in enumerate(value):
            item_schema = prefix[index] if index < len(prefix) else schema.get("items")
            if item_schema:
                problems += validate(item, item_schema, document, f"{where}[{index}]")
    return problems


def _template(path: str) -> re.Pattern[str]:
    """A path template as a regex, each parameter replaced by its declared pattern."""

    parameters = build_static_openapi()["paths"][path]["get"].get("parameters", [])
    patterns = {parameter["name"]: parameter["schema"]["pattern"].strip("^$") for parameter in parameters}
    regex = re.escape(path.lstrip("/"))
    for name, pattern in patterns.items():
        regex = regex.replace(re.escape("{" + name + "}"), f"(?:{pattern})")
    return re.compile(f"^{regex}$")


@pytest.fixture
def export(tmp_path: Path) -> tuple[Path, dict[str, Any]]:
    import duckdb

    duckdb_path = create_consumer_duckdb(tmp_path / "fixture.duckdb")
    with duckdb.connect(str(duckdb_path)) as connection:
        source_id = connection.execute("SELECT source_document_id FROM source_document LIMIT 1").fetchone()[0]
        connection.execute(
            """CREATE TABLE arancel_mx_nom_requirements (
                   fraction8 VARCHAR, numeral INTEGER, numeral_meaning VARCHAR, section VARCHAR,
                   nom VARCHAR, scope VARCHAR, nico_json VARCHAR, annex_page INTEGER,
                   source_document_id VARCHAR)"""
        )
        connection.execute(
            "INSERT INTO arancel_mx_nom_requirements VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ["01012101", 1, "import_noms", None, "NOM-EM-004-SAG/ZOO-2020", "Únicamente: para cría",
             json.dumps([{"nico": "00", "description": "Para reproducción"}]), 481, source_id],
        )
    dataset = Dataset.open(duckdb_path)
    manifest = build_static_api(
        duckdb_path,
        tmp_path / "static",
        dataset_tag="data-2026.08.11",
        release_verified=True,
        generated_at=datetime(2026, 8, 11, tzinfo=timezone.utc),
        # The same extra files the site build adds (scripts/build_static_pages.py).
        extra_files={**release_diff_files(dataset, dataset), **history_files("data-2026.08.11")},
    )
    return tmp_path / "static", manifest


def test_document_is_published_in_the_release_tree_and_is_deterministic(export) -> None:
    root, manifest = export
    assert OPENAPI_FILE in manifest["files"]
    assert verify_static_api(root) == []
    published = json.loads((root / OPENAPI_FILE).read_text(encoding="utf-8"))
    assert published == build_static_openapi()
    assert json.dumps(build_static_openapi(), sort_keys=True) == json.dumps(build_static_openapi(), sort_keys=True)


def test_every_reference_and_path_parameter_resolves() -> None:
    document = build_static_openapi()
    assert document["openapi"] == "3.1.0"
    text = json.dumps(document)
    for name in re.findall(r'"#/components/schemas/([A-Za-z]+)"', text):
        assert name in document["components"]["schemas"], name
    for path, item in document["paths"].items():
        declared = {parameter["name"] for parameter in item["get"].get("parameters", [])}
        assert declared == set(re.findall(r"\{([a-z]+)\}", path)), path


def test_every_published_file_has_exactly_one_documented_path_and_every_path_is_published(export) -> None:
    root, manifest = export
    paths = build_static_openapi()["paths"]
    published = set(manifest["files"]) | {"manifest.json"}
    for name in published:
        matches = [path for path in paths if _template(path).match(name)]
        assert len(matches) == 1, (name, matches)
    for path in paths:
        assert any(_template(path).match(name) for name in published), f"{path} documents no published file"


def test_every_published_file_matches_its_schema(export) -> None:
    root, manifest = export
    document = build_static_openapi()
    for name in sorted(set(manifest["files"]) | {"manifest.json"}):
        path = next(path for path in document["paths"] if _template(path).match(name))
        schema = document["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        payload = json.loads((root / name).read_text(encoding="utf-8"))
        assert validate(payload, schema, document) == [], name


def test_the_schemas_reject_what_the_contract_forbids() -> None:
    document = build_static_openapi()
    meta = document["components"]["schemas"]["Meta"]
    good = {
        "api_version": "1", "package_version": "0", "dataset_tag": "data-2026.08.11", "dataset_version": "2026.08.11",
        "schema_version": "1", "read_only": True, "release_verified": True, "structural_valid": True,
        "level_counts": {"fraccion8": 1, "nico10": 1}, "nom_status": "available",
        "legal_certification": {"status": "not_certified", "note": "x"}, "static_format": "1",
        "release_manifest_sha256": "a" * 64, "release_duckdb_sha256": "b" * 64,
    }
    assert validate(good, meta, document) == []
    assert validate({**good, "release_manifest_sha256": None}, meta, document) == []
    assert validate({**good, "release_duckdb_sha256": None}, meta, document)
    no_hash = dict(good)
    del no_hash["release_duckdb_sha256"]
    assert validate(no_hash, meta, document) == ["$: missing release_duckdb_sha256"]
    assert validate({**good, "legal_certification": {"status": "certified", "note": "x"}}, meta, document)
    assert validate({**good, "read_only": False}, meta, document)
    assert validate({**good, "surprise": 1}, meta, document) == ["$: undocumented key surprise"]
    assert validate({**good, "surprise": 1}, {**meta, "additionalProperties": True}, document) == []
    without = dict(good)
    del without["release_verified"]
    assert validate(without, meta, document) == ["$: missing release_verified"]


def _object_schemas(schema: Any, where: str = "$"):
    if isinstance(schema, dict):
        if "properties" in schema:
            yield where, schema
        for key, item in schema.items():
            yield from _object_schemas(item, f"{where}.{key}")
    elif isinstance(schema, list):
        for index, item in enumerate(schema):
            yield from _object_schemas(item, f"{where}[{index}]")


def test_every_described_object_is_closed() -> None:
    schemas = build_static_openapi()["components"]["schemas"]
    open_objects = [where for where, schema in _object_schemas(schemas) if schema.get("additionalProperties") is not False]
    assert open_objects == []


def test_the_diff_report_schema_describes_real_changes() -> None:
    document = build_static_openapi()
    schema = document["components"]["schemas"]["DiffReport"]
    row = {"level": "fraccion8", "description": "Caballos", "igi_text": "10", "ige_text": "Ex.", "unit_code": "1", "parent": "010121"}
    report = release_diff_report(
        {"01012101": row, "01012199": row},
        {"01012101": {**row, "igi_text": "15"}, "01012102": row},
        from_info={"dataset_version": "2026.08.10", "release_verified": True, "github_digest_state": "verified"},
        to_info={"dataset_version": "2026.08.11", "release_verified": True, "github_digest_state": "verified"},
        auxiliary_from={"nom": {("01012101", "1", "NOM-001"): "Todo"}, "national_notes": "view not present"},
        auxiliary_to={"nom": {("01012101", "1", "NOM-001"): "Parcial"}, "national_notes": {}},
    )
    report = json.loads(json.dumps(report))
    assert {change["event"] for change in report["changes"]} == {"igi_changed", "row_added", "row_removed"}
    assert validate(report, schema, document) == []
    broken = json.loads(json.dumps(report))
    broken["changes"][0]["event"] = "decree_applied"
    assert validate(broken, schema, document)
    broken = json.loads(json.dumps(report))
    broken["auxiliary"]["nom"]["changes"][0]["surprise"] = 1
    assert validate(broken, schema, document)


def test_every_history_file_the_site_publishes_is_documented_and_matches_its_schema() -> None:
    document = build_static_openapi()
    files = history_files("data-2026.12.26.r0002")
    assert files
    for name, content in files.items():
        matches = [path for path in document["paths"] if _template(path).match(name)]
        assert matches == ["/history/{chapter}.json"], name
        schema = document["paths"][matches[0]]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        assert validate(json.loads(content), schema, document) == [], name


def test_the_history_schema_rejects_what_the_contract_forbids() -> None:
    document = build_static_openapi()
    schema = {"$ref": "#/components/schemas/ChapterHistory"}
    rate = {"id": "orig", "kind": "rate", "dof_date": "2022-06-07", "source_url": "u", "entry_into_force": "2022-12-12",
            "validity_end": None, "igi": "10", "ige": "Ex."}
    good = {"tag": "data-2026.12.26", "registry": "2026-11-20", "rows": {"01012101": [rate]}}
    assert validate(good, schema, document) == []
    assert validate({**good, "rows": {"01012101": [{**rate, "surprise": 1}]}}, schema, document)
    assert validate({**good, "rows": {"01012101": [{**rate, "kind": "certified"}]}}, schema, document)
    assert validate({**good, "rows": {"01012101": [{k: v for k, v in rate.items() if k != "igi"}]}}, schema, document)
    assert validate({k: v for k, v in good.items() if k != "tag"}, schema, document)
