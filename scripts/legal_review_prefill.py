"""Pre-fill the phase 02 human checklist by comparing three independent readings of each decree row.

1. What the local extractor reads from the PDF text (``rows_with_pages``).
2. A second reading transcribed from page images, not from the extractor's text
   (``docs/research/legal-review-second-reading.json``).
3. The IGI and IGE published in the first dataset release after the decree.

A row where all three agree is marked "corroborada"; any disagreement is "discrepa" and a code missing from the
release is "dudosa". The output narrows what the designated reviewer has to look at first. It never certifies a row
and never replaces the reviewer's signature: phase 02 requires an independent human annotation.

    python -m scripts.legal_review_prefill --out docs/research/legal-review-prefill.md
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable

from scripts.decree_snapshot_check import FIXTURES, read, verdict
from scripts.legal_review_checklist import DECREES, ROOT, STATUS, related, rows_with_pages

from arancel_mx import Dataset

SECOND_READING = ROOT / "docs/research/legal-review-second-reading.json"
FIELDS = ("code", "description", "unit", "igi", "ige")


def literal(value: object) -> str:
    """Compare the two readings of the document literally, ignoring only spacing and the dots inside a code."""
    return " ".join(str(value or "").split())


@dataclass(frozen=True)
class Verdict:
    status: str
    reasons: tuple[str, ...]


def compare_row(page: int, extracted: object, transcribed: dict | None, release_cell: object) -> Verdict:
    reasons: list[str] = []
    if transcribed is None:
        return Verdict("discrepa", ("la segunda lectura no tiene esta fila",))
    if transcribed["code"].replace(".", "") != extracted.code:
        reasons.append(f"fracción: extractor {extracted.code}, segunda lectura {transcribed['code']}")
    if transcribed["page"] != page:
        reasons.append(f"página: extractor {page}, segunda lectura {transcribed['page']}")
    for field in FIELDS[1:]:
        if literal(getattr(extracted, field)) != literal(transcribed[field]):
            reasons.append(f"{field}: extractor «{literal(getattr(extracted, field))}», segunda lectura «{literal(transcribed[field])}»")
    if reasons:
        return Verdict("discrepa", tuple(reasons))
    published = verdict(extracted.igi, extracted.ige, release_cell)
    if published == "no existe":
        return Verdict("dudosa", ("la fracción no existe en la primera release posterior",))
    if published == "difiere":
        return Verdict("discrepa", (f"release posterior publica IGI {release_cell.igi} / IGE {release_cell.ige}",))
    return Verdict("corroborada", ())


def cell(value: object) -> str:
    return str(value if value not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def render(open_release: Callable[[str], object] = Dataset.version, second_reading: Path = SECOND_READING) -> str:
    reading = json.loads(second_reading.read_text(encoding="utf-8"))
    totals = {"corroborada": 0, "discrepa": 0, "dudosa": 0}
    body: list[str] = []
    for name, (published, _before, after) in FIXTURES.items():
        decree = reading["decrees"][name]
        extracted = rows_with_pages(DECREES / name)
        release = open_release(after)
        body += [
            "",
            f"## {name}",
            "",
            f"- Publicación en el DOF: {published} · release posterior comparada: `{after}`",
            f"- Filas: extractor {len(extracted)}, segunda lectura {len(decree['rows'])}"
            + ("" if len(extracted) == len(decree["rows"]) else " — **no coinciden: falta o sobra alguna fila**"),
            f"- Transitorio (pág. {decree['transitory']['page']}, segunda lectura): «{decree['transitory']['text']}»",
        ]
        if decree["other_changes"]:
            body.append(f"- Otros cambios del decreto que no son filas de la tabla: {decree['other_changes']}")
        body += [
            "",
            "| # | Estado | Cita de la segunda lectura (pág.: fracción · descripción · unidad · IGI · IGE) | Motivo | Correcto (persona) |",
            "|---|---|---|---|---|",
        ]
        rows = list(decree["rows"]) + [None] * max(0, len(extracted) - len(decree["rows"]))
        for number, ((page, row), transcribed) in enumerate(zip(extracted, rows), 1):
            result = compare_row(page, row, transcribed, read(release.lookup, row.code))
            totals[result.status] += 1
            quote = (
                f"pág. {transcribed['page']}: {transcribed['code']} · {cell(transcribed['description'])} · {transcribed['unit']} · {transcribed['igi']} · {transcribed['ige']}"
                if transcribed
                else "—"
            )
            body.append(f"| {number} | {result.status} | {quote} | {cell('; '.join(result.reasons))} | ☐ |")
    pending = totals["discrepa"] + totals["dudosa"]
    head = [
        "# Lista de la fase 02 prellenada con tres lecturas",
        "",
        "Generada con `python -m scripts.legal_review_prefill`. Compara, fila por fila, tres lecturas independientes de cada decreto:",
        "",
        "1. el **extractor** local, que lee el texto del PDF;",
        "2. una **segunda lectura** transcrita de la imagen de cada página, sin usar el texto del extractor ([método y datos](legal-review-second-reading.json));",
        "3. el IGI y el IGE de la **primera release publicada después** del decreto.",
        "",
        f"**Resultado:** {totals['corroborada']} filas corroboradas, {totals['discrepa']} discrepan y {totals['dudosa']} dudosas. "
        f"Quedan {pending} filas para revisión fila por fila.",
        "",
        "## Qué cubre esto y qué no",
        "",
        "- «Corroborada» significa que tres lecturas hechas por métodos distintos coinciden. Reduce lo que la persona revisa primero; **no certifica** la fila.",
        "- La segunda lectura la hizo un modelo de lenguaje a partir de imágenes. Un modelo de lenguaje no es autoridad jurídica en este proyecto, y la fase 02 exige una anotación humana independiente y firmada. Esta lista no la sustituye.",
        "- La release posterior no es independiente del todo: el pipeline pudo haberse alimentado del mismo DOF. Corrobora el valor, no la lectura.",
        "- Las tres lecturas no prueban que el decreto no tenga más tablas o anexos, ni interpretan transitorios, vigencias o notas. Eso sigue siendo de la persona.",
        "- Nada aquí cambia datos, flujos ni compuertas: `publishable` y `release_gate_passed` siguen en `false`.",
        "",
        "**Revisor:** ____________________  **Fecha:** __________",
    ]
    body += related(("Lista en blanco de la fase 02", "legal-review-checklist.md"), ("Decretos de prueba frente a las releases", "decree-snapshot-check.md"), STATUS)
    return "\n".join(head + body) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "docs/research/legal-review-prefill.md")
    args = parser.parse_args()
    args.out.write_text(render(), encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
