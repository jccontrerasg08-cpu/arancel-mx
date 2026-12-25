"""Fill a review draft's second-reading column from an independent transcription.

A Claude Code session reads the official document from page images, not with the monitor's HTML parser, and writes
what it read to ``<draft>.second-reading.json``. This script compares that transcription with each row of the draft
and writes, for every row:

- ``corroborada`` when the transcription says exactly what the draft says (spaces collapsed, nothing else ignored);
- ``discrepa`` with the transcribed text when they differ;
- ``dudosa`` when the row was not read or the reader marked it ``"uncertain": true``.

Operations in the document that the draft lacks, a count that does not match the one the document states, and a
different transitory are listed under the section as discrepancies. It never marks anything correct for the person
and never certifies: the reviewer's column and signature stay empty.

    python -m scripts.decree_second_reading docs/research/decrees/<draft>.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

from scripts.decree_review_draft import cell

_NICO_ROW = re.compile(r"^\| (\d+) \| `([^`]+)` \| `([^`]+)` \| (alta|supresión) \| (.*?) \| .*? \| [^|]+ \| pendiente \| ☐ \|$")
_RATE_ROW = re.compile(r"^\| (\d+) \| `([^`]+)` \| (.*?) \| (.*?) \| (.*?) / (.*?) \| .*? \| [^|]+ \| pendiente \| ☐ \|$")
_SECTION = re.compile(r"## Segunda lectura \(IA\)\n\nPendiente\..*?\n\n(?=## Firma)", re.S)


def _same(a: str, b: str) -> bool:
    return " ".join(a.split()) == " ".join(b.split())


def _verdict(row: dict[str, Any] | None, expected: dict[str, str]) -> str:
    if row is None:
        return "dudosa: no leída"
    if row.get("uncertain"):
        return f"dudosa: «{cell(row.get('text', row.get('igi', '')))}»"
    differences = [f"{key} «{cell(row.get(key, ''))}»" for key, value in expected.items() if not _same(cell(row.get(key, "")), value)]
    if differences:
        return "discrepa: el documento dice " + "; ".join(differences)
    quote = expected.get("text") or f"{expected['igi']} / {expected['ige']}"
    return f"corroborada: «{quote}»"


def fill(draft: str, reading: dict[str, Any]) -> tuple[str, dict[str, int]]:
    rows = {(r["fraction"], r.get("nico", "")): r for r in reading["rows"]}
    seen: set[tuple[str, str]] = set()
    counts = {"corroborada": 0, "discrepa": 0, "dudosa": 0}
    drafted = {"alta": 0, "supresión": 0}
    lines = []
    for line in draft.splitlines():
        nico, rate = _NICO_ROW.match(line), _RATE_ROW.match(line)
        if nico:
            key = (nico.group(2), nico.group(3))
            drafted[nico.group(4)] += 1
            verdict = _verdict(rows.get(key), {"operation": nico.group(4), "text": nico.group(5)})
        elif rate:
            key = (rate.group(2), "")
            verdict = _verdict(rows.get(key), {"igi": rate.group(5), "ige": rate.group(6)})
        else:
            lines.append(line)
            continue
        seen.add(key)
        counts[verdict.split(":")[0]] += 1
        lines.append(line.replace("| pendiente | ☐ |", f"| {verdict} | ☐ |"))
    extra = [f"`{k[0]}`" + (f" NICO `{k[1]}`" if k[1] else "") for k in rows if k not in seen]
    problems = [f"- En el documento pero no en el borrador: {', '.join(extra)}."] if extra else []
    stated = reading.get("stated_counts")
    if stated and (stated["created"], stated["suppressed"]) != (drafted["alta"], drafted["supresión"]):
        problems.append(f"- El documento dice «{cell(stated['quote'])}», el borrador tiene {drafted['alta']} altas y {drafted['supresión']} supresiones.")
    transitory = re.search(r"^- Transitorio: «(.*)»$", draft, re.M)
    if reading.get("transitory") and transitory and not _same(cell(reading["transitory"]), transitory.group(1)):
        problems.append(f"- El transitorio leído dice «{cell(reading['transitory'])}».")
    summary = [
        "## Segunda lectura (IA)",
        "",
        f"Hecha el {reading['read_on']} desde imágenes de página del documento oficial (SHA-256 `{reading['source_sha256']}`), "
        f"transcritas en [{Path(reading['draft']).with_suffix('.second-reading.json').name}]({Path(reading['draft']).with_suffix('.second-reading.json').name}). "
        f"Método: {cell(reading['method'])}",
        "",
        f"Resultado: {counts['corroborada']} corroboradas, {counts['discrepa']} discrepan y {counts['dudosa']} dudosas.",
    ]
    if stated:
        summary.append(f"El documento declara «{cell(stated['quote'])}»; el borrador tiene {drafted['alta']} altas y {drafted['supresión']} supresiones.")
    summary += ["", "**Discrepancias fuera de la tabla:**" if problems else "Sin discrepancias fuera de la tabla (operaciones faltantes, conteos ni transitorio).", *problems]
    summary += [
        "",
        "Qué cubre esto y qué no: la segunda lectura la hizo un modelo de lenguaje sobre imágenes de la misma copia oficial "
        "que leyó el monitor, por un camino distinto al analizador de HTML. Corrobora la transcripción; no es una conclusión "
        "jurídica, no certifica nada y no reemplaza la revisión de la persona, que marca «Correcto» y firma.",
        "",
    ]
    text = "\n".join(lines) + "\n"
    if not _SECTION.search(text):
        raise ValueError("The draft has no pending second-reading section")
    return _SECTION.sub(lambda _: "\n".join(summary) + "\n", text, count=1), counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("draft", type=Path)
    args = parser.parse_args()
    reading = json.loads(args.draft.with_suffix(".second-reading.json").read_text(encoding="utf-8"))
    text, counts = fill(args.draft.read_text(encoding="utf-8"), reading)
    args.draft.write_text(text, encoding="utf-8")
    print(counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
