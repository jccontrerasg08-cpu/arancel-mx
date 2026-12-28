import hashlib
import json
from datetime import date, datetime, timezone

import arancel_mx.sources.dof_signed_capture as signed_capture
from arancel_mx.sources.dof_signed_capture import capture_signed_edition_pdfs
from arancel_mx.sources.http import FetchedDocument
from arancel_mx.sources.sidof import DofNote


def _note(cod_nota: int = 5800977, *, has_pdf: bool = True) -> DofNote:
    return DofNote(
        cod_nota=cod_nota,
        cod_diario=330185,
        published_on=date(2026, 10, 13),
        edition="MAT",
        section="",
        title="Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación y de Exportación",
        organism="",
        page=5,
        has_doc=True,
        has_pdf=has_pdf,
    )


class _Session:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def _document(url: str, content: bytes = b"%PDF-1.7\\nfixture\\n") -> FetchedDocument:
    return FetchedDocument(
        requested_url=url,
        final_url=url,
        media_type="application/pdf",
        content=content,
        retrieved_at=datetime(2026, 12, 27, tzinfo=timezone.utc),
    )


def test_capture_signed_edition_is_hash_addressed_and_groups_notes(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(signed_capture, "build_official_session", _Session)

    def fetch(session, url, hosts, media_types, timeout_s, max_bytes):
        calls.append((url, hosts, media_types, timeout_s, max_bytes))
        return _document(url)

    monkeypatch.setattr(signed_capture, "fetch_official_document", fetch)
    receipts, failures = capture_signed_edition_pdfs([_note(), _note(5800978)], evidence_dir=tmp_path)

    assert failures == []
    assert len(calls) == 1
    assert len(receipts) == 1
    receipt = receipts[0]
    assert receipt["note_ids"] == [5800977, 5800978]
    assert receipt["sha256"] == hashlib.sha256(b"%PDF-1.7\\nfixture\\n").hexdigest()
    assert (tmp_path / receipt["path"]).read_bytes().startswith(b"%PDF-")
    manifest = json.loads((tmp_path / receipt["manifest"]).read_text(encoding="utf-8"))
    assert manifest["note_ids"] == [5800977, 5800978]
    assert manifest["kind"] == "signed_edition_pdf"


def test_capture_rejects_html_or_redirected_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(signed_capture, "build_official_session", _Session)
    monkeypatch.setattr(
        signed_capture,
        "fetch_official_document",
        lambda session, url, *args, **kwargs: FetchedDocument(
            requested_url=url,
            final_url="https://sidofqa.segob.gob.mx/other.pdf",
            media_type="text/html",
            content=b"<html>not a PDF</html>",
            retrieved_at=datetime(2026, 12, 27, tzinfo=timezone.utc),
        ),
    )

    receipts, failures = capture_signed_edition_pdfs([_note()], evidence_dir=tmp_path)

    assert receipts == []
    assert len(failures) == 1
    assert "redirected or changed" in failures[0]["error"]
    assert list(tmp_path.rglob("*.pdf")) == []


def test_missing_pdf_flag_blocks_capture(tmp_path, monkeypatch):
    monkeypatch.setattr(signed_capture, "build_official_session", _Session)
    monkeypatch.setattr(
        signed_capture,
        "fetch_official_document",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not fetch")),
    )

    receipts, failures = capture_signed_edition_pdfs([_note(has_pdf=False)], evidence_dir=tmp_path)

    assert receipts == []
    assert "does not declare" in failures[0]["error"]
