"""Shadow-only capture of complete official DOF edition PDFs.

This module preserves source bytes and their identity. It does not validate
PDF signatures, interpret instruments, or authorize a legal operation.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from arancel_mx.sources.capture import capture_document
from arancel_mx.sources.http import build_official_session, fetch_official_document
from arancel_mx.sources.sidof import SIDOF_ALLOWED_HOSTS, DofNote, is_tariff_relevant

MAX_SIGNED_EDITION_BYTES = 200 * 1024 * 1024


def capture_signed_edition_pdfs(
    notes: Sequence[DofNote], *, evidence_dir: Path
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Capture one bounded, hash-addressed PDF per tariff-relevant DOF edition.

    The capture is opt-in and is intended for dry-run evidence collection. A
    failed or missing PDF is returned as a failure so the caller can keep the
    corresponding discovery day degraded and its checkpoint unconfirmed.
    """
    groups: dict[tuple[str, str, int], list[DofNote]] = {}
    for note in notes:
        if is_tariff_relevant(note.title):
            key = (note.published_on.isoformat(), note.edition, note.cod_diario)
            groups.setdefault(key, []).append(note)

    receipts: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    with build_official_session() as session:
        for (published_at, edition, cod_diario), edition_notes in sorted(groups.items()):
            note_ids = sorted({note.cod_nota for note in edition_notes})
            source_url = edition_notes[0].edition_pdf_url
            try:
                if any(not note.has_pdf for note in edition_notes):
                    raise ValueError("SIDOF does not declare a signed edition PDF for every candidate note")
                if any(note.edition_pdf_url != source_url for note in edition_notes):
                    raise ValueError("candidate notes disagree on their signed edition PDF URL")
                document = fetch_official_document(
                    session,
                    source_url,
                    SIDOF_ALLOWED_HOSTS,
                    ("application/pdf",),
                    timeout_s=120.0,
                    max_bytes=MAX_SIGNED_EDITION_BYTES,
                )
                if document.requested_url != source_url or document.final_url != source_url:
                    raise ValueError("signed edition PDF URL redirected or changed")
                if document.media_type.lower() != "application/pdf":
                    raise ValueError("signed edition response is not application/pdf")
                if not document.content.startswith(b"%PDF-"):
                    raise ValueError("signed edition response has no PDF header")
                metadata = {
                    "source_id": f"sidof-edition-{cod_diario}",
                    "kind": "signed_edition_pdf",
                    "observed_at": published_at,
                    "published_at": published_at,
                    "edition": edition,
                    "note_ids": note_ids,
                    "source_url": source_url,
                    "filename": f"{cod_diario}.pdf",
                    "retrieved_at": document.retrieved_at.isoformat(),
                }
                captured = capture_document(document.content, metadata, evidence_dir)
                receipts.append({
                    "date": published_at,
                    "edition": edition,
                    "cod_diario": cod_diario,
                    "note_ids": note_ids,
                    "url": source_url,
                    "sha256": captured.sha256,
                    "size": len(document.content),
                    "path": captured.path.relative_to(evidence_dir).as_posix(),
                    "manifest": captured.manifest_path.relative_to(evidence_dir).as_posix(),
                })
            except Exception as error:
                failures.append({
                    "date": published_at,
                    "edition": edition,
                    "source": "SIDOF signed edition PDF",
                    "error": f"{type(error).__name__}: {error}"[:300],
                    "note_ids": ",".join(str(value) for value in note_ids),
                })
    return receipts, failures
