"""Turn each tariff decree the DOF monitor found into a review draft for a person.

Input is the evidence the source monitor already keeps (``out/monitor.json``: SIDOF note, title, SHA-256 of the
official document, table rows and transitory text). For every document with tariff-rate or NICO rows this writes
``docs/research/decrees/<date>-nota-<note>-<sha256 prefix>.md`` with:

- the source URL and SHA-256;
- the entry into force read from the transitory (or a stop when the formula is unknown);
- each rate row next to the IGI and IGE of the latest published release, and each NICO addition or suppression
  next to what that release shows;
- an empty column for the second reading, which a Claude Code session fills when asked (no API, no key);
- each row checked against the independent DOF capture kept by dof-diff-lab (public ``texto-AAAA-MM`` releases,
  read-only, no key): coincide, difiere with the capture's words, or no encontrada, plus that capture's
  ``text_sha256``. A missing release or note is stated and blocks nothing;
- the reviewer line: merging the draft PR is the reviewer's signature, and GitHub records who and when.

It writes evidence for review only. It never changes data, never marks anything as certified and never publishes.

    python -m scripts.decree_review_draft --monitor out/monitor.json --out-dir docs/research/decrees
"""
from __future__ import annotations

import argparse
from datetime import date
import gzip
import json
from pathlib import Path
from typing import Any, Callable
import urllib.error
import urllib.request

from scripts.decree_snapshot_check import read, verdict
from scripts.legal_review_checklist import related

from arancel_mx import Dataset
from arancel_mx.parsers.decree_transitory import parse_entry_into_force, transitory_text

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/research/decrees"
CAPTURE_URL = "https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-{month}/{day}.jsonl.gz"
CAPTURE_COLUMN = "Captura independiente (dof-diff-lab)"


def download_day(published: date) -> list[dict[str, Any]] | None:
    """Every note dof-diff-lab captured for one DOF day, or None when that release or day does not exist yet."""
    url = CAPTURE_URL.format(month=published.strftime("%Y-%m"), day=published.isoformat())
    try:
        with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https URL of a public release
            lines = gzip.decompress(response.read()).decode("utf-8").splitlines()
    except (urllib.error.URLError, OSError):
        return None
    return [json.loads(line) for line in lines if line.strip()]


def download_capture(note: int, published: date) -> dict[str, Any] | None:
    """The note as dof-diff-lab captured it on its publication day, or None when that release or note does not exist."""
    return next((row for row in download_day(published) or [] if str(row.get("code")) == str(note)), None)


def _norm(text: object) -> str:
    return " ".join(str(text).split())


def capture_verdict(capture_text: str, fraction: str, nico: str | None, description: str) -> str:
    """Compare one draft row with the independent capture, word for word (spacing aside).

    NICO rows must appear as three consecutive lines (fraction, NICO, description), as the DOF table reads. A rate row
    needs the description within the text that follows its fraction."""
    lines = [_norm(line) for line in capture_text.splitlines() if line.strip()]
    want = _norm(description)
    if nico is not None:
        found = [i for i in range(len(lines) - 2) if lines[i] == _norm(fraction) and lines[i + 1] == _norm(nico)]
        if not found:
            return "no encontrada"
        if any(lines[i + 2] == want for i in found):
            return "coincide"
        return f"difiere: «{cell(lines[found[0] + 2])}»"
    starts = [i for i, line in enumerate(lines) if line.startswith(_norm(fraction))]
    if not starts:
        return "no encontrada"
    if any(want in " ".join(lines[i : i + 6]) for i in starts):
        return "coincide"
    return f"difiere: «{cell(' '.join(lines[starts[0] : starts[0] + 2])[:200])}»"


def cell(value: object) -> str:
    """Make untrusted DOF text safe for one Markdown table cell."""
    text = " ".join(str(value if value not in (None, "") else "—").split())
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def rate_rows(document: dict[str, Any]) -> list[list[str]]:
    """Rows the monitor read as code, description, unit, IGI and IGE."""
    return [row["cells"] for row in document.get("rows", []) if row.get("operation") == "rate" and len(row.get("cells", [])) == 5]


def nico_rows(document: dict[str, Any]) -> list[dict[str, Any]]:
    """NICO additions and suppressions the monitor read as fraction, NICO and description."""
    return [row for row in document.get("rows", []) if row.get("operation") in ("nico", "suppress") and len(row.get("cells", [])) == 3]


def nico_verdict(row: dict[str, Any], lookup: Callable[[str], object]) -> tuple[str, str]:
    """What the release shows for one NICO operation: (description in the release, comparison)."""
    try:
        record = lookup(row["code"])
    except Exception:  # noqa: BLE001 - a code missing from a release is a fact to report
        return "no existe", "ya no está" if row["operation"] == "suppress" else "no existe"
    description = str(getattr(record, "description", None) or "—")
    if row["operation"] == "suppress":
        return description, "sigue en la release"
    same = " ".join(description.split()).casefold().rstrip(".") == " ".join(row["cells"][2].split()).casefold().rstrip(".")
    return description, "coincide" if same else "otra descripción"


def file_name(document: dict[str, Any]) -> str:
    # The SHA-256 prefix makes a changed official document a new draft instead of overwriting the reviewed one.
    return f"{date.fromisoformat(document['published_at']).isoformat()}-nota-{int(document['note'])}-{document['sha256'][:8]}.md"


def render_document(
    document: dict[str, Any], release_tag: str, lookup: Callable[[str], object], capture: dict[str, Any] | None = None
) -> str:
    published = date.fromisoformat(document["published_at"])
    transitory = "TRANSITORIO " + document.get("transitory", "")
    force = parse_entry_into_force(transitory, published)
    if force is None:
        entry = "**No reconocida:** el transitorio no usa una fórmula conocida. La persona la lee en el documento."
    else:
        entry = f"{force.effective_from}" + (f", hasta {force.effective_to} (exclusivo)" if force.effective_to else "") + f" — {force.rule}"
    lines = [
        f"# Revisión: {cell(document['title'])}",
        "",
        "Borrador generado por `scripts/decree_review_draft.py` a partir de la evidencia del monitor del DOF. "
        "Es material para revisión: **no** es una conclusión jurídica, no cambia datos y no certifica nada. El DOF es la publicación oficial.",
        "",
        f"- Publicación en el DOF: {published}",
        f"- Documento oficial: {document['url']}",
        f"- SHA-256 del documento: `{document['sha256']}`",
        f"- Entrada en vigor leída del transitorio: {entry}",
        f"- Transitorio: «{cell((transitory_text(transitory) or '')[:1500])}»",
        f"- Release comparada: `{release_tag}`",
        "",
        "| # | Fracción | Descripción | Unidad | IGI / IGE del decreto | IGI / IGE en la release | Comparación | Segunda lectura (IA) | Correcto (persona) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for number, (code, description, unit, igi, ige) in enumerate(rate_rows(document), 1):
        published_cell = read(lookup, code.replace(".", ""))
        lines.append(
            f"| {number} | `{cell(code)}` | {cell(description)} | {cell(unit)} | {cell(igi)} / {cell(ige)} "
            f"| {cell(published_cell.igi)} / {cell(published_cell.ige)} | {verdict(igi, ige, published_cell)} | pendiente | ☐ |"
        )
    if not rate_rows(document):
        lines = lines[:-3]
    nicos = nico_rows(document)
    if nicos:
        lines += [
            "",
            "| # | Fracción | NICO | Operación | Descripción del acuerdo | Descripción en la release | Comparación | Segunda lectura (IA) | Correcto (persona) |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for number, row in enumerate(nicos, 1):
            fraction, nico, description = row["cells"]
            in_release, comparison = nico_verdict(row, lookup)
            operation = "supresión" if row["operation"] == "suppress" else "alta"
            lines.append(
                f"| {number} | `{cell(fraction)}` | `{cell(nico)}` | {operation} | {cell(description)} | {cell(in_release)} | {comparison} | pendiente | ☐ |"
            )
    lines += [
        "",
        "«Difiere», «no existe» o «sigue en la release» es lo esperado mientras la release aún no incluye el decreto; no es un error por sí mismo.",
        "",
        *capture_section(document, capture),
        "## Segunda lectura (IA)",
        "",
        "Pendiente. Pídela a una sesión de Claude Code: «haz la segunda lectura del decreto de "
        f"`{file_name(document)}`». La sesión lee el documento oficial desde imágenes de página, guarda lo leído en "
        f"`{Path(file_name(document)).with_suffix('.second-reading.json').name}` y corre `python -m scripts.decree_second_reading` "
        "para llenar la columna (corroborada, discrepa o dudosa, con su cita). Lo sube a esta misma rama. Sin API ni llaves.",
        "",
        "## Firma",
        "",
        "Fusionar el PR de este borrador es la firma del revisor: GitHub registra quién lo fusionó y cuándo. "
        "Si la segunda lectura corroboró todas las filas, se fusiona sin editar nada («Ready for review» y «Squash and merge»). "
        "Una fila que «discrepa», «dudosa» o sin segunda lectura necesita una nota en «Correcto (persona)» con lo que dice el "
        "documento oficial; hasta entonces el CI bloquea el merge (`scripts/review_signoff.py`). La línea siguiente se llena "
        "con quien fusionó y la fecha del merge:",
        "",
        "**Revisor:** ____________________  **Fecha:** __________",
        *related(("Borradores de revisión de decretos", "README.md"), ("Estado de la automatización jurídica", "../../roadmap/legal-automation-status.md")),
    ]
    return "\n".join(lines) + "\n"


def capture_section(document: dict[str, Any], capture: dict[str, Any] | None) -> list[str]:
    """Each row against dof-diff-lab's independent capture of the same note. Never certifies anything."""
    published = date.fromisoformat(document["published_at"])
    head = [f"## {CAPTURE_COLUMN}", ""]
    if capture is None:
        month = published.strftime("%Y-%m")
        return head + [
            f"Captura no disponible: la release `texto-{month}` de dof-diff-lab no tiene todavía la nota {int(document['note'])} "
            f"del {published}. No bloquea la firma; vuelve a generar el borrador cuando exista.",
            "",
        ]
    text = str(capture.get("text") or "")
    rows = [(code, None, description) for code, description, *_ in rate_rows(document)]
    rows += [(row["cells"][0], row["cells"][1], row["cells"][2]) for row in nico_rows(document)]
    verdicts = [capture_verdict(text, fraction, nico, description) for fraction, nico, description in rows]
    counts = {word: sum(v.startswith(word) for v in verdicts) for word in ("coincide", "difiere", "no encontrada")}
    lines = head + [
        f"Texto de la nota capturado por dof-diff-lab (`texto-{published.strftime('%Y-%m')}`, `{published}.jsonl.gz`), "
        f"`text_sha256` `{cell(capture.get('text_sha256'))}`. Es otra captura del mismo DOF, hecha por otro proyecto y otro camino; "
        "corrobora la transcripción, no es autoridad jurídica.",
        "",
        f"Resultado: {counts['coincide']} coinciden, {counts['difiere']} difieren y {counts['no encontrada']} no se encontraron. "
        "Una fila que difiere bloquea la firma hasta tener nota en «Correcto (persona)».",
        "",
        f"| # | Fracción | NICO | {CAPTURE_COLUMN} | Correcto (persona) |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {number} | `{cell(fraction)}` | {f'`{cell(nico)}`' if nico else '—'} | {verdict} | ☐ |"
        for number, ((fraction, nico, _), verdict) in enumerate(zip(rows, verdicts), 1)
    ]
    return lines + [""]


def write_drafts(
    monitor: dict[str, Any],
    out_dir: Path,
    open_release: Callable[[], object] = Dataset.latest,
    load_capture: Callable[[int, date], dict[str, Any] | None] = download_capture,
) -> list[Path]:
    """Write one draft per tariff decree that has none yet; return the new files.

    An existing draft is never rewritten: it may already hold the second reading or the reviewer's marks."""
    documents = [doc for doc in monitor.get("documents", {}).values() if rate_rows(doc) or nico_rows(doc)]
    if not documents:
        return []
    release = open_release()
    tag = f"data-{release.info.dataset_version}"  # type: ignore[attr-defined]
    out_dir.mkdir(parents=True, exist_ok=True)
    changed: list[Path] = []
    for document in sorted(documents, key=lambda doc: (doc["published_at"], int(doc["note"]))):
        path = out_dir / file_name(document)
        if path.exists():
            continue
        capture = load_capture(int(document["note"]), date.fromisoformat(document["published_at"]))
        path.write_text(render_document(document, tag, release.lookup, capture), encoding="utf-8")  # type: ignore[attr-defined]
        changed.append(path)
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--monitor", type=Path, default=ROOT / "out/monitor.json")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    monitor = json.loads(args.monitor.read_text(encoding="utf-8")) if args.monitor.exists() else {}
    for path in write_drafts(monitor, args.out_dir):
        print(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
