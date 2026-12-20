from __future__ import annotations

from datetime import date
from hashlib import sha256
import json

from arancel_mx.certification.legal_shadow import _compare_sidof_captures
from arancel_mx.sources.dof_ledger import DiscoveryEvent, GENESIS


def _capture(tmp_path, day: date):
    payload = {
        "messageCode": 200,
        "response": "OK",
        "NotasMatutinas": [{
            "codNota": 5809001,
            "codDiario": 331900,
            "fecha": day.strftime("%d-%m-%Y"),
            "codSeccion": "1",
            "titulo": "Acuerdo arancelario",
            "codOrgaDos": "SE",
            "pagina": 1,
            "existeDoc": "S",
            "existePdf": "S",
        }],
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    digest = sha256(raw).hexdigest()
    (tmp_path / digest).write_bytes(raw)
    note = {
        "cod_nota": 5809001,
        "cod_diario": 331900,
        "published_on": day.isoformat(),
        "edition": "MAT",
        "section": "1",
        "title": "Acuerdo arancelario",
        "organism": "SE",
        "page": 1,
        "has_doc": True,
        "has_pdf": True,
    }
    event = DiscoveryEvent.create(
        day=day, status="complete", editions=["MAT"], notes=[note], failures=[],
        previous_hash=GENESIS,
    )
    receipt = {
        "date": day.isoformat(),
        "url": f"https://sidofqa.segob.gob.mx/dof/sidof/notas/{day:%d-%m-%Y}",
        "sha256": digest,
    }
    return receipt, event


def test_sidof_capture_coverage_reports_each_missing_calendar_day(tmp_path):
    day = date(2026, 12, 15)
    receipt, event = _capture(tmp_path, day)

    result = _compare_sidof_captures(
        [receipt], {day.isoformat(): event}, evidence_dir=tmp_path,
        window=(day, date(2026, 12, 16)),
    )

    assert result["matches"] is False
    assert result["missing_capture_days"] == ["2026-12-16"]
    assert result["unexpected_capture_days"] == []
    assert result["days"][0]["matches"] is True


def test_sidof_capture_coverage_has_no_missing_days_for_complete_window(tmp_path):
    first = date(2026, 12, 15)
    second = date(2026, 12, 16)
    receipt_a, event_a = _capture(tmp_path, first)
    receipt_b, event_b = _capture(tmp_path, second)

    result = _compare_sidof_captures(
        [receipt_b, receipt_a],
        {first.isoformat(): event_a, second.isoformat(): event_b},
        evidence_dir=tmp_path, window=(first, second),
    )

    assert result["matches"] is True
    assert result["missing_capture_days"] == []
    assert result["unexpected_capture_days"] == []
    assert [row["date"] for row in result["days"]] == ["2026-12-15", "2026-12-16"]
