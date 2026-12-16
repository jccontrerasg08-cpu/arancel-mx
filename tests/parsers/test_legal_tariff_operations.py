from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path

import pymupdf
import pytest

from arancel_mx.parsers.decrees import DecreeRow, parse_decree_rows
from arancel_mx.parsers import legal_tariff_operations as adapter
from arancel_mx.parsers.legal_tariff_operations import extract_tariff_operations

FIXTURE = Path(__file__).parents[1] / "fixtures" / "pdf" / "decrees" / "LIGIE_2022_tarifa16_13oct26.pdf"


def _extract(baseline):
    return extract_tariff_operations(
        FIXTURE,
        instrument_id="tarifa16",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16_13oct26.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to="2031-10-14",
        article="Artículo Único",
        scope="general",
        baseline=baseline,
    )


def test_tarifa16_fixture_extracts_only_explicit_baseline_changes() -> None:
    result = _extract({"98030001": {"igi": "10", "ige": "Ex."}})

    assert result.complete
    assert result.source_sha256 == "035f0b32311f44b0f64582750c146c20572e03a9498eca748509783e6468d7e7"
    assert len(result.operations) == 1
    assert result.review_operations == ()
    operation = result.operations[0]
    assert operation.code == "98030001"
    assert operation.kind == "UPDATE_IGI"
    assert operation.before == "10"
    assert operation.after == "Ex."
    assert operation.sha256 == result.source_sha256
    assert operation.page > 0
    assert operation.evidence.startswith("98030001")


def test_unknown_fraction_is_blocked_instead_of_inventing_a_baseline() -> None:
    result = _extract({})

    assert not result.complete
    assert result.operations == ()
    assert result.review_operations == ()
    assert any(item.code == "98030001" for item in result.blocked)
    assert all(item.reason == "missing independently verified baseline" for item in result.blocked)


def test_no_change_does_not_emit_an_operation() -> None:
    result = _extract({"98030001": {"igi": "Ex.", "ige": "Ex."}})

    assert result.complete
    assert result.operations == ()


@pytest.mark.parametrize("missing", ["igi", "ige"])
def test_missing_duty_in_both_inputs_blocks_the_instrument(monkeypatch, missing: str) -> None:
    row, = parse_decree_rows(FIXTURE)
    monkeypatch.setattr(adapter, "parse_decree_pages", lambda _, **kwargs: [replace(row, **{missing: None})])
    prior = {"igi": "10", "ige": "Ex."}
    del prior[missing]

    result = _extract({row.code: prior})

    assert not result.complete
    assert result.operations == ()
    assert [item.reason for item in result.blocked] == [f"incomplete {missing} before/after value"]
    assert [op.kind for op in result.review_operations] == (["UPDATE_IGI"] if missing == "ige" else [])


def test_missing_unit_blocks_a_possible_shifted_duty(monkeypatch) -> None:
    row, = parse_decree_rows(FIXTURE)
    monkeypatch.setattr(adapter, "parse_decree_pages", lambda _, **kwargs: [replace(row, unit=None, igi="Kg")])

    result = _extract({row.code: {"igi": "10", "ige": "Ex."}})

    assert not result.complete
    assert result.operations == ()
    assert result.review_operations == ()
    assert [item.reason for item in result.blocked] == ["missing unit in extracted tariff row"]


def test_untrusted_https_host_is_not_accepted_as_legal_evidence() -> None:
    with pytest.raises(ValueError, match="official"):
        extract_tariff_operations(
            FIXTURE,
            instrument_id="tarifa16",
            note_id=5800977,
            source_url="https://example.com/fake-decree.pdf",
            published_at="2026-10-13",
            effective_from="2026-10-14",
            effective_to="2031-10-14",
            article="Artículo Único",
            scope="general",
            baseline={"98030001": {"igi": "10", "ige": "Ex."}},
        )


def test_unrecognized_pdf_layout_is_blocked_not_reported_as_no_change(tmp_path: Path) -> None:
    path = tmp_path / "unknown-layout.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "Official decree with an unsupported layout")
        document.save(path)

    result = extract_tariff_operations(
        path,
        instrument_id="unknown-layout",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/example.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to=None,
        article="Artículo Único",
        scope="general",
        baseline={},
    )

    assert not result.complete
    assert result.operations == ()
    assert len(result.blocked) == 1
    assert result.blocked[0].reason == "no tariff rows parsed from official PDF"


def test_one_blocked_row_blocks_the_entire_instrument_batch(tmp_path, monkeypatch) -> None:
    path = tmp_path / "mixed-instrument.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "9803.00.01")
        document.save(path)

    monkeypatch.setattr(adapter, "parse_decree_pages", lambda _, **kwargs: [
        DecreeRow("98030001", "Valid fraction", "Kg", "15", "Ex."),
        DecreeRow("99000001", "Unmatched fraction", "Kg", "5", "Ex."),
    ])
    monkeypatch.setattr(adapter, "_page_for_code", lambda _path, _code: 1)

    result = extract_tariff_operations(
        path,
        instrument_id="mixed-instrument",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/mixed.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to=None,
        article="Artículo Único",
        scope="general",
        baseline={"98030001": {"igi": "10", "ige": "Ex."}},
    )

    assert not result.complete
    assert result.operations == ()
    assert len(result.review_operations) == 1
    assert result.review_operations[0].code == "98030001"
    assert [item.code for item in result.blocked] == ["99000001"]


@pytest.mark.parametrize("source_url", [
    "https://sidofqa.segob.gob.mx/dof/sidof/documentos/pdf/330185",
    "https://sidof.segob.gob.mx/notas/getNewsletter/13-10-2026/Matutina/330185",
])
def test_sidof_edition_extracts_only_reviewed_pages(tmp_path: Path, source_url: str) -> None:
    path = tmp_path / "edition.pdf"
    with pymupdf.open(FIXTURE) as note, pymupdf.open() as edition:
        edition.new_page()
        edition.insert_pdf(note)
        edition.insert_pdf(note)
        edition.save(path)

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    note = tmp_path / "note.html"
    note.write_text(
        '<a href="/notas/docFuente/5800977">Nota</a>'
        '<a href="/notas/getNewsletter/13-10-2026/Matutina/330185">Edición</a>',
        encoding="utf-8",
    )
    note_digest = hashlib.sha256(note.read_bytes()).hexdigest()
    kwargs = {
        "instrument_id": "tarifa16",
        "note_id": 5800977,
        "source_url": source_url,
        "published_at": "2026-10-13",
        "effective_from": "2026-10-14",
        "effective_to": "2031-10-14",
        "article": "Artículo Único",
        "scope": "general",
        "baseline": {"98030001": {"igi": "10", "ige": "Ex."}},
    }

    with pytest.raises(ValueError, match="explicit page range and SHA-256"):
        extract_tariff_operations(path, expected_source_sha256=digest, **kwargs)
    with pytest.raises(ValueError, match="captured note HTML"):
        extract_tariff_operations(path, edition_pages=(2, 3), expected_source_sha256=digest, **kwargs)
    kwargs.update(note_html_path=note, expected_note_sha256=note_digest)

    with pytest.raises(ValueError, match="SIDOF note identity"):
        extract_tariff_operations(
            path, edition_pages=(2, 3), expected_source_sha256=digest, **{**kwargs, "note_id": 5800976},
        )
    with pytest.raises(ValueError, match="differs from the requested PDF or publication date"):
        extract_tariff_operations(
            path, edition_pages=(2, 3), expected_source_sha256=digest, **{**kwargs, "published_at": "2026-10-12"},
        )
    with pytest.raises(ValueError, match="differs from the requested PDF or publication date"):
        extract_tariff_operations(
            path, edition_pages=(2, 3), expected_source_sha256=digest,
            **{**kwargs, "source_url": source_url.replace("330185", "330186")},
        )
    with pytest.raises(ValueError, match="note HTML does not match"):
        extract_tariff_operations(
            path, edition_pages=(2, 3), expected_source_sha256=digest, **{**kwargs, "expected_note_sha256": "0" * 64},
        )
    with pytest.raises(ValueError, match="expected source SHA-256"):
        extract_tariff_operations(path, edition_pages=(2, 3), expected_source_sha256="0" * 64, **kwargs)
    with pytest.raises(ValueError, match="outside the source document"):
        extract_tariff_operations(path, edition_pages=(2, 6), expected_source_sha256=digest, **kwargs)

    result = extract_tariff_operations(path, edition_pages=(2, 3), expected_source_sha256=digest, **kwargs)

    assert result.complete
    operation, = result.operations
    assert operation.page == 3
    assert operation.after == "Ex."
    assert operation.sha256 == result.source_sha256 == digest
    assert result.note_sha256 == note_digest
    assert note_digest in operation.evidence


def test_duty_values_outside_the_labeled_columns_block_the_instrument() -> None:
    path = FIXTURE.with_name("LIGIE_2022_tarifa13_10nov25.pdf")
    legacy_rows = parse_decree_rows(path)
    assert legacy_rows[0] == DecreeRow("17011205", "De remolacha.", "Kg", "156", "Ex.")
    baseline = {row.code: {"igi": "10", "ige": row.ige or "Ex."} for row in legacy_rows}

    result = extract_tariff_operations(
        path,
        instrument_id="tarifa13",
        note_id=5772497,
        source_url=f"https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/{path.name}",
        published_at="2025-11-10",
        effective_from="2025-11-11",
        effective_to=None,
        article="Artículo Único",
        scope="shadow test",
        baseline=baseline,
    )

    assert not result.complete
    assert result.operations == result.review_operations == ()
    block, = result.blocked
    assert block.reason == "ambiguous duty columns"
    assert block.evidence == "17011205: Missing unit or duty in complete tariff row"
