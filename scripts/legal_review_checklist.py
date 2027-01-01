"""Write a human review checklist for the LIGIE decree fixtures.

For each PDF it lists what the local extractor reads (fraction, description, unit, IGI, IGE, page)
and, when a published dataset predates the decree, the rate before it. A designated reviewer marks
each row against the official document. The output is evidence for review, never a legal finding.

    python scripts/legal_review_checklist.py --out docs/research/legal-review-checklist.md
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import pymupdf

from arancel_mx import Dataset
from arancel_mx.parsers.decrees import parse_decree_pages

ROOT = Path(__file__).resolve().parents[1]
DECREES = ROOT / "tests/fixtures/pdf/decrees"
# Fixture -> (publication date in the DOF, last dataset release before it, or None when none exists).
FIXTURES = {
    "LIGIE_2022_ref01_21jul25.pdf": ("2025-07-21", None),
    "LIGIE_2022_tarifa13_10nov25.pdf": ("2025-11-10", None),
    "LIGIE_2022_tarifa16_13oct26.pdf": ("2026-10-13", "data-2026.10.12"),
}


STATUS = ("Estado de la automatización jurídica", "../roadmap/legal-automation-status.md")


def related(*links: tuple[str, str]) -> list[str]:
    """Closing «## Relacionado» section that docs/documentation-style.md asks of every document."""
    return ["", "## Relacionado", "", *(f"- [{title}]({href})" for title, href in links)]


def rows_with_pages(path: Path) -> list[tuple[int, object]]:
    """Parse growing page prefixes so each row keeps the page where the extractor first saw it."""
    document = pymupdf.open(path)
    found: list[tuple[int, object]] = []
    for last in range(document.page_count):
        rows = parse_decree_pages([document[index] for index in range(last + 1)])
        found.extend((last + 1, row) for row in rows[len(found):])
    return found


def before(dataset: Dataset | None, code: str) -> tuple[str, str]:
    if dataset is None:
        return "sin dataset previo", "sin dataset previo"
    try:
        record = dataset.lookup(code)
    except Exception:  # noqa: BLE001 - a missing code is a fact the reviewer must see
        return "no existe", "no existe"
    return str(getattr(record, "igi_text", None) or "—"), str(getattr(record, "ige_text", None) or "—")


def cell(value: object) -> str:
    return str(value if value not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def render() -> str:
    lines = [
        "# Lista de revisión humana: decretos LIGIE en las pruebas",
        "",
        "Generada con `python scripts/legal_review_checklist.py`. Cada fila es lo que **lee el extractor local**, no una conclusión jurídica.",
        "",
        "Una persona designada por el propietario compara cada fila con el PDF oficial y marca:",
        "",
        "- **Correcto:** la fracción, la descripción, la unidad, el IGI, el IGE y la página coinciden con el documento.",
        "- **Incorrecto:** anota en «Nota» el valor que dice el documento.",
        "",
        "También anota si falta alguna fila o algún transitorio. Marca con ☑ la columna «Correcto» y con `[x]` las casillas. No escribas tu nombre: al fusionar el PR, el flujo «Review signature» llena «Revisor» y «Fecha» con quien fusionó y la fecha del merge. La lista firmada se convierte en la anotación independiente que exige la [fase 02](../roadmap/legal-automation-02-legal-operations.md).",
        "",
        "«Antes» viene de la última release del dataset publicada antes del decreto. Los decretos de 2025 son anteriores al primer dataset (`data-2026.08.10`), así que su «antes» se toma del DOF.",
        "",
        "**Revisor:** ____________________  **Fecha:** __________",
    ]
    for name, (published, baseline) in FIXTURES.items():
        path = DECREES / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        dataset = Dataset.version(baseline) if baseline else None
        rows = rows_with_pages(path)
        lines += [
            "",
            f"## {name}",
            "",
            f"- Publicación en el DOF: {published}",
            f"- SHA-256 del PDF: `{digest}`",
            f"- Dataset «antes»: {f'`{baseline}`' if baseline else 'ninguno anterior'}",
            f"- Filas que leyó el extractor: {len(rows)}",
            "",
            "| # | Pág. | Fracción | Descripción | Unidad | IGI antes → después | IGE antes → después | Correcto | Nota |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for number, (page, row) in enumerate(rows, 1):
            igi_before, ige_before = before(dataset, row.code)
            lines.append(
                f"| {number} | {page} | `{row.code}` | {cell(row.description)} | {cell(row.unit)} "
                f"| {cell(igi_before)} → {cell(row.igi)} | {cell(ige_before)} → {cell(row.ige)} | ☐ | |"
            )
        lines += ["", "- [ ] No falta ninguna fila de la tabla del decreto.", "- [ ] Transitorios y entrada en vigor revisados (anótalos aquí):"]
    lines += related(("Lista prellenada con tres lecturas", "legal-review-prefill.md"), STATUS)
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "docs/research/legal-review-checklist.md")
    args = parser.parse_args()
    args.out.write_text(render(), encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
