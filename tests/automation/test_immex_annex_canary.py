from hashlib import sha256
import json

import pytest

from scripts import check_immex_annexes as canary


def test_source_checks_collect_hash_and_download_failures(tmp_path):
    reviewed = b"<table><tr><td>6401.10.01</td><td>Reviewed.</td></tr></table>"
    source = {
        key: {"url": "https://sidof.segob.gob.mx/notas/docFuente/5766797", "sha256": sha256(reviewed).hexdigest()}
        for key in canary.SOURCE_FILES
    }
    for filename in canary.SOURCE_FILES.values():
        (tmp_path / filename).write_bytes(reviewed)
    path = tmp_path / "annexI.html"
    evidence, checks = canary._check_sources(source, tmp_path)
    assert evidence == dict.fromkeys(canary.SOURCE_FILES, reviewed)
    assert all(check["status"] == "verified" for check in checks.values())
    with pytest.raises(ValueError, match="all five reviewed sources"):
        canary._check_sources({key: value for key, value in source.items() if key != "sugar"}, tmp_path)
    changed = reviewed + b"<!-- changed -->"
    path.write_bytes(changed)
    (tmp_path / "annexII.pdf").unlink()
    evidence, checks = canary._check_sources(source, tmp_path)
    assert evidence.keys() == {"textile", "rule8", "sugar"}
    assert checks["annexI"]["status"] == "sha256_mismatch"
    assert checks["annexI"]["actual_sha256"] == sha256(changed).hexdigest()
    assert checks["annexII"]["status"] == "unavailable"

    register = tmp_path / "register.json"
    original = {"reviewedOn": "2026-12-13", "sources": source, "annexI": {}, "annexII": {}}
    register.write_text(json.dumps(original), encoding="utf-8")
    report = tmp_path / "report.json"
    with pytest.raises(SystemExit, match="1"):
        canary.main(["--register", str(register), "--sources-dir", str(tmp_path), "--report", str(report), "--write"])
    assert json.loads(register.read_text()) == original
    result = json.loads(report.read_text())
    assert result["status"] == "source_check_failed"
    assert result["sources"] == checks
    assert result["changes"] == []
    assert "row_counts" not in result


def test_check_reports_drift_and_write_mode_preserves_metadata(tmp_path, monkeypatch, capsys):
    register = tmp_path / "register.json"
    report = tmp_path / "report.json"
    original = {"reviewedOn": "2026-12-13", "sources": {}, "annexI": {"64011001": "Old."}, "annexII": {}}
    rebuilt = {"annexI": {"64011001": "Reviewed."}, "annexII": {"17011205": ["A", "De remolacha."]}}
    register.write_text(json.dumps(original), encoding="utf-8")
    monkeypatch.setattr(canary, "_check_sources", lambda *_args: ({}, {}))
    monkeypatch.setattr(canary, "build", lambda *_args: rebuilt)
    with pytest.raises(SystemExit, match="1"):
        canary.main(["--register", str(register), "--report", str(report)])
    assert json.loads(register.read_text()) == original
    assert "annexI 64011001 changed, annexII 17011205 added" in capsys.readouterr().err
    result = json.loads(report.read_text())
    assert result["status"] == "row_drift"
    assert result["row_counts"] == {"annexI": 1, "annexII": 1}
    assert result["changes"] == [
        {"annex": "annexI", "code": "64011001", "action": "changed", "before": "Old.", "after": "Reviewed."},
        {"annex": "annexII", "code": "17011205", "action": "added", "before": None, "after": ["A", "De remolacha."]},
    ]

    assert canary.main(["--register", str(register), "--write"]) == 0
    assert json.loads(register.read_text()) == {**original, **rebuilt}

    with pytest.raises(SystemExit, match="2"):
        canary.main(["--register", str(register), "--report", str(register)])
    assert json.loads(register.read_text()) == {**original, **rebuilt}


def test_reviewed_sources_can_add_and_remove_rows_without_a_count_change_in_code(monkeypatch):
    # The layouts model the published Annex I, the 2024 removals and Rule 8.
    tables = {
        b"annexI": [[["6401.10.01", "Old."], ["6401.92.11", "New."]]],
        b"textile": [[], [], [["6101.20.03", "Removed."]]],
        b"rule8": [[["9802.00.26", "Rule 8."], ["9802.00.27", "Rule 8."]], []],
    }
    sections = {part: {f"1000000{i}": "Reviewed."} for i, part in enumerate("ABCDEF")}
    sections["C"]["61012003"] = "Removed."
    monkeypatch.setattr(canary, "_html_tables", tables.__getitem__)
    monkeypatch.setattr(canary, "_pdf_sections", lambda *_args: sections)
    evidence = {key: key.encode() for key in canary.SOURCE_FILES}

    rebuilt = canary.build(evidence)

    assert rebuilt["annexI"]["64019211"] == "New."
    assert "61012003" not in rebuilt["annexII"]
    assert rebuilt["annexII"]["98020027"] == ["G", "Rule 8."]
