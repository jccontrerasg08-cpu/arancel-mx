from datetime import date
from hashlib import sha256
import json

import pytest

from arancel_mx.certification.legal_shadow import verify_edition_catalog_coverage
from arancel_mx.sources.dof_edition_catalog import parse_edition_catalog
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from scripts.rehearse_legal_shadow import main


@pytest.fixture
def catalog(tmp_path):
    payload = {
        "total_object": 4,
        "list": [
            {"cod_diario": "300", "fecha": "15-Oct-2026", "edicion": "MAT"},
            {"cod_diario": "240", "fecha": "14-Oct-2026", "edicion": "MAT"},
            {"cod_diario": "250", "fecha": "14-Oct-2026", "edicion": "VES"},
            {"cod_diario": "200", "fecha": "12-Oct-2026", "edicion": "MAT"},
        ],
    }
    content = json.dumps(payload).encode()
    digest = sha256(content).hexdigest()
    (tmp_path / digest).write_bytes(content)
    return digest, payload


def _record_day(ledger, day, edition_ids):
    notes = [
        {"cod_diario": edition_id, "edition": edition, "published_on": day.isoformat(), "title": "Nota"}
        for edition_id, edition in edition_ids
    ]
    return ledger.append(day=day, status="complete", notes=notes, editions=[note["edition"] for note in notes])


def test_cli_detects_missing_edition_on_a_checked_day_and_accepts_a_ledger_retry(tmp_path, catalog, capsys):
    digest, _ = catalog
    ledger_path = tmp_path / "ledger.jsonl"
    ledger = DiscoveryLedger(ledger_path)
    before = date(2026, 10, 13)
    target = date(2026, 10, 14)
    _record_day(ledger, before, [])
    _record_day(ledger, target, [(240, "MAT")])
    empty = tmp_path / "empty.json"
    empty.write_text("[]")
    report = tmp_path / "discovery.json"
    report.write_text(json.dumps({
        "status": "ok", "days_checked": [before.isoformat(), target.isoformat()], "failures": [],
        "backfill_remaining": False, "candidates": [], "unclassified_untitled_notes": [],
    }))
    args = [
        "--baseline", str(empty), "--operations", str(empty), "--evidence-dir", str(tmp_path),
        "--as-of", target.isoformat(), "--discovery-report", str(report),
        "--discovery-window", before.isoformat(), target.isoformat(),
    ]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["discovery_coverage"]["matches"]
    args += ["--edition-catalog-sha256", digest, "--discovery-ledger", str(ledger_path)]

    assert main(args) == 1
    failed = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert failed["window"]["matches"]
    assert not failed["matches"]
    assert failed["edition_catalog"]["missing_editions"] == [
        {"day": target.isoformat(), "edition": "VES", "cod_diario": 250},
    ]

    retry = _record_day(ledger, target, [(240, "MAT"), (250, "VES")])
    assert main(args) == 0
    recovered = json.loads(capsys.readouterr().out)
    coverage = recovered["discovery_coverage"]["edition_catalog"]
    assert coverage["matches"] and coverage["ledger_event_hashes"][target.isoformat()] == retry.event_hash
    assert not recovered["publishable"]


@pytest.mark.parametrize("day", [date(2026, 10, 11), date(2026, 10, 12), date(2026, 10, 15)])
def test_catalog_edges_and_earlier_days_cannot_confirm_edition_coverage(tmp_path, catalog, day):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    digest, _ = catalog
    edition_ids = {date(2026, 10, 12): [(200, "MAT")], date(2026, 10, 15): [(300, "MAT")]}
    _record_day(ledger, day, edition_ids.get(day, []))
    report = verify_edition_catalog_coverage(
        catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
    )
    assert not report["matches"] and not report["within_catalog"]
    assert report["missing_editions"] == report["unexpected_editions"] == []


def test_edition_comparison_requires_a_ledger_event_on_a_day_without_editions(tmp_path, catalog):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    digest, _ = catalog
    day = date(2026, 10, 13)
    report = verify_edition_catalog_coverage(
        catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
    )
    assert report["within_catalog"] and not report["matches"]
    assert report["ledger_window"]["missing_ranges"] == [{"start": day.isoformat(), "end": day.isoformat()}]


def test_wrong_edition_kind_is_reported_as_missing_and_unexpected(tmp_path, catalog):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    digest, _ = catalog
    day = date(2026, 10, 14)
    _record_day(ledger, day, [(240, "MAT"), (250, "EXT")])
    report = verify_edition_catalog_coverage(
        catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
    )
    assert not report["matches"]
    assert report["missing_editions"] == [{"day": day.isoformat(), "edition": "VES", "cod_diario": 250}]
    assert report["unexpected_editions"] == [{"day": day.isoformat(), "edition": "EXT", "cod_diario": 250}]


def test_edition_comparison_rejects_corrupted_catalog_bytes(tmp_path, catalog):
    digest, _ = catalog
    (tmp_path / digest).write_bytes(b"changed")
    day = date(2026, 10, 14)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_edition_catalog_coverage(
            catalog_digest=digest, evidence_dir=tmp_path, ledger=DiscoveryLedger(tmp_path / "absent"),
            window=(day, day),
        )


@pytest.mark.parametrize("change", ["truncated", "duplicate", "wrong_order"])
def test_catalog_parser_rejects_unreliable_edition_inventory(catalog, change):
    _, payload = catalog
    rows = payload["list"]
    if change == "truncated":
        rows.pop()
    elif change == "duplicate":
        rows[-1]["cod_diario"] = rows[0]["cod_diario"]
    else:
        rows.reverse()
    with pytest.raises(ValueError, match="DOF edition catalog"):
        parse_edition_catalog(json.dumps(payload).encode())
