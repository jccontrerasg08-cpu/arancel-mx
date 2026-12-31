#!/usr/bin/env python3
"""Compare the rates of the 2022-2026 Tarifa decrees with a published release.

Reads the official text of each decree from dof-diff-lab captures
(``AAAA-MM-DD.jsonl.gz``: ``code``, ``text``, ``text_sha256``), takes the
rows of the articles listed in ``ARTICLES`` (line ranges and validity read by a
person from the same text) and, for each fraction, compares the last
modification still in force on ``--as-of`` with ``igi_text``/``ige_text`` of the
published ``arancel_mx.csv``. Nothing is changed: it prints a Markdown report.
Anything it cannot decide is labelled "revisión".
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Sequence
import csv
from dataclasses import dataclass
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

_FRACTION = re.compile(r"^(\d{4})\.(\d{2})\.(\d{2})$")
_HEADING = re.compile(r"^\d{2}\.\d{2}$|^\d{4}\.\d{2}$|^(?:Cap[ií]tulo|Secci[oó]n|CÓDIGO)\b|^[IVX]+\. |^TRANSITORIOS?$",
                      re.IGNORECASE)
_FILLER = re.compile(r"^[.…\-–—\s]*$")  # ".........", "--": layout, not a cell
_RATE = re.compile(r"^(?:Ex\.|Prohibida|\d{1,3}(?:\.\d+)?%?)$")

# state: "vigente" (in force on the cut date), "vencido" (ended or repealed),
# "por confirmar" (its end depends on text not captured) or "quita" (removes
# fractions from an earlier list). Lines are 1-based lines of ``text``.
ARTICLES: tuple[dict[str, object], ...] = (
    {"note": "5671926", "article": "Segundo", "lines": (86, 656), "start": "2022-12-12", "state": "vencido",
     "basis": "derogado por el transitorio Segundo de 5698661 (L2002) desde el 2023-08-16"},
    {"note": "5671926", "article": "Tercero", "lines": (657, 1122), "start": "2024-10-01", "state": "vencido",
     "basis": "derogado por el transitorio Segundo de 5698661 (L2002)"},
    {"note": "5671926", "article": "Cuarto", "lines": (1123, 1158), "start": "2022-12-12", "state": "vencido",
     "basis": "transitorio CUARTO (L21595): hasta el 30 de septiembre de 2024"},
    {"note": "5671926", "article": "Quinto", "lines": (1159, 1180), "start": "2022-12-12", "state": "por confirmar",
     "basis": "transitorio QUINTO (L21596): hasta el instrumento que declare terminada la contingencia por COVID-19"},
    {"note": "5677205", "article": "Único", "lines": (12, 29), "start": "2023-01-17", "state": "vencido",
     "basis": "transitorio ÚNICO (L30): hasta el 30 de junio de 2023; abrogado por 5693309"},
    {"note": "5676565", "article": "Primero (canasta básica)", "lines": (24, 673), "start": "2023-01-07",
     "state": "vigente", "layer": "canasta", "basis": "transitorio Primero, reformado por 5712635 (L12), 5746532 (L286), 5777651 (L228) y 5809121 (L234): hasta el 31 de diciembre de 2027"},
    {"note": "5689268", "article": "Único, I (adiciona a la canasta básica)", "lines": (15, 28), "start": "2023-05-18",
     "state": "vigente", "layer": "canasta", "basis": "sigue la vigencia del decreto 5676565"},
    {"note": "5689268", "article": "Único, II (quita de la canasta básica)", "lines": (29, 66), "start": "2023-05-18",
     "state": "quita", "removes_from": "canasta", "basis": "L29: «Se eliminan las siguientes fracciones arancelarias»"},
    {"note": "5693309", "article": "Primero (quita de la canasta básica)", "lines": (16, 16), "start": "2023-06-24",
     "state": "quita", "removes_from": "canasta", "codes": ("10059004",),
     "basis": "L16: «Se elimina la fracción arancelaria 1005.90.04»"},
    {"note": "5693309", "article": "Segundo", "lines": (17, 32), "start": "2023-06-24", "state": "vencido",
     "basis": "transitorio Primero (L33): hasta el 31 de diciembre de 2023"},
    {"note": "5698661", "article": "Único", "lines": (26, 1999), "start": "2023-08-16", "state": "vencido",
     "basis": "transitorio Primero (L2000): hasta el 31 de julio de 2025; abrogado por 5724207 (L2752)"},
    {"note": "5724207", "article": "Único", "lines": (21, 2750), "start": "2024-04-23", "state": "vencido",
     "basis": "transitorio Primero (L2751): dos años desde el 2024-04-23"},
    {"note": "5725965", "article": "Primero (quita de 5724207)", "lines": (17, 17), "start": "2024-05-09",
     "state": "quita", "removes_from": "5724207", "codes": ("76011002", "76012002"),
     "basis": "L17: «Se suprimen … las fracciones arancelarias 7601.10.02 y 7601.20.02»"},
    {"note": "5725965", "article": "Segundo", "lines": (18, 31), "start": "2024-05-09", "state": "vigente",
     "basis": "sin plazo; transitorio Único (L34)"},
    {"note": "5746532", "article": "Primero, I (adiciona a la canasta básica)", "lines": (24, 119),
     "start": "2025-01-01", "state": "vigente", "layer": "canasta", "basis": "sigue la vigencia del decreto 5676565"},
    {"note": "5746532", "article": "Primero, II (quita de la canasta básica)", "lines": (120, 283),
     "start": "2025-01-01", "state": "quita", "removes_from": "canasta",
     "basis": "L120: «Se eliminan las siguientes fracciones arancelarias»"},
    {"note": "5772497", "article": "Único", "lines": (16, 64), "start": "2025-11-11", "state": "vigente",
     "basis": "sin plazo; transitorio Único (L66)"},
    {"note": "5777651", "article": "Primero (quita de la canasta básica)", "lines": (30, 226),
     "start": "2026-01-01", "state": "quita", "removes_from": "canasta",
     "basis": "L30; en vigor el 1 de enero de 2026 según el transitorio Primero (L231)"},
    {"note": "5809121", "article": "Primero, I (adiciona a la canasta básica)", "lines": (29, 51),
     "start": "2027-01-01", "state": "vigente", "layer": "canasta",
     "basis": "sigue la vigencia del decreto 5676565; en vigor el 1 de enero de 2027 según el transitorio Primero (L237)"},
    {"note": "5809121", "article": "Primero, II (quita de la canasta básica)", "lines": (52, 108),
     "start": "2027-01-01", "state": "quita", "removes_from": "canasta",
     "basis": "L52: «Se eliminan las siguientes fracciones arancelarias»; en vigor el 1 de enero de 2027 (transitorio Primero, L237)"},
    {"note": "5745788", "article": "Primero", "lines": (24, 808), "start": "2024-12-20", "state": "vencido",
     "basis": "L24: «temporalmente, hasta el 23 de abril de 2026»"},
    {"note": "5777376", "article": "Único (reforma a la ley)", "lines": (8, 7334), "start": "2026-01-01",
     "state": "vigente", "basis": "transitorio Primero (L7335): en vigor el primero de enero de 2026; sin plazo"},
    {"note": "5763398", "article": "Único (reforma a la ley)", "lines": (8, 127), "start": "2026-01-17",
     "state": "vigente", "basis": "transitorio Único (L128): a los 180 días de su publicación; sin plazo"},
    {"note": "5785818", "article": "Primero", "lines": (19, 952), "start": "2026-04-24", "state": "vigente",
     "basis": "sin plazo; transitorio Único (L1018)"},
    {"note": "5800977", "article": "Único", "lines": (24, 38), "start": "2026-10-14", "state": "vigente",
     "basis": "transitorio ÚNICO (L39): cinco años desde el 2026-10-14"},
)
# Articles of these decrees that change other instruments (IMMEX, PROSEC, frontera,
# Chetumal, vehículos usados), descriptions or arancel-cupo are not rate changes
# to the general Tarifa and are not read: 5671926 Primero and Sexto to Décimo
# Quinto, 5724097, 5783297, 5745788 Segundo and Tercero, 5785818 Segundo,
# 5676565 Segundo, 5712635, 5746532/5777651 Segundo-Tercero and 5809121 Segundo-Tercero (they only extend
# the canasta básica or change its facilities list). The canasta básica is a
# separate layer: a temporary exemption, compared apart from the general rate.


@dataclass(frozen=True)
class Row:
    code: str
    igi: str
    ige: str
    line: int
    problem: str  # empty when the row has one plain IGI and IGE


def read_rows(text: str, first: int, last: int) -> list[Row]:
    lines = text.split("\n")
    segment = lines[first - 1:last]
    # A table with an ACOTACIÓN column limits the rate to part of the fraction.
    limited = any(line.strip().upper().startswith("ACOTACI") for line in segment)
    rows = []
    starts = [i for i in range(first - 1, min(last, len(lines))) if _FRACTION.match(lines[i].strip())]
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else min(last, len(lines))
        block = []
        for line in lines[i + 1:end]:
            if _HEADING.match(line.strip()):
                break
            if not _FILLER.match(line):
                block.append(line.strip())
        pairs = [j for j in range(1, len(block) - 1) if _RATE.match(block[j]) and _RATE.match(block[j + 1])]
        code = lines[i].strip().replace(".", "")
        if not pairs:
            igi, ige = (block[-2], block[-1]) if len(block) >= 2 else ("", "")
            rows.append(Row(code, igi, ige, i + 1, "tasa no simple (por ejemplo «Ex» sin punto o arancel mixto)"))
            continue
        j = pairs[-1]
        trailing = block[j + 2:]
        problem = ""
        if trailing and limited:
            problem = f"acotación: «{trailing[0]}»"
        elif len(pairs) > 1 and pairs[-1] - pairs[0] > 1:
            problem = "más de un par de tasas en la fila"
        # Otherwise text after the rates is the description wrapping onto a later line.
        rows.append(Row(code, block[j], block[j + 1], i + 1, problem))
    return rows


def _same(decree: str, published: str) -> bool:
    return decree.rstrip("%") == published.strip().rstrip("%")


def compare(notes: dict[str, dict[str, str]], published: dict[str, tuple[str, str]], as_of: date,
            articles: Sequence[dict[str, object]] | None = None,
            ) -> tuple[list[dict[str, object]], dict[str, list[dict[str, object]]]]:
    events: dict[str, list[dict[str, object]]] = defaultdict(list)
    per_article = []
    removed: dict[tuple[str, str], list[str]] = defaultdict(list)  # (group, code) -> removal dates
    for article in ARTICLES if articles is None else articles:
        note = notes[str(article["note"])]
        first, last = article["lines"]  # type: ignore[misc]
        if article["state"] == "quita":
            codes = article.get("codes") or [r.code for r in read_rows(note["text"], first, last)]
            for code in codes:  # type: ignore[attr-defined]
                removed[(str(article["removes_from"]), code)].append(str(article["start"]))
            per_article.append({**article, "rows": len(codes)})  # type: ignore[arg-type]
            continue
        rows = read_rows(note["text"], first, last)
        per_article.append({**article, "rows": len(rows)})
        for row in rows:
            events[row.code].append({"article": article, "row": row})

    def alive(code: str, event: dict[str, object]) -> bool:
        article = event["article"]
        group = str(article.get("layer") or article["note"])  # type: ignore[attr-defined, index]
        start = str(article["start"])  # type: ignore[index]
        return not any(start < when <= as_of.isoformat() for when in removed.get((group, code), []))

    def in_force(event: dict[str, object]) -> bool:
        article = event["article"]
        return (article["state"] == "vigente"  # type: ignore[index]
                and date.fromisoformat(str(article["start"])) <= as_of)  # type: ignore[index]

    results: dict[str, list[dict[str, object]]] = defaultdict(list)
    for code, every in sorted(events.items()):
        every = [e for e in every if alive(code, e)]
        pub = published.get(code)
        exemptions = [e for e in every if e["article"].get("layer") == "canasta" and in_force(e)]  # type: ignore[attr-defined]
        if exemptions:
            latest = max(exemptions, key=lambda e: str(e["article"]["start"]))  # type: ignore[index]
            row: Row = latest["row"]  # type: ignore[assignment]
            entry = {"code": code, "latest": latest, "pub": pub, "events": exemptions}
            if row.problem:
                results["canasta: revisión"].append({**entry, "why": row.problem})
            elif pub and _same(row.igi, pub[0]) and _same(row.ige, pub[1]):
                results["canasta: la tasa publicada ya coincide"].append(entry)
            else:
                results["canasta: exención vigente que la tasa general no refleja"].append(entry)
        found = [e for e in every if not e["article"].get("layer")]  # type: ignore[attr-defined]
        if not found:
            continue
        current = [e for e in found if in_force(e)]
        doubtful = [e for e in found if e["article"]["state"] == "por confirmar"]  # type: ignore[index]
        if not current and not doubtful:
            results["sin modificación vigente"].append({"code": code, "events": found, "pub": pub})
            continue
        if doubtful and current:
            results["revisión"].append({"code": code, "events": found, "pub": pub,
                                        "why": "una modificación vigente y otra cuya vigencia está por confirmar"})
            continue
        latest = max(current or doubtful, key=lambda e: str(e["article"]["start"]))  # type: ignore[index]
        rival = [e for e in current or doubtful if e["article"]["start"] == latest["article"]["start"]  # type: ignore[index]
                 and (e["row"].igi, e["row"].ige) != (latest["row"].igi, latest["row"].ige)]  # type: ignore[attr-defined]
        row = latest["row"]  # type: ignore[assignment]
        entry = {"code": code, "latest": latest, "pub": pub, "events": found}
        if rival or row.problem:
            results["revisión"].append({**entry, "why": row.problem or "tasas distintas para la fracción en el mismo decreto"})
        elif pub is None:
            results["revisión"].append({**entry, "why": "la fracción no está en la release publicada"})
        elif _same(row.igi, pub[0]) and _same(row.ige, pub[1]):
            results["coincide" if not doubtful else "coincide (vigencia por confirmar)"].append(entry)
        else:
            results["difiere" if not doubtful else "difiere (vigencia por confirmar)"].append(entry)
    return per_article, results


def load_notes(paths: Sequence[Path],
               articles: Sequence[dict[str, object]] | None = None) -> dict[str, dict[str, str]]:
    wanted = {str(a["note"]) for a in (ARTICLES if articles is None else articles)}
    notes: dict[str, dict[str, str]] = {}
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for line in handle:
                note = json.loads(line)
                if note["code"] in wanted and note["code"] not in notes:
                    if hashlib.sha256(note["text"].encode()).hexdigest() != note["text_sha256"]:
                        raise ValueError(f"text_sha256 does not match note {note['code']}")
                    notes[note["code"]] = note
    missing = wanted - set(notes)
    if missing:
        raise ValueError(f"Missing captures for notes: {sorted(missing)}")
    return notes


def load_published(path: Path) -> dict[str, tuple[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["code"]: (r["igi_text"], r["ige_text"]) for r in csv.DictReader(handle)
                if r["is_current"] == "true" and len(r["code"]) == 8}


def _cite(event: dict[str, object], notes: dict[str, dict[str, str]]) -> str:
    article, row = event["article"], event["row"]
    note = notes[str(article["note"])]  # type: ignore[index]
    return (f"{article['note']} ({note['publication_date']}, {article['article']}, L{row.line}, "  # type: ignore[index, attr-defined]
            f"sha256 {note['text_sha256'][:12]}…): {row.igi} / {row.ige}")  # type: ignore[attr-defined]


def report(notes: dict[str, dict[str, str]], per_article: list[dict[str, object]],
           results: dict[str, list[dict[str, object]]], as_of: date, csv_sha: str) -> str:
    out = [f"Corte: {as_of.isoformat()}. Release comparada: `arancel_mx.csv` con sha256 `{csv_sha}`.", "",
           "## Artículos leídos", "",
           "| Nota | Fecha DOF | Artículo | Líneas | Filas | Estado al corte | Base |", "|---|---|---|---|---:|---|---|"]
    for a in per_article:
        n = notes[str(a["note"])]
        out.append(f"| {a['note']} | {n['publication_date']} | {a['article']} | {a['lines'][0]}–{a['lines'][1]} | "  # type: ignore[index]
                   f"{a['rows']} | {a['state']} | {a['basis']} |")
    out += ["", "Hash del texto de cada nota (`text_sha256`):", ""]
    out += [f"- {code}: `{notes[code]['text_sha256']}`" for code in sorted(notes)]
    out += ["", "## Resultado por fracción", "", "| Resultado | Fracciones |", "|---|---:|"]
    order = ["coincide", "difiere", "coincide (vigencia por confirmar)", "difiere (vigencia por confirmar)",
             "revisión", "sin modificación vigente", "canasta: la tasa publicada ya coincide",
             "canasta: exención vigente que la tasa general no refleja", "canasta: revisión"]
    out += [f"| {k} | {len(results.get(k, []))} |" for k in order]
    for key in ("difiere", "difiere (vigencia por confirmar)", "revisión", "sin modificación vigente",
                "canasta: exención vigente que la tasa general no refleja", "canasta: revisión"):
        items = results.get(key, [])
        if not items:
            continue
        out += ["", f"### {key[0].upper() + key[1:]} ({len(items)})", "",
                "| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |", "|---|---|---|---|"]
        for item in items:
            pub = item.get("pub")
            pub_text = f"{pub[0]} / {pub[1]}" if pub else "no está"  # type: ignore[index]
            latest = item.get("latest") or max(item["events"], key=lambda e: str(e["article"]["start"]))  # type: ignore[index, call-overload]
            out.append(f"| {item['code']} | {pub_text} | {_cite(latest, notes)} | {item.get('why', '')} |")  # type: ignore[arg-type]
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, nargs="+", required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args(argv)
    notes = load_notes(args.captures)
    per_article, results = compare(notes, load_published(args.csv), args.as_of)
    csv_sha = hashlib.sha256(args.csv.read_bytes()).hexdigest()
    sys.stdout.write(report(notes, per_article, results, args.as_of, csv_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
