from __future__ import annotations

from pathlib import Path

import pymupdf

from arancel_mx.parsers.legal_tariff_operations import extract_tariff_operations

FIXTURE = Path(__file__).parents[1] / "fixtures" / "pdf" / "decrees" / "LIGIE_2022_tarifa16_13oct26.pdf"


def test_tarifa16_fixture_extracts_only_explicit_baseline_changes() -> None:
    result = extract_tariff_operations(
        FIXTURE,
        instrument_id="tarifa16",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16_13oct26.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to="2031-10-14",
        article="Artículo Único",
        scope="general",
        baseline={"98030001": {"igi": "10", "ige": "Ex."}},
    )

    assert result.source_sha256
    assert len(result.source_sha256) == 64
    assert len(result.operations) == 1
    operation = result.operations[0]
    assert operation.code == "98030001"
    assert operation.kind == "UPDATE_IGI"
    assert operation.before == "10"
    assert operation.after == "Ex."
    assert operation.sha256 == result.source_sha256
    assert operation.page > 0
    assert operation.evidence.startswith("9803.00.01")


def test_unknown_fraction_is_blocked_instead_of_inventing_a_baseline() -> None:
    result = extract_tariff_operations(
        FIXTURE,
        instrument_id="tarifa16",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16_13oct26.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to="2031-10-14",
        article="Artículo Único",
        scope="general",
        baseline={},
    )

    assert result.operations == ()
    assert any(item.code == "98030001" for item in result.blocked)
    assert all(item.reason == "missing independently verified baseline" for item in result.blocked)


def test_no_change_does_not_emit_an_operation() -> None:
    result = extract_tariff_operations(
        FIXTURE,
        instrument_id="tarifa16",
        note_id=5800977,
        source_url="https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16_13oct26.pdf",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to="2031-10-14",
        article="Artículo Único",
        scope="general",
        baseline={"98030001": {"igi": "Ex.", "ige": "Ex."}},
    )

    assert result.operations == ()


def test_untrusted_https_host_is_not_accepted_as_legal_evidence() -> None:
    import pytest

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

    assert result.operations == ()
    assert len(result.blocked) == 1
    assert result.blocked[0].reason == "no tariff rows parsed from official PDF"
