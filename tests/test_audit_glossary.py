"""The glossary audit inventories the local copy and reports differences without editing it."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("audit_glossary", ROOT / "scripts/audit_glossary.py")
assert spec and spec.loader
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

FIXTURE = ROOT / "tests/fixtures/glossary/official-capture-synthetic.json"


def test_inventory_covers_all_189_entries() -> None:
    entries = audit.load_local()
    report = audit.inventory(entries)
    assert report["total"] == 189
    assert sum(report["by_category"].values()) == 189
    assert report["duplicate_terms"] == []
    assert report["empty_definitions"] == []
    assert report["per_entry_source"] is False
    assert report["source"]["consulted_at"] == "2026-08-19"
    assert "ECEX" in report["cites_instrument_or_date"]  # cites the DOF decree of 11 April 1997


def test_comparison_separates_unchanged_changed_and_missing_terms() -> None:
    entries = audit.load_local()
    result = audit.compare(entries, json.loads(FIXTURE.read_text(encoding="utf-8")))
    assert result["unchanged"] == 1  # ANAM: only the final period differs, which normalization ignores
    assert [row["term"] for row in result["definition_changed"]] == ["CURP"]
    assert result["only_official"] == ["Término nuevo"]
    assert len(result["only_local"]) == 187
    assert result["official"]["retrieved_at"] == "2026-12-01"


def test_comparison_rejects_an_undated_capture() -> None:
    try:
        audit.compare([], {"source_url": "x", "entries": []})
    except ValueError as error:
        assert "retrieved_at" in str(error)
    else:  # pragma: no cover
        raise AssertionError("an undated capture must be rejected")


def test_the_script_never_writes_the_glossary(tmp_path: Path, capsys) -> None:
    before = audit.GLOSSARY.read_bytes()
    assert audit.main(["--official", str(FIXTURE), "--format", "markdown"]) == 0
    assert "Definición distinta: 1" in capsys.readouterr().out
    assert audit.GLOSSARY.read_bytes() == before
