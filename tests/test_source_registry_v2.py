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
