"""Optional local OCR fallback for scanned official PDFs.

Native PDF text is always preferred. OCR is invoked only for pages whose
embedded text is below the configured threshold. This module extracts text
only; it never classifies, reconciles, certifies, or publishes legal changes.
"""

from __future__ import annotations

from pathlib import Path
import re

import pymupdf


_LANGUAGE_RE = re.compile(r"^[a-zA-Z0-9_+.-]{2,64}$")


def extract_pdf_pages_with_ocr(
    path: Path,
    *,
    language: str = "spa+eng",
    dpi: int = 200,
    min_native_chars: int = 40,
    max_pages: int = 100,
    tessdata: Path | None = None,
) -> list[dict[str, object]]:
    """Extract page text, using local Tesseract OCR only when native text is sparse.

    Requires the existing optional maintainer extra (PyMuPDF) and local
    Tesseract language data. No document is uploaded to a third-party service.

    Returned method is either native or ocr. OCR output is unverified evidence
    and must not be treated as a legal determination.
    """
    if not _LANGUAGE_RE.fullmatch(language):
        raise ValueError("language must contain only language identifiers")
    if not 72 <= dpi <= 400:
        raise ValueError("dpi must be between 72 and 400")
    if not 1 <= min_native_chars <= 10000:
        raise ValueError("min_native_chars must be between 1 and 10000")
    if not 1 <= max_pages <= 500:
        raise ValueError("max_pages must be between 1 and 500")
    if tessdata is not None and not Path(tessdata).is_dir():
        raise ValueError("tessdata must be an existing directory")

    results: list[dict[str, object]] = []
    with pymupdf.open(path) as document:
        if document.page_count > max_pages:
            raise ValueError(
                f"PDF has {document.page_count} pages; limit is {max_pages}"
            )
        for index, page in enumerate(document):
            native_text = page.get_text("text") or ""
            if len(native_text.strip()) >= min_native_chars:
                results.append(
                    {"page": index + 1, "method": "native", "text": native_text}
                )
                continue

            try:
                if tessdata is None:
                    text_page = page.get_textpage_ocr(
                        language=language, dpi=dpi, full=True
                    )
                else:
                    text_page = page.get_textpage_ocr(
                        language=language,
                        dpi=dpi,
                        full=True,
                        tessdata=str(tessdata),
                    )
                ocr_text = page.get_text("text", textpage=text_page) or ""
            except Exception as exc:
                raise RuntimeError(
                    f"Local OCR failed on PDF page {index + 1}: {exc}"
                ) from exc
            results.append(
                {"page": index + 1, "method": "ocr", "text": ocr_text}
            )
    return results
