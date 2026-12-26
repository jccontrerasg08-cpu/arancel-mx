from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("decree_tariff_comparison", ROOT / "scripts" / "decree_tariff_comparison.py")
assert _spec and _spec.loader
cmp = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = cmp
_spec.loader.exec_module(cmp)

TABLE = """Primero. Se modifican los aranceles:
CÓDIGO
DESCRIPCIÓN
UNIDAD
2803.00.02
Negro de humo de hornos.
Kg
25
Ex.
7304.11.04
Tubos laminados en frío, sin recubrimiento u otros trabajos de superficie,
Kg
35
Ex.
incluidos los tubos laminados en frío barnizados o laqueados.
0302.89.02
Totoabas de manejo intensivo
Kg
15
Ex
.....................
TRANSITORIO
Único. Entra en vigor al día siguiente."""

CANASTA = """CÓDIGO
DESCRIPCIÓN
UNIDAD
CUOTA
ACOTACIÓN
IMP
EXP
04.07
Huevos de ave con cáscara.
0407.29.01
De gallina.
Kg
Ex.
Ex.
Únicamente de gallina.
0201.10.01
En canales o medias canales.
Kg
Ex.
Ex."""


def test_rows_read_rates_and_flag_what_needs_a_person() -> None:
    rows = cmp.read_rows(TABLE, 1, len(TABLE.split("\n")))
    assert [(r.code, r.igi, r.ige, r.problem) for r in rows] == [
        ("28030002", "25", "Ex.", ""),
        ("73041104", "35", "Ex.", ""),  # the description wraps after the rates
        ("03028902", "15", "Ex", "tasa no simple (por ejemplo «Ex» sin punto o arancel mixto)"),
    ]
    assert rows[0].line == 5


def test_text_after_the_rates_is_an_acotacion_when_the_table_has_that_column() -> None:
    rows = cmp.read_rows(CANASTA, 1, len(CANASTA.split("\n")))
    assert rows[0].problem == "acotación: «Únicamente de gallina.»"
    assert (rows[1].code, rows[1].igi, rows[1].ige, rows[1].problem) == ("02011001", "Ex.", "Ex.", "")


def test_rates_compare_without_the_percent_sign_only() -> None:
    assert cmp._same("35%", "35") and cmp._same("Ex.", "Ex.")
    assert not cmp._same("Ex", "Ex.") and not cmp._same("35", "25")


def test_canasta_is_a_separate_layer_and_removals_only_drop_earlier_additions(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    rows = "CÓDIGO\n0201.10.01\nCanales.\nKg\nEx.\nEx.\n0402.21.01\nLeche.\nKg\nEx.\nEx."
    removal = "CÓDIGO\n0201.10.01\nCanales.\nKg\nEx.\nEx."
    tarifa = "CÓDIGO\n0201.10.01\nCanales.\nKg\n25\nEx."
    notes = {n: {"text": t, "publication_date": "2025-01-01", "text_sha256": "0" * 64}
             for n, t in (("1", rows), ("2", removal), ("3", rows), ("4", tarifa))}
    monkeypatch.setattr(cmp, "ARTICLES", (
        {"note": "1", "article": "a", "lines": (1, 11), "start": "2023-01-07", "state": "vigente", "layer": "canasta",
         "basis": ""},
        {"note": "2", "article": "b", "lines": (1, 6), "start": "2024-01-01", "state": "quita",
         "removes_from": "canasta", "basis": ""},
        {"note": "4", "article": "d", "lines": (1, 6), "start": "2026-01-01", "state": "vigente", "basis": ""},
    ))
    _, results = cmp.compare(notes, {"02011001": ("25", "Ex."), "04022101": ("10", "Ex.")}, cmp.date(2026, 12, 26))
    by_code = {e["code"]: k for k, v in results.items() for e in v if k.startswith("canasta")}
    assert by_code == {"04022101": "canasta: exención vigente que la tasa general no refleja"}  # 0201.10.01 was removed
    assert [e["code"] for e in results["coincide"]] == ["02011001"]  # the general rate is compared on its own
