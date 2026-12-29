from pathlib import Path

import pymupdf

from arancel_mx.parsers.pdf_ocr import extract_pdf_pages_with_ocr


def _write_image_only_pdf(path: Path) -> None:
    """Create a deterministic synthetic scan without Pillow or external assets."""
    svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="320">
      <rect width="100%" height="100%" fill="white"/>
      <text x="48" y="125" font-family="sans-serif" font-size="100" fill="black">
        ARANCEL OCR TEST
      </text>
      <text x="48" y="265" font-family="sans-serif" font-size="100" fill="black">
        2026
      </text>
    </svg>"""
    with pymupdf.open(stream=svg, filetype="svg") as svg_document:
        pdf_bytes = svg_document.convert_to_pdf()
    vector_pdf = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    pixmap = vector_pdf[0].get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)

    scanned_pdf = pymupdf.open()
    page = scanned_pdf.new_page(width=700, height=160)
    page.insert_image(page.rect, pixmap=pixmap)
    scanned_pdf.save(path)
    scanned_pdf.close()
    vector_pdf.close()


def test_real_tesseract_extracts_text_from_image_only_pdf(tmp_path):
    pdf_path = tmp_path / "synthetic-scan.pdf"
    _write_image_only_pdf(pdf_path)

    with pymupdf.open(pdf_path) as source:
        assert source[0].get_text("text").strip() == ""

    pages = extract_pdf_pages_with_ocr(
        pdf_path,
        language="spa+eng",
        dpi=200,
        min_native_chars=40,
    )

    assert len(pages) == 1
    assert pages[0]["page"] == 1
    assert pages[0]["method"] == "ocr"
    assert "ARANCEL" in str(pages[0]["text"]).upper()
    assert "2026" in str(pages[0]["text"])
