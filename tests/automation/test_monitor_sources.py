from datetime import datetime
from types import SimpleNamespace

from scripts import monitor_sources as monitor


def test_changed_page_and_outage_keep_last_known_hash(monkeypatch):
    now = datetime(2026, 12, 12, tzinfo=monitor.MEXICO_CITY)
    monkeypatch.setattr(monitor, "watch", lambda *a, **kw: {
        "days_checked": ["2026-12-10"], "failures": [{"date": "2026-12-11"}],
    })
    monkeypatch.setattr(monitor, "official_pages", lambda year: {
        "sat": "https://www.sat.gob.mx/a", "nico": "https://www.snice.gob.mx/b",
    })

    def fetch(session, url, *args, **kwargs):
        if "sat.gob" in url:
            raise TimeoutError()
        return SimpleNamespace(content=b"new")

    monkeypatch.setattr(monitor, "fetch_official_document", fetch)
    prior = {"sha256": "old"}
    report = monitor.scan({"retry": ["2026-12-10"], "sources": {"sat": prior, "nico": prior}}, now, True)
    assert report["retry"] == ["2026-12-11"]
    assert report["changed"] == ["nico"]
    assert report["sources"]["sat"] == prior
    assert report["unavailable"] == ["sat"]


def test_summary_surfaces_degraded_discovery_and_unresolved_notes():
    now = datetime(2026, 12, 17, 3, 30, tzinfo=monitor.MEXICO_CITY)
    report = {
        "status": "degraded",
        "unclassified_untitled_notes": [5807516, 5807610],
        "candidates": [{"cod_nota": 5807611}],
        "changed": [],
        "unavailable": [],
        "retry": [],
    }

    summary = monitor.format_summary(report, now)

    assert "descubrimiento degraded" in summary
    assert "2 notas sin título sin evidencia de índice" in summary
    assert "1 candidatos" in summary


def test_warning_names_the_actual_cause_of_incomplete_discovery():
    assert monitor.discovery_warning({"status": "ok", "failures": []}) is None
    outage = monitor.discovery_warning(
        {"status": "failed", "failures": [{"date": "2026-12-17"}], "unclassified_untitled_notes": []}
    )
    assert outage == "DOF discovery is failed: 1 SIDOF dates could not be read."
    assert "untitled" not in outage
    untitled = monitor.discovery_warning(
        {"status": "degraded", "failures": [], "unclassified_untitled_notes": [5807516]}
    )
    assert untitled == "DOF discovery is degraded: 1 untitled notes lack index-heading evidence."


def test_trust_page_recognises_the_incomplete_discovery_warning():
    """/trust marks a green run as incomplete by the start of this warning (frontend/src/automation-feed.js)."""
    import re
    from pathlib import Path

    feed = Path(__file__).resolve().parents[2] / "frontend" / "src" / "automation-feed.js"
    prefix = re.search(r"degradedWarning: '([^']+)'", feed.read_text(encoding="utf-8")).group(1)
    for report in (
        {"status": "degraded", "unclassified_untitled_notes": [1, 2]},
        {"status": "degraded", "failures": [{"date": "2026-12-21"}]},
        {"status": "failed"},
    ):
        assert monitor.discovery_warning(report).startswith(prefix)
    assert monitor.discovery_warning({"status": "ok"}) is None


def _scan_with(monkeypatch, report):
    seen = {}

    def fake_watch(*args, **kwargs):
        seen.update(kwargs)
        return report

    monkeypatch.setattr(monitor, "watch", fake_watch)
    monkeypatch.setattr(monitor, "official_pages", lambda year: {})
    now = datetime(2026, 12, 21, tzinfo=monitor.MEXICO_CITY)
    return monitor.scan({}, now, True), seen


def test_monitor_checks_untitled_notes_against_the_dof_index(monkeypatch):
    _report, seen = _scan_with(monkeypatch, {"days_checked": ["2026-12-21"], "failures": []})
    assert seen["verify_index"] is monitor.fetch_index_headings


def test_an_unreachable_dof_index_is_not_retried_but_still_named(monkeypatch):
    index_failure = {"date": "2026-12-21", "edition": "MAT", "source": "DOF index", "error": "ReadTimeout"}
    report, _seen = _scan_with(monkeypatch, {
        "days_checked": ["2026-12-21", "2026-12-20"],
        "failures": [index_failure, {"date": "2026-12-19", "error": "ConnectionError"}],
        "status": "degraded",
    })
    assert report["retry"] == ["2026-12-19"]
    assert monitor.discovery_warning(report) == (
        "DOF discovery is degraded: 1 SIDOF dates could not be read; 1 DOF index pages could not be read."
    )


def test_body_citations_list_notes_whose_title_the_filter_misses():
    from datetime import date

    from scripts.monitor_sources import body_citations, citations_table, format_summary

    captured = {
        date(2026, 11, 30): [
            {"code": "5805846", "title": "Resolución final de la investigación antidumping sobre vajillas | <b>",
             "url": "https://dof.gob.mx/nota_detalle.php?codigo=5805846", "tariff_items": ["6911.10.01"], "text_sha256": "a" * 64},
            {"code": "5804791", "title": "Acuerdo que modifica al diverso por el que se dan a conocer los Números de "
             "Identificación Comercial (NICO) y sus tablas de correlación.", "tariff_items": ["3917.40.01"]},
            {"code": "1", "title": "Aviso de deslinde", "tariff_items": []},
        ],
    }
    result = body_citations(["2026-11-30", "2026-12-01", "2026-11-30"], load_day=captured.get)
    assert [(n["date"], n["code"], n["tariff_items"]) for n in result["cited_in_body"]] == [("2026-11-30", "5805846", ["6911.10.01"])]
    assert result["capture_missing_days"] == ["2026-12-01"]
    table = citations_table(result)
    assert "\\| &lt;b&gt;" in table and "Sin captura todavía: 2026-12-01." in table
    report = {"candidates": [], "changed": [], "unavailable": [], "retry": [], **result}
    from datetime import datetime
    assert "1 notas que citan fracciones sin título arancelario" in format_summary(report, datetime(2026, 12, 1))
    assert "Ninguna en los días revisados." in citations_table({"cited_in_body": []})


def test_sidof_fallback_lists_the_captured_tariff_notes_of_days_sidof_did_not_answer():
    from datetime import date

    from scripts.monitor_sources import citations_table, sidof_fallback

    captured = {
        date(2026, 11, 24): [
            {"code": "5804791", "title": "Acuerdo que modifica al diverso por el que se dan a conocer los Números de "
             "Identificación Comercial (NICO) y sus tablas de correlación.", "tariff_items": ["3917.40.01"],
             "url": "https://dof.gob.mx/nota_detalle.php?codigo=5804791"},
            {"code": "5805846", "title": "Resolución final antidumping", "tariff_items": ["6911.10.01"]},
            {"code": "1", "title": "Aviso de deslinde", "tariff_items": []},
        ],
    }
    failures = [
        {"date": "2026-11-24", "error": "ConnectionError"},
        {"date": "2026-11-25", "source": "SIDOF", "error": "timeout"},
        {"date": "2026-11-24", "edition": "MAT", "source": "DOF index", "error": "x"},
    ]
    result = sidof_fallback(failures, load_day=captured.get)
    assert [n["code"] for n in result["sidof_fallback"]] == ["5804791", "5805846"]
    assert result["sidof_fallback_missing_days"] == ["2026-11-25"]
    table = citations_table({"cited_in_body": [], **result})
    assert "Respaldo para días que SIDOF no respondió" in table and "no se abre issue ni borrador" in table
    assert "Sin captura tampoco: 2026-11-25." in table
    assert sidof_fallback([], load_day=captured.get) == {"sidof_fallback": [], "sidof_fallback_missing_days": []}
    assert "Respaldo" not in citations_table({"cited_in_body": [], "sidof_fallback": [], "sidof_fallback_missing_days": []})
