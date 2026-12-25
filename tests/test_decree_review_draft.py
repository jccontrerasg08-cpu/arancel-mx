import hashlib
from pathlib import Path

import pymupdf

from arancel_mx.parsers.decree_transitory import transitory_text
from scripts.decree_review_draft import cell, render_document, write_drafts
from scripts.legal_review_checklist import DECREES, rows_with_pages

FIXTURE = DECREES / "LIGIE_2022_tarifa16_13oct26.pdf"


def fixture_document() -> dict:
    """The monitor's evidence shape, built from a fixture decree instead of a live SIDOF note."""
    with pymupdf.open(FIXTURE) as pdf:
        text = " ".join(page.get_text() for page in pdf)
    rows = [
        {"code": row.code, "operation": "rate", "cells": [f"{row.code[:4]}.{row.code[4:6]}.{row.code[6:]}", row.description, row.unit, row.igi, row.ige]}
        for _page, row in rows_with_pages(FIXTURE)
    ]
    return {
        "note": 5770001,
        "published_at": "2026-10-13",
        "title": "DECRETO por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación y de Exportación.",
        "url": "https://sidof.segob.gob.mx/notas/docFuente/5770001",
        "sha256": hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
        "transitory": transitory_text(text),
        "rows": rows,
    }


class Record:
    igi_text, ige_text = "10", "Ex."


class Release:
    class info:  # noqa: N801 - mirrors Dataset.info
        dataset_version = "2026.10.12"

    def lookup(self, code: str) -> Record:
        if code != "98030001":
            raise KeyError(code)
        return Record()


def test_fixture_decree_becomes_a_review_draft_with_entry_into_force_and_signature() -> None:
    text = render_document(fixture_document(), "data-2026.10.12", Release().lookup)
    assert "2026-10-14, hasta 2031-10-14 (exclusivo)" in text
    assert "| 1 | `9803.00.01` |" in text and "| Ex. / Ex. | 10 / Ex. | difiere | pendiente | ☐ |" in text
    assert "## Segunda lectura (IA)" in text and "Sin API ni llaves." in text
    assert "Fusionar el PR de este borrador es la firma del revisor" in text
    assert "**Revisor:** ____________________" in text
    assert "no certifica nada" in text


def test_unknown_transitory_is_left_to_the_person() -> None:
    document = {**fixture_document(), "transitory": "Único. Entrará en vigor cuando lo determine la Secretaría."}
    assert "**No reconocida:**" in render_document(document, "data-x", Release().lookup)


def test_untrusted_dof_text_cannot_break_the_table_or_inject_html() -> None:
    assert cell("a | b <script>\n c") == "a \\| b &lt;script&gt; c"


def test_writes_one_draft_per_tariff_decree_and_never_overwrites_a_reviewed_one(tmp_path: Path) -> None:
    document = fixture_document()
    monitor = {"documents": {"5770001": document, "1": {**document, "note": 1, "rows": []}}}
    first = write_drafts(monitor, tmp_path, open_release=Release)
    assert [path.name for path in first] == [f"2026-10-13-nota-5770001-{document['sha256'][:8]}.md"]
    first[0].write_text("segunda lectura hecha", encoding="utf-8")
    assert write_drafts(monitor, tmp_path, open_release=Release) == []
    assert first[0].read_text(encoding="utf-8") == "segunda lectura hecha"
    changed = {"documents": {"5770001": {**document, "sha256": "f" * 64}}}
    assert [path.name for path in write_drafts(changed, tmp_path, open_release=Release)] == ["2026-10-13-nota-5770001-ffffffff.md"]
    assert write_drafts({}, tmp_path, open_release=Release) == []
