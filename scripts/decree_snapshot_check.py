"""Compare what the extractor reads in each LIGIE decree fixture with published dataset releases.

For every row of a decree it shows the IGI and IGE in the last release before the publication (when one
exists), in the first release after it, and in a later release. A match means the published dataset carries
the value the extractor read; a difference is listed for review, not resolved: a later decree, a temporary
rate that expired or an extraction error can all explain it. This is the "comparison with later snapshots"
of phase 03. It corroborates; it is never a legal finding and does not replace the human checklist.

It also replays each decree that has a readable release before it: the rates the extractor read are applied to
that release with the shadow replay engine, and every fraction and NICO of the result is compared with the release
after it, so a change between the two releases that the decree does not explain is listed.

    python -m scripts.decree_snapshot_check --current data-2026.12.24.r0002 --out docs/research/decree-snapshot-check.md
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Callable, Sequence

from scripts.legal_review_checklist import DECREES, ROOT, related, rows_with_pages

import pymupdf

from arancel_mx import Dataset
from arancel_mx.parsers.decree_transitory import EntryIntoForce, parse_entry_into_force
from arancel_mx.pipeline.semantic_reconciliation import Difference, LegalTransition, TariffState, compare_snapshots, replay_transitions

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


# Current fractions and NICOs of a release, with where each NICO takes its rates from.
SNAPSHOT_SQL = (
    "SELECT code, description, unit_name, igi_text, ige_text, values_from_level FROM arancel_mx "
    "WHERE is_current AND level IN ('fraccion8', 'nico10') ORDER BY code"
)
Row = tuple[str, str, str | None, str | None, str | None, str | None]


def load_snapshot(tag: str) -> tuple[date, list[Row]]:
    with Dataset.version(tag).connect() as connection:
        effective = connection.execute("SELECT effective_as_of FROM dataset_release").fetchone()[0]
        return effective, connection.execute(SNAPSHOT_SQL).fetchall()


def decree_transitions(
    name: str, digest: str, effective_on: date, decree_rows: Sequence[tuple[int, object]], baseline: Sequence[Row]
) -> tuple[list[LegalTransition], list[str]]:
    """Turn each rate the extractor read into transitions for the fraction and the NICOs that inherit its rates.

    Returns the transitions and the codes the decree names that the baseline does not have (reported, never guessed).
    """
    state = {row[0]: row for row in baseline}
    transitions: list[LegalTransition] = []
    missing: list[str] = []
    for page, row in decree_rows:
        if row.code not in state:
            missing.append(row.code)
            continue
        targets = [row.code] + [code for code, *_, source in baseline if code[:8] == row.code and len(code) == 10 and source == "fraccion8"]
        for code in targets:
            before = TariffState(*state[code][:5])
            after = replace(before, igi=row.igi, ige=row.ige)
            if after != before:
                transitions.append(
                    LegalTransition(f"{name}:{code}", effective_on, len(transitions), digest, f"{name}#page={page}", before, after)
                )
    return transitions, missing


def entry_into_force(name: str, published: str) -> EntryIntoForce:
    """Read the decree's transitory; stop when its formula is not one the parser knows."""
    with pymupdf.open(DECREES / name) as document:
        text = " ".join(page.get_text() for page in document)
    force = parse_entry_into_force(text, date.fromisoformat(published))
    if force is None:
        raise ValueError(f"{name}: the transitory needs a person; no entry into force was assumed")
    return force


@dataclass(frozen=True)
class Replay:
    observed_changes: int
    unexplained: tuple[Difference, ...]
    missing: tuple[str, ...]
    transitions: int


def replay_decree(name: str, published: str, before: str, after: str, load: Callable[[str], tuple[date, list[Row]]] = load_snapshot) -> Replay:
    """Apply the decree to the release before it and compare the whole result with the release after it."""
    (baseline_on, baseline), (as_of, observed) = load(before), load(after)
    states = lambda rows: [TariffState(*row[:5]) for row in rows]  # noqa: E731
    path = DECREES / name
    force = entry_into_force(name, published)
    if force.effective_to is not None and as_of >= force.effective_to:
        # A temporary rate has expired: which rate applies afterwards is a legal question the replay does not answer.
        raise ValueError(f"{name}: the temporary rate ended on {force.effective_to}; a person decides the rate after it")
    transitions, missing = decree_transitions(name, hashlib.sha256(path.read_bytes()).hexdigest(), force.effective_from, rows_with_pages(path), baseline)
    expected = replay_transitions(states(baseline), transitions, baseline_on=baseline_on, as_of=as_of)
    return Replay(
        observed_changes=len(compare_snapshots(states(baseline), states(observed))),
        unexplained=compare_snapshots(expected, states(observed)),
        missing=tuple(missing),
        transitions=len(transitions),
    )


def render_replay(load: Callable[[str], tuple[date, list[Row]]] = load_snapshot) -> str:
    lines = [
        "",
        "## Replay: release anterior + decreto frente a la release posterior",
        "",
        "Aplica cada tasa que leyó el extractor a la release anterior al decreto (la fracción y los NICO que toman sus tasas de ella) con el motor de replay en sombra, y compara **todas** las fracciones y NICO del resultado con la primera release posterior. Un cambio entre releases que el decreto no explica queda listado.",
        "",
        "La fecha de entrada en vigor sale del transitorio de cada decreto (`parse_entry_into_force`). Si el transitorio no usa una fórmula conocida, el replay se detiene. Una tasa temporal solo se aplica antes de su fin: comparar contra una release posterior al vencimiento detiene el replay, porque qué tasa vuelve después lo decide una persona. Los decretos sin release anterior legible no se pueden reproducir.",
        "",
        "| Decreto | Release anterior → posterior | Cambios entre releases | Transiciones del decreto | Sin explicación | Fracciones del decreto que no existían |",
        "|---|---|---|---|---|---|",
    ]
    details: list[str] = []
    for name, (published, before, after) in FIXTURES.items():
        if before is None:
            lines.append(f"| {name} | sin release anterior | — | — | no se puede reproducir | — |")
            continue
        result = replay_decree(name, published, before, after, load)
        lines.append(
            f"| {name} | `{before}` → `{after}` | {result.observed_changes} | {result.transitions} | {len(result.unexplained)} | {len(result.missing)} |"
        )
        details += [f"- {name}: `{item.code}` {item.field}: esperado {cell(item.expected)}, publicado {cell(item.observed)}" for item in result.unexplained]
        details += [f"- {name}: `{code}` no existe en `{before}`" for code in result.missing]
    if details:
        lines += ["", "Diferencias para revisión:", "", *details]
    return "\n".join(lines) + "\n"


SECOND_READING = ROOT / "docs/research/legal-review-second-reading.json"


def render_entry_into_force(second_reading: Path = SECOND_READING) -> str:
    reading = json.loads(second_reading.read_text(encoding="utf-8"))["decrees"]
    lines = [
        "",
        "## Entrada en vigor leída del transitorio",
        "",
        "El parser reconoce pocas fórmulas literales y se detiene ante cualquier otra. «Fin» es el primer día en que la tasa ya no aplica. Los días se cuentan como naturales desde la publicación y los años desde la entrada en vigor; esas reglas de cómputo las confirma la persona que firma la lista.",
        "",
        "| Decreto | Publicación | En vigor desde | Fin | Fórmula | ¿Coincide con la segunda lectura? |",
        "|---|---|---|---|---|---|",
    ]
    for name, (published, _before, _after) in FIXTURES.items():
        force = entry_into_force(name, published)
        same = " ".join(force.text.split()) == " ".join(reading[name]["transitory"]["text"].split())
        lines.append(f"| {name} | {published} | {force.effective_from} | {force.effective_to or '—'} | {force.rule} | {'sí' if same else '**no**'} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--current", required=True, help="Published release to compare against, e.g. data-2026.12.24.r0002")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/research/decree-snapshot-check.md")
    args = parser.parse_args()
    closing = "\n".join(related(
        ("Fase 03: reconciliación semántica", "../roadmap/legal-automation-03-semantic-reconciliation.md"),
        ("Lista prellenada con tres lecturas", "legal-review-prefill.md"),
    )) + "\n"
    args.out.write_text(render(args.current) + render_entry_into_force() + render_replay() + closing, encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
