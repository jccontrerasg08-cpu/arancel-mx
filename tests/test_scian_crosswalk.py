"""Contracts that prevent invented SCIAN assignments when the source changes."""

from __future__ import annotations

import hashlib
from importlib.resources import files
import json

import pytest

from scripts.build_scian_crosswalk import lookup, validate_rows


def test_explicit_fraction_does_not_impute_a_new_nico() -> None:
    rows = [
        ("0301.99.01", "Restricted fraction", None, "112516", "Piscicultura"),
        ("0101.21.01.00", "Horse", None, "112920", "Équidos"),
    ]
    records = validate_rows(rows, expected_counts={8: 1, 10: 1})
    crosswalk = {
        "mappings": {record["code"]: record["scian_class"] for record in records},
        "classes": {record["scian_class"]: record["scian_name"] for record in records},
    }
    assert lookup(crosswalk, "0301.99.01")["scian_class"] == "112516"
    assert lookup(crosswalk, "0301.99.01.01") == {
        "status": "not_in_2025_source", "code": "0301990101"
    }


def test_duplicate_and_invalid_classes_fail_closed() -> None:
    row = ("0101.21.01.00", "Horse", None, "112920", "Équidos")
    with pytest.raises(ValueError, match="Duplicate TIGIE code"):
        validate_rows([row, row], expected_counts={10: 2})
    with pytest.raises(ValueError, match="Invalid SCIAN class"):
        validate_rows([(row[0], row[1], None, "11292", row[4])], expected_counts={10: 1})


def test_packaged_official_mapping_matches_source_contract() -> None:
    raw = files("arancel_mx").joinpath("sources/scian_2025.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "fd8b8675c53e7872fdd9ad9665dab1310afc45059845a38218543d1e92272669"
    )
    data = json.loads(raw)
    assert data["source"]["sha256"] == (
        "50100ee65a3dd80aa57d1b413ae0b39cdd1267a6b3bf3326ca5121b9734674e0"
    )
    assert data["source"]["tigie_cutoff"] == "2025-10-31"
    mapping = data["mappings"]
    assert len(mapping) == 11_495
    assert sum(len(code) == 8 for code in mapping) == 43
    assert sum(len(code) == 10 for code in mapping) == 11_452
    assert mapping["0101210100"] == "112920"
    assert mapping["03019901"] == "112516"
    assert "0301990101" not in mapping
    assert data["classes"]["112920"] == "Explotación de équidos"
