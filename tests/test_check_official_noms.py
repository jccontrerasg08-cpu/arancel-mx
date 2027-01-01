from scripts.check_official_noms import compare, row_nom_text

NOM_COLUMN = """Fracción
arancelaria
/NICO
Descripción
NOM / Acotación
0402.10.01
Leche en polvo o en pastillas.
NOM-222-SCFI/SAGARPA-
2018
Únicamente: Leche en polvo.
00
Leche en polvo o en pastillas.
9503.00.02
Con ruedas, excepto lo comprendido en la
fracción arancelaria 9503.00.01.
NOM-133/1-SCFI-1999
Únicamente: Andaderas.
0402.21.01
Leche entera.
NOM-051-SCFI/SSA1-2010
"""
HEADING = """X.
Capítulo 9 (Etiquetado) de la Norma Oficial Mexicana NOM-142-SSA1/SCFI-
2014, Bebidas alcohólicas:
Fracción
arancelaria/
NICO
Descripción
Acotación
2203.00.01
Cerveza de malta.
"""
NEXT_PAGE = """Fracción
arancelaria/
NICO
Descripción
Acotación
2204.10.02
Vino espumoso.
"""


def row(code: str, nom: str, page: int) -> dict[str, object]:
    return {"fraction8": code, "nom": nom, "annex_page": page}


def test_a_nom_in_its_own_row_matches_even_when_it_wraps() -> None:
    pages = [NOM_COLUMN]
    assert compare([row("04021001", "NOM-222-SCFI/SAGARPA-2018", 1)], pages) == []
    # A fraction quoted inside a description does not end the row.
    assert compare([row("95030002", "NOM-133/1-SCFI-1999", 1)], pages) == []


def test_a_nom_from_another_row_does_not_match() -> None:
    problems = compare([row("04021001", "NOM-051-SCFI/SSA1-2010", 1)], [NOM_COLUMN])
    assert problems == ["0402.10.01: NOM-051-SCFI/SSA1-2010 no aparece en su fila ni en su encabezado (página 1)"]


def test_a_table_without_a_nom_column_takes_the_heading_even_pages_above() -> None:
    pages = [HEADING, NEXT_PAGE]
    assert compare([row("22030001", "NOM-142-SSA1/SCFI-2014", 1)], pages) == []
    assert compare([row("22041002", "NOM-142-SSA1/SCFI-2014", 2)], pages) == []
    assert compare([row("22041002", "NOM-050-SCFI-2004", 2)], pages) != []


def test_a_wrong_page_or_a_missing_fraction_fails() -> None:
    assert compare([row("22030001", "NOM-142-SSA1/SCFI-2014", 2)], [HEADING, NEXT_PAGE]) == [
        "2203.00.01: no está en la página 2 del anexo"
    ]
    assert row_nom_text([NOM_COLUMN], 3, "0402.10.01") is None
