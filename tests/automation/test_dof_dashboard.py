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


def test_conflict_stays_visible_after_listing_window_and_rechecks_new_bytes(monkeypatch):
    note = {"cod_nota": 5804791, "published_on": "2026-11-24", "title": "NICO"}
    doc = SimpleNamespace(content=b"Un documento modificado que requiere revision juridica.")
    monkeypatch.setattr(dof_review, "fetch_official_document", lambda *a, **kw: doc)
    first = dof_review.investigate([note], {}, date(2026, 11, 24))
    doc.content += b" Otra modificacion."
    later = dof_review.investigate([], first, date(2026, 12, 12))
    row = later["documents"]["5804791"]
    assert row["status"] == "conflict"
    assert row["changed_from"] == first["documents"]["5804791"]["sha256"]
    assert "Conflicto" in dof_review.dashboard({
        **later, "sources": {}, "changed": [], "unavailable": [],
    })


def test_monitor_never_sends_rows_for_inference_even_with_legacy_token(monkeypatch):
    import requests

    def unexpected_post(*args, **kwargs):
        raise AssertionError("Monitor must not send evidence to an inference service")

    monkeypatch.setenv("MODELS_TOKEN", "unused")
    monkeypatch.setattr(requests, "post", unexpected_post)
    note = {"cod_nota": 123, "published_on": "2026-11-24", "title": "NICO"}
    html = (b"<table><tr><th>NICO</th><th>Descripcion</th></tr>"
            b"<tr><td>3917.22.03</td><td>01</td><td>SUPRIMIDO</td></tr></table>")
    monkeypatch.setattr(dof_review, "fetch_official_document",
                        lambda *a, **kw: SimpleNamespace(content=html))
    report = dof_review.investigate([note], {}, date(2026, 12, 12))
    assert report["documents"]["123"]["rows"][0]["operation"] == "suppress"
    assert report["documents"]["123"]["status"] == "review"
