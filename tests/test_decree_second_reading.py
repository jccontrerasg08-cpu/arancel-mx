import json
from pathlib import Path

import pytest

from scripts.decree_second_reading import fill

DECREES = Path(__file__).resolve().parents[1] / "docs/research/decrees"
DRAFT = DECREES / "2026-11-24-nota-5804791-5d9cec4b.md"
READING = json.loads(DRAFT.with_suffix(".second-reading.json").read_text(encoding="utf-8"))

PENDING = """# Revisión: Acuerdo

- Transitorio: «ÚNICO.- Entra en vigor el día siguiente.»

| # | Fracción | NICO | Operación | Descripción del acuerdo | Descripción en la release | Comparación | Segunda lectura (IA) | Correcto (persona) |
|---|---|---|---|---|---|---|---|---|
| 1 | `3917.40.01` | `01` | alta | De polipropileno (P.P.). | De polipropileno (P.P.). | coincide | pendiente | ☐ |
| 2 | `3917.40.01` | `00` | supresión | SUPRIMIDO | no existe | ya no está | pendiente | ☐ |

## Segunda lectura (IA)

Pendiente.

## Firma

**Revisor:** ____________________  **Fecha:** __________
"""


def reading(**changes) -> dict:
    base = {
        "draft": "x.md", "source_sha256": "a" * 64, "read_on": "2026-12-25", "method": "imágenes",
        "transitory": "ÚNICO.- Entra en vigor el día siguiente.",
        "stated_counts": {"created": 1, "suppressed": 1, "quote": "crear 1 NICO, y suprimir 1 NICO"},
        "rows": [
            {"fraction": "3917.40.01", "nico": "01", "operation": "alta", "text": "De polipropileno (P.P.)."},
            {"fraction": "3917.40.01", "nico": "00", "operation": "supresión", "text": "SUPRIMIDO"},
        ],
    }
    return {**base, **changes}


def test_committed_draft_has_all_15_operations_corroborated_and_leaves_the_signature_to_the_person() -> None:
    text = DRAFT.read_text(encoding="utf-8")
    assert text.count("| corroborada: «") == 15
    assert "pendiente | ☐ |" not in text and text.count("| ☐ |") == 15
    assert "Resultado: 15 corroboradas, 0 discrepan y 0 dudosas." in text
    assert "«para crear 11 NICO, y suprimir 4 NICO»; el borrador tiene 11 altas y 4 supresiones." in text
    assert "**Revisor:** ____________________  **Fecha:** __________" in text
    assert "no certifica nada" in text and READING["source_sha256"] in text


def test_matching_reading_corroborates_each_row_with_its_quote() -> None:
    text, counts = fill(PENDING, reading())
    assert counts == {"corroborada": 2, "discrepa": 0, "dudosa": 0}
    assert "| corroborada: «De polipropileno (P.P.).» | ☐ |" in text
    assert "Sin discrepancias fuera de la tabla" in text


def test_a_different_text_discrepa_and_quotes_the_document() -> None:
    rows = [{**reading()["rows"][0], "text": "De polipropileno (PP)."}, reading()["rows"][1]]
    text, counts = fill(PENDING, reading(rows=rows))
    assert counts["discrepa"] == 1
    assert "| discrepa: el documento dice text «De polipropileno (PP).» | ☐ |" in text


def test_unread_or_uncertain_rows_are_dudosa() -> None:
    _, counts = fill(PENDING, reading(rows=[{**reading()["rows"][0], "uncertain": True}]))
    assert counts == {"corroborada": 0, "discrepa": 0, "dudosa": 2}


def test_missing_operations_wrong_counts_and_other_transitory_are_listed() -> None:
    rows = [*reading()["rows"], {"fraction": "9503.00.05", "nico": "99", "operation": "alta", "text": "Los demás."}]
    stated = {"created": 2, "suppressed": 1, "quote": "crear 2 NICO, y suprimir 1 NICO"}
    text, _ = fill(PENDING, reading(rows=rows, stated_counts=stated, transitory="ÚNICO.- Entra en vigor a los 30 días."))
    assert "- En el documento pero no en el borrador: `9503.00.05` NICO `99`." in text
    assert "el borrador tiene 1 altas y 1 supresiones." in text
    assert "- El transitorio leído dice «ÚNICO.- Entra en vigor a los 30 días.»." in text


def test_a_draft_already_read_is_not_read_again() -> None:
    text, _ = fill(PENDING, reading())
    with pytest.raises(ValueError):
        fill(text, reading())
