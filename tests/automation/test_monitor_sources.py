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
