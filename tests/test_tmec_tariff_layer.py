import csv
import hashlib
from pathlib import Path

import pytest

from scripts import tmec_tariff_layer as layer
from scripts.review_signoff import blockers

TEXT = "\n".join(
    [
        "ARTÍCULO 1. Exenta salvo lo indicado.",
        "ARTÍCULO 4. Lista:",
        "Fracción",
        "Descripción",
        "Observaciones",
        "0105.11.03",
        "Recién nacidos.",
        "Únicamente cuando no necesiten alimento.",
        "0207.14.02",
        "Hígados.",
        "1701.99.99",
        "Los demás.",
        "ARTÍCULO 5. Lista:",
        "Fracción",
        "Descripción",
        "0811.10.01",
        "Fresas.",
        "1701.99.99",
        "Los demás.",
        "ARTÍCULO 6. Otro.",
        "TRANSITORIOS",
        "0808.10.01",
    ]
)


def test_entries_keep_line_description_and_observations_inside_articles_4_and_5_only():
    entries = layer.list_entries(TEXT)
    assert set(entries) == {"0105.11.03", "0207.14.02", "1701.99.99", "0811.10.01"}
    assert entries["0105.11.03"][4] == layer.Entry(6, "Recién nacidos.", ["Únicamente cuando no necesiten alimento."])
    assert sorted(entries["1701.99.99"]) == [4, 5]


@pytest.mark.parametrize(
    ("fraction", "articles", "doubtful"),
    [
        ("0808.10.01", "1", False),  # listed only after TRANSITORIOS: not an exception
        ("0207.14.02", "4", False),
        ("1701.99.99", "4 y 5", False),
        ("0811.10.01", "5", True),  # art. 5 alone does not say what applies to a Canadian good
        ("0105.11.03", "4", True),  # observation narrows the exception
    ],
)
def test_classify(fraction, articles, doubtful):
    row = layer.classify(fraction, layer.list_entries(TEXT))
    assert row["articulos"] == articles
    assert row["estado"].startswith("dudosa") is doubtful
    assert (row["tasa_tmec"] == "Ex. (art. 1)") is (articles == "1")


def test_report_counts_and_gate_blocks_only_doubtful_rows():
    rows, markdown = layer.build(TEXT, ["0105.11.03", "0207.14.02", "0808.10.01", "0811.10.01", "1701.99.99"], "abc")
    assert [r["articulos"] for r in rows] == ["4", "4", "1", "5", "4 y 5"]
    assert "| **Total** | **5** |" in markdown and "**Dudosas:** 2." in markdown
    assert "no existen en la release:** 0." in markdown
    problems = blockers(markdown)
    assert [p.split(":")[0] for p in problems] == ["fila 0105.11.03", "fila 0811.10.01"]


def test_missing_fractions_are_reported():
    _, markdown = layer.build(TEXT, ["0207.14.02"], "abc")
    assert "no existen en la release:** 3 (0105.11.03, 0811.10.01, 1701.99.99)." in markdown


def test_capture_must_match_the_cited_hash():
    with pytest.raises(ValueError, match="hashes to"):
        layer.checked_text({"text": "x", "text_sha256": hashlib.sha256(b"x").hexdigest()})


def test_committed_layer_covers_the_whole_release_and_matches_its_report():
    folder = Path(__file__).resolve().parents[1] / "docs/research/treaty-preferences"
    rows = list(csv.DictReader((folder / "tmec-tarifa.csv").open(encoding="utf-8")))
    markdown = (folder / "tmec-tarifa.md").read_text(encoding="utf-8")
    assert len(rows) == len({r["fraccion"] for r in rows}) == 8183
    assert sum(r["articulos"] != "1" for r in rows) == 124
    assert sum("4" in r["articulos"] for r in rows) == 90 and sum("5" in r["articulos"] for r in rows) == 49
    assert "no existen en la release:** 0." in markdown
    # Read from the tables, 1901.90.04's description is whole: no observation, so it is not doubtful.
    assert next(r for r in rows if r["fraccion"] == "1901.90.04")["estado"] == "limpia"
    doubtful = [r["fraccion"] for r in rows if r["estado"].startswith("dudosa")]
    notes = layer.person_notes(markdown)
    without_notes = markdown
    for fraction, note in notes.items():
        without_notes = without_notes.replace(f" {note} |", "  |")
    # Without the person's notes the gate blocks exactly the doubtful rows; with them, only rows still unnoted.
    assert [p.split(":")[0] for p in blockers(without_notes)] == [f"fila {f}" for f in doubtful]
    assert [p.split(":")[0] for p in blockers(markdown)] == [f"fila {f}" for f in doubtful if f not in notes]
    assert set(notes) <= set(doubtful)


def test_observation_table_quotes_the_text_and_reads_its_first_word_without_adding_a_gate_row():
    descriptions = {"0105.11.03": "Recién nacidos", "0207.14.02": "Hígados"}
    _, markdown = layer.build(TEXT, ["0105.11.03", "0207.14.02"], "abc", descriptions)
    assert "| 0105.11.03 | Recién nacidos | Recién nacidos. | 4 | «Únicamente cuando no necesiten alimento.» (8) | Solo lo que nombra" in markdown
    assert "| 0207.14.02 | Hígados |" not in markdown  # no text after its description
    assert [p.split(":")[0] for p in blockers(markdown)] == ["fila 0105.11.03"]


@pytest.mark.parametrize(
    ("text", "start"),
    [("Únicamente de gallo.", "Solo lo que"), ("Excepto sin trocear.", "Toda la fracción"), ("alimentos o postres.", "No parece"), ("Otro.", "Sin regla")],
)
def test_coverage_reading(text, start):
    assert layer.coverage(text, 4).startswith(start)


def test_rebuild_keeps_the_notes_a_person_wrote():
    _, first = layer.build(TEXT, ["0105.11.03", "0811.10.01"], "abc")
    noted = first.replace("| dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción |  |",
                          "| dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: revisado |")
    assert layer.person_notes(noted) == {"0811.10.01": "Juca: revisado"}
    _, rebuilt = layer.build(TEXT, ["0105.11.03", "0811.10.01"], "abc", notes=layer.person_notes(noted))
    assert rebuilt == noted
    assert [p.split(":")[0] for p in blockers(rebuilt)] == ["fila 0105.11.03"]


TABLES = [
    [["Fracción", "Descripción", "Observaciones"], ["0105.11.03", "Recién nacidos.", "Únicamente cuando no necesiten alimento."]],
    [["0207.14.02", "Hígados", ""], ["", "de ave.", ""], ["1701.99.99", "Los demás.", ""]],
    [["Fracción", "Descripción"], ["0811.10.01", "Fresas."], ["1701.99.99", "Los demás."]],
]


def test_table_entries_join_continued_rows_and_keep_text_lines():
    entries = layer.table_entries(TEXT, TABLES)
    assert entries["0207.14.02"][4] == layer.Entry(9, "Hígados de ave.", [])
    assert entries["0105.11.03"][4] == layer.Entry(6, "Recién nacidos.", ["Únicamente cuando no necesiten alimento."])
    assert sorted(entries["1701.99.99"]) == [4, 5] and entries["0811.10.01"][5].line == 16


@pytest.mark.parametrize(
    ("tables", "message"),
    [
        (TABLES[:2], "list tables"),
        ([TABLES[0], [["0808.10.01", "Manzanas.", ""]], TABLES[2]], "does not list there"),
        ([TABLES[0], TABLES[2]], "different fractions"),
        ([[["", "huérfana", ""]]] + TABLES, "no «Fracción» header"),
    ],
)
def test_table_entries_refuse_tables_that_disagree_with_the_text(tables, message):
    with pytest.raises(ValueError, match=message):
        layer.table_entries(TEXT, tables)
