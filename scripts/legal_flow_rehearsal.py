"""Shadow rehearsal of the whole legal flow for one DOF document, end to end, without publishing anything.

Steps, each with its evidence:

1. Detection: the official copy a release kept (``official-sources.tar.gz``) is checked against the SHA-256 in its
   ``source_capture.json`` and read with the monitor's own extractor.
2. Draft: ``decree_review_draft`` writes the review draft against the release before the entry into force.
3. Second reading: the committed transcription read from page images fills the draft (``decree_second_reading``).
4. Replay: the operations the extractor read are replayed on that release with the shadow engine and compared with
   a later release; every difference left is unexplained.
5. Gate: nothing here can publish. The report lists what production would still need.

    gh release download data-2026.12.25 -p official-sources.tar.gz -D /tmp/s && tar xzf /tmp/s/official-sources.tar.gz -C /tmp/s
    python -m scripts.legal_flow_rehearsal --sources /tmp/s/official-sources
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
import hashlib
import html
import json
from pathlib import Path
import re
import tempfile
from typing import Any, Callable

from scripts.decree_review_draft import write_drafts
from scripts.decree_second_reading import fill
from scripts.decree_snapshot_check import Row, load_snapshot

from arancel_mx import Dataset
from arancel_mx.parsers.decree_transitory import parse_entry_into_force
from arancel_mx.pipeline.dof_extract import extract
from arancel_mx.pipeline.semantic_reconciliation import LegalTransition, TariffState, compare_snapshots, replay_transitions_duckdb

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs/research/legal-flow-rehearsal.md"
NOTE, SOURCES_RELEASE, BASELINE, PREVIOUS, OBSERVED = 5804791, "data-2026.12.25", "data-2026.11.24", "data-2026.12.11", "data-2026.12.12"
READING = ROOT / "docs/research/decrees/2026-11-24-nota-5804791-5d9cec4b.second-reading.json"


@dataclass(frozen=True)
class Rehearsal:
    sha256: str
    published: date
    rows: int
    effective_from: date | None
    draft_name: str
    second_reading: dict[str, int]
    baseline: tuple[str, date]
    observed: tuple[str, date]
    previous: tuple[str, date, int]
    transitions: int
    observed_changes: int
    unexplained: tuple[str, ...]


def detect(sources: Path, note: int) -> dict[str, Any]:
    """Read the kept official copy with the monitor's extractor, after checking its SHA-256."""
    name = f"dof-amendment-{note}.html"
    capture = {item["filename"]: item for item in json.loads((sources / "source_capture.json").read_text(encoding="utf-8"))}[name]
    raw = (sources / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != capture["sha256"]:
        raise ValueError(f"{name} does not match the SHA-256 its release recorded")
    title = re.search(r"ACUERDO[^<]{20,400}|DECRETO[^<]{20,400}", raw.decode("utf-8", "replace"))
    return extract(note, date.fromisoformat(capture["published_at"]), html.unescape(" ".join(title.group(0).split())) if title else "", raw)


def transitions(evidence: dict[str, Any], effective_on: date, baseline: list[Row]) -> list[LegalTransition]:
    """NICO additions and suppressions the extractor read. A new NICO takes unit and rates from its fraction,
    as the releases mark it (``values_from_level = 'fraccion8'``)."""
    state = {row[0]: row for row in baseline}
    result = []
    for sequence, row in enumerate(r for r in evidence["rows"] if r["operation"] in ("nico", "suppress")):
        code = row["code"]
        if row["operation"] == "suppress":
            before, after = TariffState(*state[code][:5]), None
        else:
            parent = state[code[:8]]
            before, after = None, TariffState(code, row["cells"][2], parent[2], parent[3], parent[4])
        result.append(LegalTransition(f"{evidence['note']}:{code}", effective_on, sequence, evidence["sha256"], f"sidof:{evidence['note']}", before, after))
    return result


def rehearse(sources: Path, load: Callable[[str], tuple[date, list[Row]]] = load_snapshot, open_release: Callable[[str], object] = Dataset.version) -> Rehearsal:
    evidence = detect(sources, NOTE)
    published = date.fromisoformat(evidence["published_at"])
    force = parse_entry_into_force("TRANSITORIO " + evidence["transitory"], published)
    with tempfile.TemporaryDirectory() as tmp:
        [draft] = write_drafts({"documents": {str(NOTE): evidence}}, Path(tmp), open_release=lambda: open_release(BASELINE))
        _, counts = fill(draft.read_text(encoding="utf-8"), json.loads(READING.read_text(encoding="utf-8")))
    (baseline_on, baseline), (observed_on, observed), (previous_on, previous) = load(BASELINE), load(OBSERVED), load(PREVIOUS)
    if force is None:
        raise ValueError("The transitory needs a person; the replay does not assume a date")
    operations = transitions(evidence, force.effective_from, baseline)
    states = lambda rows: [TariffState(*row[:5]) for row in rows]  # noqa: E731
    import duckdb

    connection = duckdb.connect(":memory:")
    try:
        expected = replay_transitions_duckdb(
            connection, states(baseline), operations,
            baseline_on=baseline_on, as_of=observed_on,
        )
    finally:
        connection.close()
    return Rehearsal(
        sha256=evidence["sha256"], published=published, rows=len(evidence["rows"]), effective_from=force.effective_from,
        draft_name=draft.name, second_reading=counts, baseline=(BASELINE, baseline_on), observed=(OBSERVED, observed_on),
        previous=(PREVIOUS, previous_on, len(compare_snapshots(states(baseline), states(previous)))),
        transitions=len(operations), observed_changes=len(compare_snapshots(states(baseline), states(observed))),
        unexplained=tuple(f"{d.code} {d.field}" for d in compare_snapshots(expected, states(observed))),
    )


def render(r: Rehearsal) -> str:
    lag = (r.observed[1] - r.effective_from).days if r.effective_from else None
    return "\n".join([
        "# Ensayo en sombra del flujo legal completo (fase 04)",
        "",
        "Generado por `python -m scripts.legal_flow_rehearsal`. Recorre, sin publicar nada, los pasos que seguirá cada "
        f"decreto nuevo con la nota SIDOF {NOTE} (acuerdo de NICO). No toca la compuerta de publicación ni los datos, y "
        "no es una conclusión jurídica.",
        "",
        "| Paso | Evidencia | Resultado |",
        "|---|---|---|",
        f"| 1. Detección | Copia oficial en `official-sources.tar.gz` de `{SOURCES_RELEASE}`; SHA-256 `{r.sha256}` igual al de `source_capture.json` | El extractor del monitor lee {r.rows} filas. Publicación {r.published}. |",
        f"| 2. Entrada en vigor | Transitorio leído con `parse_entry_into_force` | {r.effective_from or 'no reconocida: decide una persona'} |",
        f"| 3. Borrador | `decree_review_draft` contra `{r.baseline[0]}`, la release anterior a la entrada en vigor | `{r.draft_name}` |",
        f"| 4. Segunda lectura | Transcripción desde imágenes de página (`{READING.name}`) aplicada con `decree_second_reading` | {r.second_reading['corroborada']} corroboradas, {r.second_reading['discrepa']} discrepan, {r.second_reading['dudosa']} dudosas |",
        f"| 5. Replay | {r.transitions} operaciones del extractor sobre `{r.baseline[0]}` ({r.baseline[1]}), comparadas con `{r.observed[0]}` ({r.observed[1]}) | {r.observed_changes} cambios publicados, {len(r.unexplained)} sin explicar{': ' + ', '.join(r.unexplained) if r.unexplained else ''} |",
        "| 6. Compuerta | `legal_shadow.py` fija `publishable` y `release_gate_passed` en `false`; este ensayo no la llama ni la cambia | Nada publicado |",
        "",
        "## Hallazgo",
        "",
        f"La primera release que muestra el acuerdo es `{r.observed[0]}`, {lag} días después de la entrada en vigor leída "
        f"del transitorio ({r.effective_from}). `{r.previous[0]}` ({r.previous[1]}) tenía {r.previous[2]} diferencias con "
        f"`{r.baseline[0]}`: todavía no mostraba el acuerdo. "
        "El flujo de borradores acorta ese lapso solo si alguien revisa y firma pronto; no cambia los datos por sí mismo.",
        "",
        "## Qué faltaría para producción",
        "",
        "1. La firma de una persona en cada borrador (fusionar su PR), empezando por el de esta nota.",
        "2. Que GitHub Actions pueda abrir PRs en el repositorio, para que el flujo diario abra los borradores solo.",
        "3. La decisión del propietario sobre la compuerta del flujo de publicación (fase 04), incluida la ruta `no_change`.",
        "4. Captura durable del documento firmado de cada decreto, no solo de la copia HTML.",
        "5. Un caso con tasas además de NICO: el replay de tasas ya se ensayó con el decreto de octubre de 2026 "
        "([comparación con releases](decree-snapshot-check.md)).",
        "",
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sources", type=Path, required=True, help="extracted official-sources directory of the release")
    args = parser.parse_args()
    REPORT.write_text(render(rehearse(args.sources)), encoding="utf-8")
    print(REPORT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
