from pathlib import Path
import shutil

import pymupdf
import pytest

from arancel_mx.parsers.pdf_ocr import extract_pdf_pages_with_ocr


pytestmark = pytest.mark.skipif(
    shutil.which("tesseract") is None,
    reason="real OCR integration requires the dedicated Tesseract CI job",
)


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


def test_real_tesseract_reads_fraction_from_rasterized_official_decree(tmp_path):
    fixture = (
        Path(__file__).parents[1]
        / "fixtures"
        / "pdf"
        / "decrees"
        / "LIGIE_2022_tarifa16_13oct26.pdf"
    )
    scanned_path = tmp_path / "official-page-as-image.pdf"

    with pymupdf.open(fixture) as source:
        source_page = source[1]
        pixmap = source_page.get_pixmap(
            matrix=pymupdf.Matrix(300 / 72, 300 / 72),
            alpha=False,
        )
        scanned = pymupdf.open()
        page = scanned.new_page(
            width=source_page.rect.width,
            height=source_page.rect.height,
        )
        page.insert_image(page.rect, pixmap=pixmap)
        scanned.save(scanned_path)
        scanned.close()

    with pymupdf.open(scanned_path) as scanned:
        assert scanned[0].get_text("text").strip() == ""

    pages = extract_pdf_pages_with_ocr(
        scanned_path,
        language="spa+eng",
        dpi=300,
        min_native_chars=40,
        max_pages=1,
    )
    recognized_digits = "".join(
        character
        for character in str(pages[0]["text"])
        if character.isdigit()
    )

    assert pages[0]["method"] == "ocr"
    assert "98030001" in recognized_digits
