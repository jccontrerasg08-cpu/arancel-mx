from pathlib import Path

import pytest

from arancel_mx.parsers import pdf_ocr


class FakePage:
    def __init__(self, native: str, ocr: str = "texto reconocido") -> None:
        self.native = native
        self.ocr = ocr
        self.ocr_calls: list[dict[str, object]] = []

    def get_text(self, kind: str, *, textpage=None) -> str:
        if textpage is None:
            return self.native
        return self.ocr

    def get_textpage_ocr(self, **kwargs):
        self.ocr_calls.append(kwargs)
        return object()


class FakeDocument:
    def __init__(self, pages: list[FakePage]) -> None:
        self.pages = pages
        self.page_count = len(pages)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __iter__(self):
        return iter(self.pages)


def test_native_text_is_preferred_and_ocr_only_runs_for_sparse_pages(monkeypatch):
    native = FakePage("Texto nativo suficiente para superar el umbral de extracción.")
    scanned = FakePage("")
    monkeypatch.setattr(
        pdf_ocr.pymupdf, "open", lambda _path: FakeDocument([native, scanned])
    )

    pages = pdf_ocr.extract_pdf_pages_with_ocr(Path("fixture.pdf"))

    assert [page["method"] for page in pages] == ["native", "ocr"]
    assert pages[0]["text"].startswith("Texto nativo")
    assert pages[1]["text"] == "texto reconocido"
    assert native.ocr_calls == []
    assert scanned.ocr_calls == [
        {"language": "spa+eng", "dpi": 200, "full": True}
    ]


def test_ocr_receives_explicit_tessdata_directory(monkeypatch, tmp_path):
    page = FakePage("")
    monkeypatch.setattr(
        pdf_ocr.pymupdf, "open", lambda _path: FakeDocument([page])
    )

    pdf_ocr.extract_pdf_pages_with_ocr(Path("fixture.pdf"), tessdata=tmp_path)

    assert page.ocr_calls[0]["tessdata"] == str(tmp_path)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"language": "spa; rm -rf /"},
        {"dpi": 40},
        {"dpi": 401},
        {"min_native_chars": -1},
        {"min_native_chars": 0},
        {"max_pages": 0},
        {"max_pages": 501},
    ],
)
def test_invalid_ocr_configuration_is_rejected(kwargs):
    with pytest.raises(ValueError):
        pdf_ocr.extract_pdf_pages_with_ocr(Path("unused.pdf"), **kwargs)


def test_page_limit_fails_closed(monkeypatch):
    monkeypatch.setattr(
        pdf_ocr.pymupdf, "open", lambda _path: FakeDocument([FakePage("")] * 2)
    )

    with pytest.raises(ValueError, match="limit is"):
        pdf_ocr.extract_pdf_pages_with_ocr(Path("fixture.pdf"), max_pages=1)


def test_ocr_errors_are_page_specific(monkeypatch):
    page = FakePage("")
    def fail_ocr(**_kwargs):
        raise RuntimeError("Tesseract language data missing")
    page.get_textpage_ocr = fail_ocr
    monkeypatch.setattr(
        pdf_ocr.pymupdf, "open", lambda _path: FakeDocument([page])
    )

    with pytest.raises(RuntimeError, match="page 1"):
        pdf_ocr.extract_pdf_pages_with_ocr(Path("fixture.pdf"))
