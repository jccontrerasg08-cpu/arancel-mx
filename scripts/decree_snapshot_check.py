"""Compare what the extractor reads in each LIGIE decree fixture with published dataset releases.

For every row of a decree it shows the IGI and IGE in the last release before the publication (when one
exists), in the first release after it, and in a later release. A match means the published dataset carries
the value the extractor read; a difference is listed for review, not resolved: a later decree, a temporary
rate that expired or an extraction error can all explain it. This is the "comparison with later snapshots"
of phase 03. It corroborates; it is never a legal finding and does not replace the human checklist.

    python -m scripts.decree_snapshot_check --current data-2026.12.24.r0002 --out docs/research/decree-snapshot-check.md
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from scripts.legal_review_checklist import DECREES, ROOT, rows_with_pages

from arancel_mx import Dataset

# Fixture -> (publication date in the DOF, last release before it or None, first release after it). The 2025
# decrees predate every release; data-2026.08.10 uses schema 1, which this package no longer opens, so the first
# readable release, data-2026.08.11, stands in for "first after".
FIXTURES = {
    "LIGIE_2022_ref01_21jul25.pdf": ("2025-07-21", None, "data-2026.08.11"),
    "LIGIE_2022_tarifa13_10nov25.pdf": ("2025-11-10", None, "data-2026.08.11"),
    "LIGIE_2022_tarifa16_13oct26.pdf": ("2026-10-13", "data-2026.10.12", "data-2026.10.19"),
}
MISSING = "no existe"


def normalize(value: object) -> str:
    """Compare rates as written, ignoring case, spaces and a trailing period ("Ex." equals "ex")."""
    return " ".join(str(value or "").split()).casefold().rstrip(".")


@dataclass(frozen=True)
class Cell:
    igi: str
    ige: str


def read(lookup: Callable[[str], object], code: str) -> Cell:
    try:
        record = lookup(code)
    except Exception:  # noqa: BLE001 - a code missing from a release is a fact to report
        return Cell(MISSING, MISSING)
    return Cell(str(getattr(record, "igi_text", None) or "—"), str(getattr(record, "ige_text", None) or "—"))


def verdict(decree_igi: object, decree_ige: object, cell: Cell) -> str:
    if cell.igi == MISSING:
        return "no existe"
    same = normalize(decree_igi) == normalize(cell.igi) and normalize(decree_ige) == normalize(cell.ige)
    return "coincide" if same else "difiere"


def cell(value: object) -> str:
    return str(value if value not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def render(current: str, open_release: Callable[[str], object] = Dataset.version) -> str:
    lines = [
        "# Decretos de prueba frente a las releases publicadas",
        "",
        "Generado con `python -m scripts.decree_snapshot_check --current <release>`. Compara lo que **lee el extractor** en cada decreto con el IGI y el IGE de releases publicadas del dataset. Es la «comparación con snapshots posteriores» de la [fase 03](../roadmap/legal-automation-03-semantic-reconciliation.md).",
        "",
        "- **Coincide:** la release publica el valor que leyó el extractor.",
        "- **Difiere:** queda para revisión; no se resuelve aquí. Lo puede explicar un decreto posterior, una tasa temporal que venció o un error de extracción.",
        "",
        "No es una conclusión jurídica ni sustituye la [lista de revisión humana](legal-review-checklist.md). El DOF es la publicación oficial.",
        "",
        f"Release posterior usada en todas las tablas: `{current}`.",
    ]
    releases: dict[str, object] = {}

    def release(tag: str) -> object:
        if tag not in releases:
            releases[tag] = open_release(tag)
        return releases[tag]

    totals = {"coincide": 0, "difiere": 0, "no existe": 0}
    for name, (published, before, after) in FIXTURES.items():
        rows = rows_with_pages(DECREES / name)
        lines += [
            "",
            f"## {name}",
            "",
            f"- Publicación en el DOF: {published}",
            f"- Release anterior: {f'`{before}`' if before else 'ninguna'} · primera posterior: `{after}` · posterior: `{current}`",
            "",
            "| Fracción | Decreto (IGI / IGE) | Anterior | Primera posterior | Veredicto | Posterior | Veredicto |",
            "|---|---|---|---|---|---|---|",
        ]
        for _page, row in rows:
            old = read(release(before).lookup, row.code) if before else None
            first = read(release(after).lookup, row.code)
            last = read(release(current).lookup, row.code)
            first_verdict, last_verdict = verdict(row.igi, row.ige, first), verdict(row.igi, row.ige, last)
            totals[last_verdict] += 1
            lines.append(
                f"| `{row.code}` | {cell(row.igi)} / {cell(row.ige)} | {f'{cell(old.igi)} / {cell(old.ige)}' if old else '—'} "
                f"| {cell(first.igi)} / {cell(first.ige)} | {first_verdict} | {cell(last.igi)} / {cell(last.ige)} | {last_verdict} |"
            )
    lines += ["", f"**Frente a `{current}`:** {totals['coincide']} coinciden, {totals['difiere']} difieren, {totals['no existe']} no existen."]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--current", required=True, help="Published release to compare against, e.g. data-2026.12.24.r0002")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/research/decree-snapshot-check.md")
    args = parser.parse_args()
    args.out.write_text(render(args.current), encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
