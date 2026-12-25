from datetime import date

import pymupdf
import pytest

from arancel_mx.parsers.decree_transitory import parse_entry_into_force, transitory_text

PUBLISHED = date(2026, 10, 13)
SIGNATURE = " Dado en la residencia del Poder Ejecutivo Federal."


@pytest.mark.parametrize(
    ("transitory", "start", "end"),
    [
        ("ÚNICO. El presente decreto entra en vigor al día siguiente de su publicación en el Diario Oficial de la Federación.", date(2026, 10, 14), None),
        ("Único. El presente Decreto entrará en vigor a los 180 días de su publicación en el Diario Oficial de la Federación.", date(2027, 4, 11), None),
        ("Único. El presente decreto entra en vigor el día de su publicación en el Diario Oficial de la Federación.", PUBLISHED, None),
        # SIDOF note 5804791 (NICO agreement, 2026-11-24) uses this wording.
        ("ÚNICO.- El presente Acuerdo entra en vigor el día siguiente al de su publicación en el Diario Oficial de la Federación.", date(2026, 10, 14), None),
        (
            "ÚNICO. El presente decreto entra en vigor al día siguiente de su publicación en el Diario Oficial de la Federación y tendrá una vigencia de cinco años contados a partir de su entrada en vigor.",
            date(2026, 10, 14),
            date(2031, 10, 14),
        ),
    ],
)
def test_known_formulas_give_exact_dates(transitory: str, start: date, end: date | None) -> None:
    result = parse_entry_into_force("DECRETO ... TRANSITORIO " + transitory + SIGNATURE, PUBLISHED)
    assert (result.effective_from, result.effective_to) == (start, end)
    assert result.text == transitory


@pytest.mark.parametrize(
    "transitory",
    [
        "Único. El presente decreto entrará en vigor cuando lo determine la Secretaría.",
        # "treinta" is outside the small list of number words: a person reads it rather than a guess.
        "Único. El presente Decreto entrará en vigor a los treinta días naturales siguientes a su publicación.",
        "Primero. Entra en vigor al día siguiente de su publicación. Segundo. Entra en vigor el día de su publicación.",
        # SIDOF note 5799697 (2026-09-28): one date for most of the agreement, another for two NOMs.
        "UNICO.- El presente Acuerdo entrará en vigor al día siguiente de su publicación en el Diario Oficial de la Federación, con excepción de lo relativo a las NOM-221-SCFI-2017 y NOM-221/2-SCFI-2018, cuya entrada en vigor será a los 30 días hábiles siguientes al de su publicación en el citado medio de difusión oficial.",
        "Único. Entra en vigor a los 10 días hábiles de su publicación.",
        "Único. Entra en vigor al día siguiente de su publicación y tendrá una vigencia de dos años contados a partir de su entrada en vigor, prorrogable por una vigencia de un años contados a partir de su entrada en vigor.",
    ],
)
def test_unknown_or_ambiguous_transitories_need_a_person(transitory: str) -> None:
    assert parse_entry_into_force("TRANSITORIO " + transitory + SIGNATURE, PUBLISHED) is None


def test_no_transitory_section_needs_a_person() -> None:
    assert transitory_text("DECRETO. Artículo Único. Se modifica la Tarifa.") is None
    assert parse_entry_into_force("DECRETO. Artículo Único. Se modifica la Tarifa.", PUBLISHED) is None


def test_the_last_heading_wins_over_a_mention_in_the_recitals() -> None:
    text = "Considerando que el régimen transitorio anterior ... TRANSITORIO Único. Entra en vigor al día siguiente de su publicación." + SIGNATURE
    assert parse_entry_into_force(text, PUBLISHED).effective_from == date(2026, 10, 14)


@pytest.mark.parametrize(
    ("name", "published", "start", "end"),
    [
        ("LIGIE_2022_ref01_21jul25.pdf", date(2025, 7, 21), date(2026, 1, 17), None),
        ("LIGIE_2022_tarifa13_10nov25.pdf", date(2025, 11, 10), date(2025, 11, 11), None),
        ("LIGIE_2022_tarifa16_13oct26.pdf", date(2026, 10, 13), date(2026, 10, 14), date(2031, 10, 14)),
    ],
)
def test_fixture_decrees(name: str, published: date, start: date, end: date | None) -> None:
    with pymupdf.open(f"tests/fixtures/pdf/decrees/{name}") as document:
        text = " ".join(page.get_text() for page in document)
    result = parse_entry_into_force(text, published)
    assert (result.effective_from, result.effective_to) == (start, end)
