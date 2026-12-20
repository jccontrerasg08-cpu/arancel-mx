from dataclasses import asdict
from datetime import date
from hashlib import sha256
import json

import pytest

from arancel_mx.certification.legal_shadow import verify_edition_catalog_coverage
from arancel_mx.sources.dof_edition_catalog import parse_edition_catalog
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from arancel_mx.sources.sidof import notes_by_date_url, parse_notes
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
        {"cod_nota": edition_id * 100, "cod_diario": edition_id, "edition": edition,
         "published_on": day.isoformat(), "title": "Nota"}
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

    notes = [dict(note) for note in retry.notes]
    notes[0]["title"] = "Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación"
    ledger.append(day=target, status="complete", notes=notes, editions=["MAT", "VES"])
    assert main(args) == 1
    omitted = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert not omitted["matches"]
    assert omitted["edition_catalog"]["missing_editions"] == []
    assert omitted["edition_catalog"]["ledger_candidates"]["missing_from_report"] == [notes[0]["cod_nota"]]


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


def test_ledger_candidates_report_unexpected_notes_and_exact_metadata_differences(tmp_path, catalog):
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    digest, _ = catalog
    day = date(2026, 10, 14)
    event = _record_day(ledger, day, [(240, "MAT"), (250, "VES")])
    candidate, other = (dict(note) for note in event.notes)
    candidate["title"] = "Decreto por el que se modifica la tarifa de la Ley"
    ledger.append(day=day, status="complete", notes=[candidate, other], editions=["MAT", "VES"])

    def check(report):
        return verify_edition_catalog_coverage(
            catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
            discovery_candidates=report,
        )["ledger_candidates"]

    assert check([candidate])["matches"]
    report = check([{**candidate, "title": "Alterado"}, other])
    assert report == {
        "matches": False, "missing_from_report": [], "unexpected_in_report": [other["cod_nota"]],
        "different_fields": [{"note_id": candidate["cod_nota"], "fields": ["title"]}],
    }


def test_cli_rejects_a_visible_dof_note_missing_from_the_ledger(tmp_path, catalog, capsys):
    digest, _ = catalog
    target = date(2026, 10, 14)
    ledger_path = tmp_path / "ledger.jsonl"
    ledger = DiscoveryLedger(ledger_path)
    event = _record_day(ledger, target, [(240, "MAT"), (250, "VES")])
    html = (
        '<span>Fecha: 14/10/2026 - Edición Vespertina</span>'
        '<td class="subtitle_azul"><a href="/nota_to_doc.php?codnota=900">PDF</a></td>'
        '<a href="/nota_detalle.php?codigo=25001">Nota publicada</a>'
    ).encode()
    index_digest = sha256(html).hexdigest()
    (tmp_path / index_digest).write_bytes(html)
    empty = tmp_path / "empty.json"
    empty.write_text("[]")
    report = tmp_path / "discovery.json"
    report.write_text(json.dumps({
        "status": "ok", "days_checked": [target.isoformat()], "failures": [],
        "backfill_remaining": False, "candidates": [], "unclassified_untitled_notes": [],
        "verified_index_headings": [{
            "date": target.isoformat(), "edition": "VES", "ids": [900],
            "url": "https://dof.gob.mx/index.php?year=2026&month=10&day=14&edicion=VES", "sha256": index_digest,
        }],
    }))
    args = [
        "--baseline", str(empty), "--operations", str(empty), "--evidence-dir", str(tmp_path),
        "--as-of", target.isoformat(), "--discovery-report", str(report),
        "--discovery-window", target.isoformat(), target.isoformat(), "--edition-catalog-sha256", digest,
        "--discovery-ledger", str(ledger_path),
    ]

    assert main(args) == 1
    comparison = json.loads(capsys.readouterr().out)["discovery_coverage"]["edition_catalog"]
    assert comparison["missing_editions"] == []
    assert comparison["ledger_candidates"]["matches"]
    check, = comparison["index_note_checks"]
    assert check["missing_note_ids"] == [25001]
    assert not check["matches"]

    ledger.append(
        day=target, status="complete", editions=["MAT", "VES"],
        notes=[*event.notes, {"cod_nota": 25001, "cod_diario": 250, "edition": "VES",
                            "published_on": target.isoformat(), "title": "Nota publicada"}],
    )
    assert main(args) == 0
    comparison = json.loads(capsys.readouterr().out)["discovery_coverage"]["edition_catalog"]
    assert comparison["index_note_checks"][0]["matches"]
    assert comparison["editions_without_verified_index"] == [
        {"day": target.isoformat(), "edition": "MAT", "cod_diario": 240},
    ]

    args.append("--require-index-coverage")
    assert main(args) == 1
    strict = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert not strict["matches"] and not strict["edition_catalog"]["index_coverage_complete"]
    morning = html.replace("Vespertina".encode(), "Matutina".encode()).replace(b"25001", b"24000")
    morning_digest = sha256(morning).hexdigest()
    (tmp_path / morning_digest).write_bytes(morning)
    updated = json.loads(report.read_text())
    updated["verified_index_headings"].append({
        "date": target.isoformat(), "edition": "MAT", "ids": [],
        "url": "https://dof.gob.mx/index.php?year=2026&month=10&day=14&edicion=MAT", "sha256": morning_digest,
    })
    report.write_text(json.dumps(updated))
    assert main(args) == 0
    complete = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert complete["matches"] and complete["edition_catalog"]["index_coverage_complete"]


def test_edition_comparison_rejects_a_duplicate_note_in_the_latest_event(tmp_path, catalog):
    digest, _ = catalog
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    day = date(2026, 10, 14)
    event = _record_day(ledger, day, [(240, "MAT"), (250, "VES")])
    ledger.append(day=day, status="complete", notes=[*event.notes, event.notes[0]], editions=["MAT", "VES"])
    with pytest.raises(ValueError, match="duplicate note ID"):
        verify_edition_catalog_coverage(
            catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
        )


def test_index_receipt_cannot_cover_two_editions_of_the_same_kind(tmp_path, catalog):
    _, payload = catalog
    payload["list"].insert(2, {"cod_diario": "245", "fecha": "14-Oct-2026", "edicion": "MAT"})
    payload["total_object"] += 1
    body = json.dumps(payload).encode()
    digest = sha256(body).hexdigest()
    (tmp_path / digest).write_bytes(body)
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    target = date(2026, 10, 14)
    _record_day(ledger, target, [(240, "MAT"), (245, "MAT"), (250, "VES")])
    report = verify_edition_catalog_coverage(
        catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(target, target),
        verified_indexes=[{
            "date": target.isoformat(), "edition": "MAT", "sha256": "a" * 64, "visible_note_ids": [24000],
        }],
    )
    assert not report["matches"] and report["missing_editions"] == []
    check, = report["index_note_checks"]
    assert not check["matches"] and check["catalog_edition_count"] == 2
    assert [entry["cod_diario"] for entry in report["editions_without_verified_index"]] == [240, 245, 250]


def test_edition_comparison_rejects_corrupted_catalog_bytes(tmp_path, catalog):
    digest, _ = catalog
    (tmp_path / digest).write_bytes(b"changed")
    day = date(2026, 10, 14)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_edition_catalog_coverage(
            catalog_digest=digest, evidence_dir=tmp_path, ledger=DiscoveryLedger(tmp_path / "absent"),
            window=(day, day),
        )


def test_sidof_capture_detects_missing_notes_outside_the_public_index(tmp_path, catalog):
    digest, _ = catalog
    day = date(2026, 10, 14)
    ledger = DiscoveryLedger(tmp_path / "ledger.jsonl")
    payload = {
        "messageCode": 200, "response": "OK",
        "NotasMatutinas": [
            {"codNota": 24000, "codDiario": 240, "fecha": "14-10-2026", "titulo": "Aviso"},
            {"codNota": 24001, "codDiario": 240, "fecha": "14-10-2026", "titulo": "Otro aviso"},
        ],
        "NotasVespertinas": [{"codNota": 25000, "codDiario": 250, "fecha": "14-10-2026", "titulo": "Aviso"}],
    }
    raw = json.dumps(payload).encode()
    raw_digest = sha256(raw).hexdigest()
    (tmp_path / raw_digest).write_bytes(raw)
    receipt = {"date": day.isoformat(), "url": notes_by_date_url(day), "sha256": raw_digest}
    notes = [{**asdict(note), "published_on": day.isoformat()} for note in parse_notes(payload)]
    ledger.append(day=day, status="complete", notes=[notes[0], notes[2]], editions=["MAT", "VES"])

    def verify(captures):
        return verify_edition_catalog_coverage(
            catalog_digest=digest, evidence_dir=tmp_path, ledger=ledger, window=(day, day),
            sidof_captures=captures, require_sidof_captures=True,
        )

    report = verify([receipt])
    assert not report["matches"] and report["missing_editions"] == []
    check, = report["sidof_captures"]["days"]
    assert check["missing_from_ledger"] == [24001]
    assert check["note_count"] == 3
    assert not verify([])["matches"]

    ledger.append(
        day=day, status="complete", notes=[notes[0], {**notes[1], "title": "Cambiado"}, notes[2]],
        editions=["MAT", "VES"],
    )
    check, = verify([receipt])["sidof_captures"]["days"]
    assert check["different_fields"] == [{"note_id": 24001, "fields": ["title"]}]

    ledger.append(day=day, status="complete", notes=notes, editions=["MAT", "VES"])
    assert verify([receipt])["matches"]
    (tmp_path / raw_digest).write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="daily SIDOF capture size or SHA-256 mismatch"):
        verify([receipt])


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
