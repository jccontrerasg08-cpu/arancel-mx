from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from scripts import build_basket_exemptions as basket

ROOT = Path(__file__).resolve().parents[1]
_LIST = "CÓDIGO\n0201.10.01\nCanales.\nKg\nEx.\nEx.\n0402.21.01\nLeche.\nKg\nEx.\nEx.\nACOTACIÓN\n0407.29.01\nHuevo.\nKg\nEx.\nEx.\nÚnicamente de gallina."
_UNTIL_TEXT = "\n".join(["x"] * 233 + ['"Primero. ... y estará vigente hasta el 31 de diciembre de 2027.'])


def _notes() -> dict[str, dict[str, str]]:
    return {
        "1": {"text": _LIST, "publication_date": "2023-01-06", "text_sha256": "a" * 64, "url": "https://dof.gob.mx/x"},
        "2": {"text": "CÓDIGO\n0201.10.01\nCanales.\nKg\nEx.\nEx.", "publication_date": "2024-12-31",
              "text_sha256": "b" * 64},
        basket.UNTIL["note"]: {"text": _UNTIL_TEXT, "publication_date": "2026-12-28", "text_sha256": "c" * 64},
    }


@pytest.fixture(autouse=True)
def _articles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(basket, "BASKET", (
        {"note": "1", "article": "Primero", "lines": (1, 18), "start": "2023-01-07", "state": "vigente",
         "layer": "canasta", "basis": ""},
        {"note": "2", "article": "quita", "lines": (1, 6), "start": "2025-01-01", "state": "quita",
         "removes_from": "canasta", "basis": ""},
    ))


def test_exempt_fraction_carries_note_line_term_and_fingerprint() -> None:
    result = basket.build(_notes(), date(2026, 12, 26))
    milk = result["byFraction"]["04022101"]
    assert milk["status"] == "vigente" and (milk["igi"], milk["ige"]) == ("Ex.", "Ex.")
    assert (milk["note"], milk["line"], milk["textSha256"]) == ("1", 7, "a" * 64)
    assert result["until"]["date"] == "2027-12-31" and result["until"]["line"] == "234"
    assert result["byFraction"]["04072901"]["qualifier"] == "Únicamente de gallina."


def test_after_the_term_ends_every_exemption_is_expired() -> None:
    result = basket.build(_notes(), date(2028, 1, 1))
    assert {item["status"] for item in result["byFraction"].values()} == {"vencida"}


def test_fraction_without_exemption_or_removed_from_the_list_is_absent() -> None:
    by_fraction = basket.build(_notes(), date(2026, 12, 26))["byFraction"]
    assert "02011001" not in by_fraction  # removed from the list on 2025-01-01
    assert "01012101" not in by_fraction  # never listed
    assert "02011001" in basket.build(_notes(), date(2024, 6, 1))["byFraction"]  # still listed before the removal


def test_a_changed_term_line_stops_the_build() -> None:
    notes = _notes()
    notes[basket.UNTIL["note"]]["text"] = _UNTIL_TEXT.replace("2027", "2028")
    with pytest.raises(ValueError, match="end of the term"):
        basket.build(notes, date(2026, 12, 26))


def test_published_layer_is_uncertified_and_never_touches_the_general_rate() -> None:
    data = json.loads((ROOT / "frontend/src/basket-exemptions.json").read_text(encoding="utf-8"))
    assert data["certified"] is False and data["until"]["note"] == "5809121"
    assert data["byFraction"]
    for code, item in data["byFraction"].items():
        assert len(code) == 8 and code.isdigit()
        assert item["status"] in {"vigente", "por confirmar", "vencida"}
        assert item["url"].startswith("https://dof.gob.mx/nota_detalle.php?codigo=")
        assert len(item["textSha256"]) == 64


def test_a_published_change_that_starts_later_carries_its_date(monkeypatch: pytest.MonkeyPatch) -> None:
    notes = _notes()
    notes["3"] = {"text": "CÓDIGO\n1109.00.01\nGluten.\nKg\nEx.\nEx.", "publication_date": "2026-12-28", "text_sha256": "d" * 64}
    notes["4"] = {"text": "CÓDIGO\n0402.21.01\nLeche.\nKg\nEx.\nEx.", "publication_date": "2026-12-28", "text_sha256": "e" * 64}
    monkeypatch.setattr(basket, "BASKET", basket.BASKET + (
        {"note": "3", "article": "adiciona", "lines": (1, 6), "start": "2027-01-01", "state": "vigente",
         "layer": "canasta", "basis": ""},
        {"note": "4", "article": "quita", "lines": (1, 6), "start": "2027-01-01", "state": "quita",
         "removes_from": "canasta", "basis": ""},
    ))
    before = basket.build(notes, date(2026, 12, 31))["byFraction"]
    assert before["11090001"]["from"] == "2027-01-01"
    assert before["04022101"]["removedFrom"] == "2027-01-01"
    after = basket.build(notes, date(2027, 1, 1))["byFraction"]
    assert "04022101" not in after and "from" not in after["11090001"]
