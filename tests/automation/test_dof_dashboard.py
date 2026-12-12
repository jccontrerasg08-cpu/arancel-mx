from datetime import date
from types import SimpleNamespace

from scripts import dof_review


def test_monitor_rejects_changed_evidence_and_separates_remedies(monkeypatch):
    note = {"cod_nota": 5804791, "published_on": "2026-11-24", "title": "NICO"}
    html = b"<p>Documento modificado. No se puede aplicar esta version sin una nueva revision.</p>"
    monkeypatch.setattr(dof_review, "fetch_official_document",
                        lambda *a, **kw: SimpleNamespace(content=html))
    detected = dof_review.investigate([note], {}, date(2026, 12, 12))
    assert detected["documents"]["5804791"]["status"] == "conflict"
    note.update(cod_nota=5807127, title="Cuota compensatoria")
    detected = dof_review.investigate([note], {}, date(2026, 12, 12))
    assert detected["documents"]["5807127"]["status"] == "trade_remedy"
    assert "Cuota compensatoria" in dof_review.dashboard({
        **detected, "sources": {}, "changed": [], "unavailable": [],
    })


def test_failed_download_retains_previous_document_and_queue(monkeypatch):
    def broken(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(dof_review, "fetch_official_document", broken)
    note = {"cod_nota": 123, "published_on": "2026-11-24", "title": "Acuerdo"}
    old = {"pending_documents": {"123": note}, "documents": {"123": {"sha256": "old"}}}
    assert dof_review.investigate([], old, date(2026, 12, 12)) == old
