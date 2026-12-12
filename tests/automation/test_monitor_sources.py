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
