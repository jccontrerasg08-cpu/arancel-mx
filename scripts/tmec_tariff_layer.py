"""Apply the T-MEC rate decree to every fraction of a release, as a research layer (nothing is published).

The decree (DOF 05-09-2022, note 5663487) works by exception: article 1 exempts every originating good "salvo aquellas
mercancías en que se indique lo contrario", and the exceptions are the fractions listed in articles 4 and 5. So each
fraction of the release gets one of four results, read from dof-diff-lab's hash-checked capture with no model in between:

* not listed: article 1, «Ex.»;
* article 4 only, or articles 4 and 5: the conditions those articles state, quoted short;
* article 5 only: marked ``dudosa``, because article 5 speaks only of goods qualifying from the United States or
  Mexico and does not say what applies to a Canadian good of those fractions.

A listed fraction whose entry has text after its description is also ``dudosa``: usually an «Observaciones» text
that narrows the exception, sometimes a description split over two lines; a person must read it. Every ``dudosa`` row goes to the review table of the Markdown report, where the
CI signature gate asks for a note in «Correcto (persona)» before it can be merged.

    python -m scripts.tmec_tariff_layer --release arancel_mx.csv --out docs/research/treaty-preferences
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
import csv
import hashlib
from pathlib import Path
import sys

from datetime import date
import re
from typing import Any

from scripts.decree_review_draft import download_capture

NOTE = 5663487
PUBLISHED = date(2022, 9, 5)
SHA256 = "caf5d95fae2879047caeebc965b753d26302127e80acc05b87f7b704eb09e0ad"
FRACTION = re.compile(r"\d{4}\.\d{2}\.\d{2}")
HEADING = re.compile(r"ART[IÍ]CULO (\d+)\.")

ART4 = "art. 4: «tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» si proviene de Canadá o no es mercancía calificada de EE. UU.; en otro caso, Ex. (art. 1)"
ART5 = "art. 5: «libre de arancel» si es calificada de EE. UU. o de México y hay declaración escrita del exportador (Sugar Reexport Program); sin ella, tasa del art. 1o. de la LIGIE sin reducción"
@dataclass
class Entry:
    line: int
    description: str = ""
    observations: list[str] = field(default_factory=list)


FIELDS = ("fraccion", "articulos", "renglones", "tasa_tmec", "observaciones", "estado")


def list_entries(text: str) -> dict[str, dict[int, Entry]]:
    """Each fraction listed in articles 4 and 5: per article, its line, description and observations (extra lines)."""
    entries: dict[str, dict[int, Entry]] = {}
    article: int | None = None
    current: Entry | None = None
    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        heading = HEADING.match(line)
        if heading or line.upper() == "TRANSITORIOS":
            article = int(heading.group(1)) if heading else None
            current = None
        elif article in (4, 5) and FRACTION.fullmatch(line):
            current = Entry(number)
            entries.setdefault(line, {})[article] = current
        elif current is not None and line:
            if not current.description:
                current.description = line
            else:
                current.observations.append(line)
    return entries


def classify(fraction: str, entries: dict[str, dict[int, Entry]]) -> dict[str, str]:
    listed = entries.get(fraction, {})
    observations = " / ".join(o for e in listed.values() for o in e.observations)
    lines = "; ".join(f"art. {a}: {e.line}" for a, e in sorted(listed.items()))
    if not listed:
        return {"fraccion": fraction, "articulos": "1", "renglones": "16", "tasa_tmec": "Ex. (art. 1)",
                "observaciones": "", "estado": "limpia"}
    articles = sorted(listed)
    rate = "; ".join(ART4 if a == 4 else ART5 for a in articles)
    doubts = []
    if articles == [5]:
        doubts.append("el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción")
    if observations:
        doubts.append("la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones)")
    return {"fraccion": fraction, "articulos": " y ".join(map(str, articles)), "renglones": lines, "tasa_tmec": rate,
            "observaciones": observations, "estado": f"dudosa: {'; '.join(doubts)}" if doubts else "limpia"}


def checked_text(row: dict[str, Any] | None) -> str:
    if row is None:
        raise ValueError(f"dof-diff-lab has no capture of note {NOTE} for {PUBLISHED}")
    text = str(row["text"])
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if digest != row.get("text_sha256") or digest != SHA256:
        raise ValueError(f"Capture of note {NOTE} hashes to {digest}, not the cited {SHA256}")
    return text


def release_fractions(path: Path) -> list[str]:
    with path.open(encoding="utf-8", newline="") as handle:
        return sorted({row["formatted_code"] for row in csv.DictReader(handle) if row["level"] == "fraccion8"})


def release_descriptions(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["formatted_code"]: row["description"] for row in csv.DictReader(handle) if row["level"] == "fraccion8"}


def coverage(observation: str, article: int) -> str:
    """What part of the fraction the exception covers, by the observation's first word (a literal reading, not a ruling)."""
    if observation.startswith("Únicamente"):
        return f"Solo lo que nombra la observación está en la lista del art. {article}; el resto de la fracción no está listado."
    if observation.startswith("Excepto"):
        return f"Toda la fracción está en la lista del art. {article}, salvo lo que nombra la observación."
    if observation[:1].islower():
        return f"No parece observación: empieza en minúscula y continúa la descripción. La lista del art. {article} cubriría toda la fracción."
    return "Sin regla de lectura: leer el texto."


def observation_table(entries: dict[str, dict[int, Entry]], descriptions: dict[str, str]) -> list[str]:
    rows = [(code, article, entry) for code, listed in sorted(entries.items()) for article, entry in sorted(listed.items())
            if entry.observations and code in descriptions]
    if not rows:
        return []
    return [
        "## Fracciones con texto tras la descripción",
        "",
        f"Texto literal de la captura (SHA-256 `{SHA256[:8]}…{SHA256[-4:]}`). «Qué cubre» es una lectura literal por la primera palabra de ese texto, no una decisión: el estado de estas filas sigue siendo `dudosa` y lo resuelve la nota de una persona en la tabla de abajo.",
        "",
        "| Fracción | Descripción (release) | Descripción en el decreto | Artículo | Texto tras la descripción (renglón) | Qué cubre la excepción |",
        "|---|---|---|---|---|---|",
        *(f"| {code} | {descriptions[code]} | {entry.description} | {article} | «{' / '.join(entry.observations)}» ({entry.line + 2}) | {coverage(entry.observations[0], article)} |"
          for code, article, entry in rows),
        "",
    ]


def person_notes(markdown: str) -> dict[str, str]:
    """Notes a person wrote in «Correcto (persona)» of the review table, by fraction, so a rebuild keeps them."""
    notes: dict[str, str] = {}
    header: list[str] | None = None
    for line in markdown.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif "Correcto (persona)" in header and len(cells) == len(header) and FRACTION.fullmatch(cells[0]):
            note = cells[header.index("Correcto (persona)")]
            if note:
                notes[cells[0]] = note
    return notes


def report(
    rows: list[dict[str, str]], missing: list[str], release_sha: str, observations: list[str] | None = None,
    notes: dict[str, str] | None = None,
) -> str:
    notes = notes or {}
    count = Counter(row["articulos"] for row in rows)
    doubtful = [row for row in rows if row["estado"].startswith("dudosa")]
    out = [
        "# T-MEC en toda la tarifa: qué artículo del decreto aplica a cada fracción",
        "",
        "**Estado:** borrador de investigación. Nada de esto se publica en la ficha, en `/data/v1` ni en la API, y nada está certificado. Fusionar este documento es la firma de quien revisó las filas dudosas; publicar tasas T-MEC es una decisión aparte de Juca.",
        "",
        "**Revisor:** ____________________  **Fecha:** __________",
        "",
        "## Fuente y método",
        "",
        f"- **Decreto:** DOF 05-09-2022 (vespertina), nota SIDOF {NOTE}, el mismo de la muestra de 15 fracciones (PR #513). Captura de dof-diff-lab con SHA-256 del texto `{SHA256}`, recalculado en cada corrida.",
        f"- **Release:** `arancel_mx.csv` con SHA-256 `{release_sha}`; {len(rows)} fracciones de 8 dígitos.",
        "- **Regla, sin IA:** el art. 1 exenta toda mercancía originaria salvo lo indicado en el decreto; las excepciones de tasa son las fracciones listadas en los arts. 4 y 5. `scripts/tmec_tariff_layer.py` busca cada fracción en esas listas.",
        "- **Resultado por fracción:** [`tmec-tarifa.csv`](tmec-tarifa.csv), con artículo, renglón del texto, tasa citada del decreto, observaciones y estado.",
        "- **Fuera de alcance:** reglas de origen (art. 2), certificados textiles (art. 3), remedios y cuotas (arts. 6 y 7), regulaciones no arancelarias (art. 8) y las reglas propias de autos usados.",
        "",
        "## Conteo",
        "",
        "| Listas del decreto (1 = ninguna, exenta por el art. 1) | Fracciones |",
        "|---|---:|",
        *(f"| {key} | {value:,} |" for key, value in sorted(count.items())),
        f"| **Total** | **{len(rows):,}** |",
        "",
        f"- **Listadas en los arts. 4 o 5:** {len(rows) - count['1']:,}.",
        f"- **Dudosas:** {len(doubtful)}. Van en la tabla de abajo y piden nota de una persona.",
        f"- **Fracciones del decreto que no existen en la release:** {len(missing)}" + (f" ({', '.join(missing)})." if missing else "."),
        "",
        *(observations or []),
        "## Filas para revisión humana",
        "",
        "| Fracción | Listas | Renglones | Texto tras la descripción | Estado | Correcto (persona) |",
        "|---|---|---|---|---|---|",
        *(f"| {r['fraccion']} | {r['articulos']} | {r['renglones']} | {r['observaciones'] or '—'} | {r['estado']} | {notes.get(r['fraccion'], '')} |" for r in doubtful),
        "",
    ]
    return "\n".join(out)


def build(
    text: str, fractions: list[str], release_sha: str, descriptions: dict[str, str] | None = None,
    notes: dict[str, str] | None = None,
) -> tuple[list[dict[str, str]], str]:
    entries = list_entries(text)
    rows = [classify(fraction, entries) for fraction in fractions]
    missing = sorted(set(entries) - set(fractions))
    return rows, report(rows, missing, release_sha, observation_table(entries, descriptions or {}), notes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, required=True, help="arancel_mx.csv of the release")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    text = checked_text(download_capture(NOTE, PUBLISHED))
    release_sha = hashlib.sha256(args.release.read_bytes()).hexdigest()
    report_path = args.out / "tmec-tarifa.md"
    notes = person_notes(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    rows, markdown = build(text, release_fractions(args.release), release_sha, release_descriptions(args.release), notes)
    with (args.out / "tmec-tarifa.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    report_path.write_text(markdown, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
