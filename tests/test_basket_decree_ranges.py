from __future__ import annotations

from scripts.basket_decree_ranges import propose

_TEXT = "\n".join([
    "DECRETO por el que se modifica el diverso de la canasta básica",
    "Artículo Primero. Se adicionan y eliminan del listado del artículo Primero, conforme a lo siguiente:",
    "I. Se adicionan las siguientes fracciones arancelarias:",
    "CÓDIGO", "DESCRIPCIÓN", "1109.00.01", "Gluten de trigo.", "Kg", "Ex.", "Ex.",
    "II. Se eliminan las siguientes fracciones arancelarias:",
    "CÓDIGO", "DESCRIPCIÓN", "0207.11.01", "Sin trocear.", "Kg", "Ex.", "Ex.",
    "1101.00.01", "Harina de trigo.", "Kg", "Ex.", "Ex.",
    "Artículo Segundo. Se reforma el transitorio Primero para quedar como sigue:",
    '"Primero. ... y estará vigente hasta el 31 de diciembre de 2027."',
    "TRANSITORIOS",
    "Primero. El presente decreto entra en vigor el día de su publicación, salvo el artículo Primero.",
])


def test_each_numbered_part_gets_its_lines_action_and_fractions() -> None:
    parts = propose(_TEXT)["parts"]
    assert [(p["lines"], p["action"], p["codes"]) for p in parts] == [
        ((3, 10), "adiciona", ["11090001"]),
        ((11, 23), "quita", ["02071101", "11010001"]),
    ]
    assert all(p["article"].startswith("Artículo Primero") for p in parts)


def test_lines_with_a_term_or_entry_into_force_are_listed_for_the_person() -> None:
    assert [t["line"] for t in propose(_TEXT)["terms"]] == [25, 27]


def test_a_part_without_a_table_is_not_proposed() -> None:
    assert propose("Artículo Único. Se adicionan las fracciones que señala el anexo.\nTRANSITORIO\nÚnico.")["parts"] == []
