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
