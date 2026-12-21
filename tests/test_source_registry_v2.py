from __future__ import annotations
from scripts.validate_source_registry_v2 import validate_registry

def fixture() -> dict:
    return {
        "schema_version": "2.0.0",
        "catalog_id": "mx.foreign-trade.sources",
        "generated_at": "2026-12-19T12:00:00Z",
        "sources": [{
            "source_id": "src.example.authority.collection",
            "authority_id": "auth.example",
            "collection_id": "col.example.laws",
            "channel_id": "chn.example.html",
            "name": "Synthetic source fixture",
            "jurisdiction": "federal",
            "roles": ["legal_discovery"],
            "canonical_url": "https://example.test/index",
            "allowed_hosts": ["example.test"],
            "media_types": ["text/html"],
            "discovery": {"method": "html_index", "entrypoints": ["https://example.test/index"]},
            "cadence": {"mode": "weekly", "max_age_days": 14},
            "terms": {"status": "not_reviewed", "redistribution": "unknown", "reviewed_at": None},
            "retention": "metadata_only",
            "fallback_source_ids": [],
            "coverage": {"universe": "Synthetic fixture only", "status": "unknown", "last_verified_at": None, "limitations": ["Not an official source record"]}
        }]
    }

def test_synthetic_catalog_is_valid():
    assert validate_registry(fixture()) == []

def test_duplicate_source_ids_are_rejected():
    data = fixture()
    data["sources"].append(dict(data["sources"][0]))
    assert any("duplicate ID" in e for e in validate_registry(data))

def test_non_https_and_non_allowlisted_hosts_are_rejected():
    data = fixture()
    data["sources"][0]["canonical_url"] = "http://example.test/index"
    data["sources"][0]["discovery"]["entrypoints"] = ["https://outside.test/index"]
    errors = validate_registry(data)
    assert any("absolute HTTPS" in e for e in errors)
    assert any("not allowlisted" in e for e in errors)

def test_unknown_fields_and_roles_fail_closed():
    data = fixture()
    data["unexpected"] = True
    data["sources"][0]["roles"] = ["unrecognized"]
    errors = validate_registry(data)
    assert any("unknown field" in e for e in errors)
    assert any("unknown role" in e for e in errors)

def test_bad_cadence_and_empty_coverage_are_rejected():
    data = fixture()
    data["sources"][0]["cadence"]["max_age_days"] = 0
    data["sources"][0]["coverage"]["universe"] = ""
    errors = validate_registry(data)
    assert any("max_age_days" in e for e in errors)
    assert any("coverage.universe" in e for e in errors)

def test_unknown_fallback_is_rejected():
    data = fixture()
    data["sources"][0]["fallback_source_ids"] = ["src.missing"]
    assert any("unknown source" in e for e in validate_registry(data))

def test_malformed_nested_values_return_errors_without_crashing():
    data = fixture()
    source = data["sources"][0]
    source["retention"] = []
    source["discovery"]["method"] = []
    source["cadence"]["mode"] = []
    source["terms"]["status"] = []
    source["coverage"]["status"] = []
    errors = validate_registry(data)
    assert any("retention" in e for e in errors)
    assert any("discovery.method" in e for e in errors)
    assert any("cadence.mode" in e for e in errors)
    assert any("terms.status" in e for e in errors)
    assert any("coverage.status" in e for e in errors)


def test_hosts_follow_the_schema_lowercase_pattern():
    # The JSON Schema pattern is ^[a-z0-9.-]+$; the validator used to accept "Example.test".
    data = fixture()
    data["sources"][0]["allowed_hosts"] = ["Example.test"]
    assert any("allowed_hosts" in e for e in validate_registry(data))


def test_a_source_cannot_be_its_own_fallback():
    data = fixture()
    data["sources"][0]["fallback_source_ids"] = [data["sources"][0]["source_id"]]
    assert any("own fallback" in e for e in validate_registry(data))


# --- Malformed nested JSON types (P1 acceptance: explicit negative tests) ---------------------------------------
import copy
import json
from pathlib import Path

import pytest

from scripts import validate_source_registry_v2 as v2

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / "schemas" / "source-registry-v2.schema.json").read_text(encoding="utf-8"))
SOURCE_SCHEMA = SCHEMA["$defs"]["source"]


def _set(path: tuple, value: object):
    def mutate(data: dict) -> None:
        target = data
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return mutate


S = ("sources", 0)
MALFORMED = {
    "source is a string": (_set(S, "src.example"), "sources[0]: expected object"),
    "discovery is a list": (_set(S + ("discovery",), []), "sources[0].discovery"),
    "cadence is a string": (_set(S + ("cadence",), "weekly"), "sources[0].cadence"),
    "terms is null": (_set(S + ("terms",), None), "sources[0].terms"),
    "coverage is a list": (_set(S + ("coverage",), []), "sources[0].coverage"),
    "limitations is a string": (_set(S + ("coverage", "limitations"), "none"), "coverage.limitations"),
    "limitations holds a number": (_set(S + ("coverage", "limitations"), [1]), "coverage.limitations"),
    "entrypoints is an object": (_set(S + ("discovery", "entrypoints"), {"url": "https://example.test/index"}), "discovery.entrypoints"),
    "entrypoint is a number": (_set(S + ("discovery", "entrypoints"), [1]), "discovery.entrypoints[0]"),
    "roles is a string": (_set(S + ("roles",), "legal_discovery"), "roles"),
    "roles holds a number": (_set(S + ("roles",), [1]), "roles"),
    "allowed_hosts is a string": (_set(S + ("allowed_hosts",), "example.test"), "allowed_hosts"),
    "media_types is a string": (_set(S + ("media_types",), "text/html"), "media_types"),
    "media_types repeats a value": (_set(S + ("media_types",), ["text/html", "text/html"]), "media_types"),
    "fallback ids is a string": (_set(S + ("fallback_source_ids",), "src.other"), "fallback_source_ids"),
    "fallback id without src. prefix": (_set(S + ("fallback_source_ids",), ["other"]), "expected src.* IDs"),
    "name is a number": (_set(S + ("name",), 5), "name"),
    "jurisdiction is a list": (_set(S + ("jurisdiction",), ["federal"]), "jurisdiction"),
    "universe is a number": (_set(S + ("coverage", "universe"), 1), "coverage.universe"),
    "max_age_days is null": (_set(S + ("cadence", "max_age_days"), None), "max_age_days"),
    "max_age_days is a float": (_set(S + ("cadence", "max_age_days"), 7.5), "max_age_days"),
    "max_age_days is a bool": (_set(S + ("cadence", "max_age_days"), True), "max_age_days"),
    "max_age_days is a string": (_set(S + ("cadence", "max_age_days"), "14"), "max_age_days"),
    "terms.url is a number": (_set(S + ("terms", "url"), 3), "terms.url"),
    "reviewed_at is a number": (_set(S + ("terms", "reviewed_at"), 20261219), "terms.reviewed_at"),
    "reviewed_at is a timestamp": (_set(S + ("terms", "reviewed_at"), "2026-12-19T12:00:00Z"), "terms.reviewed_at"),
    "reviewed_at in basic format": (_set(S + ("terms", "reviewed_at"), "20261219"), "terms.reviewed_at"),
    "last_verified_at as ISO week": (_set(S + ("coverage", "last_verified_at"), "2026-W51-6"), "coverage.last_verified_at"),
    "generated_at is date only": (_set(("generated_at",), "2026-12-19"), "generated_at"),
    "generated_at has no offset": (_set(("generated_at",), "2026-12-19T12:00:00"), "generated_at"),
    "generated_at offset minute is 60": (_set(("generated_at",), "2026-12-19T12:00:00+00:60"), "generated_at"),
    "generated_at offset hour is 24": (_set(("generated_at",), "2026-12-19T12:00:00+24:00"), "generated_at"),
    "generated_at is a number": (_set(("generated_at",), 1766145600), "generated_at"),
    "sources is an object": (_set(("sources",), {}), "sources: expected array"),
    "schema_version is a number": (_set(("schema_version",), 2), "schema_version"),
}


@pytest.mark.parametrize("case", sorted(MALFORMED))
def test_malformed_nested_types_are_rejected_with_a_located_error(case):
    mutate, expected = MALFORMED[case]
    data = fixture()
    mutate(data)
    errors = validate_registry(data)
    assert any(expected in e for e in errors), errors


@pytest.mark.parametrize("payload", [[], "catalog", 2, None])
def test_a_non_object_catalog_is_rejected(payload):
    assert validate_registry(payload) == ["$: expected object"]


def test_rfc3339_variants_the_schema_allows_still_pass():
    data = fixture()
    data["generated_at"] = "2026-12-19t12:00:00.250-06:00"
    data["sources"][0]["terms"]["reviewed_at"] = "2026-12-19"
    data["sources"][0]["coverage"]["last_verified_at"] = "2026-12-19"
    data["sources"][0]["cadence"].pop("max_age_days")
    assert validate_registry(data) == []


def test_impossible_calendar_dates_are_rejected():
    data = fixture()
    data["sources"][0]["terms"]["reviewed_at"] = "2026-02-30"
    assert any("terms.reviewed_at" in e for e in validate_registry(data))


def test_validation_does_not_mutate_the_catalog():
    data = fixture()
    MALFORMED["terms is null"][0](data)
    before = copy.deepcopy(data)
    validate_registry(data)
    assert data == before


# --- JSON Schema / validator parity ------------------------------------------------------------------------------
# No JSON Schema engine is a dependency, so parity is checked structurally: every required field, enum and ID
# pattern in the schema must be the one the standard-library validator enforces. A schema edit that is not
# mirrored in the validator (or the reverse) fails here instead of silently drifting.

def test_top_level_fields_match_the_schema():
    assert set(SCHEMA["required"]) == v2.TOP == set(SCHEMA["properties"])
    assert SCHEMA["additionalProperties"] is False


def test_source_fields_match_the_schema():
    assert set(SOURCE_SCHEMA["required"]) == v2.FIELDS == set(SOURCE_SCHEMA["properties"])
    assert SOURCE_SCHEMA["additionalProperties"] is False


@pytest.mark.parametrize(("enum_key", "schema_path"), [
    ("jurisdiction", ("jurisdiction", "enum")),
    ("roles", ("roles", "items", "enum")),
    ("discovery", ("discovery", "properties", "method", "enum")),
    ("cadence", ("cadence", "properties", "mode", "enum")),
    ("terms_status", ("terms", "properties", "status", "enum")),
    ("redistribution", ("terms", "properties", "redistribution", "enum")),
    ("retention", ("retention", "enum")),
    ("coverage", ("coverage", "properties", "status", "enum")),
])
def test_enums_match_the_schema(enum_key, schema_path):
    node = SOURCE_SCHEMA["properties"]
    for key in schema_path:
        node = node[key]
    assert set(node) == v2.ENUMS[enum_key]


def test_enum_table_has_no_entry_the_schema_lacks():
    assert set(v2.ENUMS) == {"jurisdiction", "roles", "discovery", "cadence", "terms_status", "redistribution", "retention", "coverage"}


@pytest.mark.parametrize("field", sorted(v2.ID_PATTERNS))
def test_stable_id_patterns_match_the_schema(field):
    assert SOURCE_SCHEMA["properties"][field]["pattern"] == f"^{v2.ID_PATTERNS[field]}$"


@pytest.mark.parametrize(("name", "keys"), [
    ("discovery", {"method", "entrypoints"}),
    ("cadence", {"mode", "max_age_days"}),
    ("terms", {"status", "url", "redistribution", "reviewed_at"}),
    ("coverage", {"universe", "status", "last_verified_at", "limitations"}),
])
def test_nested_objects_are_closed_with_the_same_keys(name, keys):
    node = SOURCE_SCHEMA["properties"][name]
    assert node["additionalProperties"] is False
    assert set(node["properties"]) == keys


@pytest.mark.parametrize("field", ["roles", "allowed_hosts", "media_types", "fallback_source_ids"])
def test_unique_arrays_in_the_schema_reject_duplicates(field):
    node = SOURCE_SCHEMA["properties"][field]
    assert node.get("uniqueItems") is True
    data = fixture()
    source = data["sources"][0]
    if field == "fallback_source_ids":
        other = copy.deepcopy(source)
        other["source_id"] = "src.example.other"
        data["sources"].append(other)
        source[field] = ["src.example.other", "src.example.other"]
    else:
        source[field] = [source[field][0], source[field][0]]
    assert any(field in e for e in validate_registry(data))
