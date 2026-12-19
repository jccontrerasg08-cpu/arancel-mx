"""Inventory the public glossary and, given an official capture, report its differences.

The glossary shown at /glossary (frontend/src/glossary-data.js) was recovered from a versioned public bundle and
attributes every definition to ANAM; it was last consulted on 2026-08-19. This script never edits it. It writes:

- an inventory (per-category counts, duplicates, empty definitions, definitions that cite a dated or legal
  instrument and therefore age with that instrument), and
- with ``--official``, a comparison against a dated capture of the official glossary: terms only in the local
  copy, terms only in the official capture, and terms whose normalized definition differs.

The official capture is a JSON file written by whoever consulted the source::

    {"source_url": "https://www.anam.gob.mx/glosario-anam/", "retrieved_at": "YYYY-MM-DD",
     "sha256_of_page": "<hex of the HTML consulted>", "entries": [{"term": "...", "definition": "..."}]}

A difference is evidence to review, not an instruction: a person must confirm it against the official page before
any definition changes, and historical definitions may be kept on purpose.

Usage::

    python scripts/audit_glossary.py                       # inventory as JSON on stdout
    python scripts/audit_glossary.py --format markdown     # inventory as Markdown
    python scripts/audit_glossary.py --official capture.json --format markdown
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY = ROOT / "frontend/src/glossary-data.js"
CONSULTED_AT = "2026-08-19"
SOURCE_URL = "https://www.anam.gob.mx/glosario-anam/"

# Phrases that tie a definition to a specific instrument or date: such definitions need re-checking whenever the
# instrument is amended, so the inventory lists them separately.
_LEGAL_REFERENCE = re.compile(
    r"Diario Oficial|\bDOF\b|\bLey\b|Reglamento|Reglas? Generales?|\bRGCE\b|decreto|acuerdo|\b(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
_ARRAY = re.compile(r"GLOSSARY_ENTRIES\s*=\s*Object\.freeze\((\[.*\])\);?\s*$", re.DOTALL)


def load_local(path: Path = GLOSSARY) -> list[dict[str, str]]:
    match = _ARRAY.search(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path} does not contain a GLOSSARY_ENTRIES array")
    entries = json.loads(match.group(1))
    for entry in entries:
        if not {"category", "term", "definition"} <= set(entry):
            raise ValueError(f"malformed glossary entry: {entry!r}")
    return entries


def normalize(text: str) -> str:
    """Case, accent, punctuation and whitespace-insensitive form used to compare definitions."""

    decomposed = unicodedata.normalize("NFD", text)
    plain = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()


def inventory(entries: list[dict[str, str]]) -> dict[str, Any]:
    terms = Counter(normalize(entry["term"]) for entry in entries)
    return {
        "source": {"attribution": "ANAM", "url": SOURCE_URL, "consulted_at": CONSULTED_AT},
        "total": len(entries),
        "by_category": dict(sorted(Counter(entry["category"] for entry in entries).items())),
        "duplicate_terms": sorted(term for term, count in terms.items() if count > 1),
        "empty_definitions": [entry["term"] for entry in entries if not entry["definition"].strip()],
        "cites_instrument_or_date": [
            entry["term"] for entry in entries if _LEGAL_REFERENCE.search(entry["definition"])
        ],
        # The recovered bundle carries one attribution for the whole glossary, not one source per entry.
        "per_entry_source": False,
    }


def compare(entries: list[dict[str, str]], official: dict[str, Any]) -> dict[str, Any]:
    for key in ("source_url", "retrieved_at", "entries"):
        if key not in official:
            raise ValueError(f"official capture lacks {key!r}")
    local = {normalize(entry["term"]): entry for entry in entries}
    remote = {normalize(entry["term"]): entry for entry in official["entries"]}
    changed = [
        {"term": local[key]["term"], "local": local[key]["definition"], "official": remote[key]["definition"]}
        for key in sorted(local.keys() & remote.keys())
        if normalize(local[key]["definition"]) != normalize(remote[key]["definition"])
    ]
    return {
        "official": {key: official.get(key) for key in ("source_url", "retrieved_at", "sha256_of_page")},
        "only_local": sorted(local[key]["term"] for key in local.keys() - remote.keys()),
        "only_official": sorted(remote[key]["term"] for key in remote.keys() - local.keys()),
        "definition_changed": changed,
        "unchanged": len(local.keys() & remote.keys()) - len(changed),
    }


def markdown(report: dict[str, Any]) -> str:
    inv = report["inventory"]
    lines = [
        "# Inventario del glosario",
        "",
        f"- Atribución: {inv['source']['attribution']} ({inv['source']['url']})",
        f"- Última consulta registrada: {inv['source']['consulted_at']}",
        f"- Entradas: {inv['total']} ({', '.join(f'{k}: {v}' for k, v in inv['by_category'].items())})",
        f"- Términos duplicados: {len(inv['duplicate_terms'])}",
        f"- Definiciones vacías: {len(inv['empty_definitions'])}",
        f"- Fuente por entrada: {'sí' if inv['per_entry_source'] else 'no (una atribución para todo el glosario)'}",
        f"- Definiciones que citan un instrumento o una fecha: {len(inv['cites_instrument_or_date'])}",
        "",
    ]
    lines += [f"  - {term}" for term in inv["cites_instrument_or_date"]]
    comparison = report.get("comparison")
    if comparison is None:
        lines += ["", "Sin captura oficial: no se comparó contra la fuente vigente."]
    else:
        official = comparison["official"]
        lines += [
            "",
            f"## Comparación con la captura oficial del {official['retrieved_at']}",
            "",
            f"- Sin cambios: {comparison['unchanged']}",
            f"- Solo en la copia local: {len(comparison['only_local'])}",
            f"- Solo en la captura oficial: {len(comparison['only_official'])}",
            f"- Definición distinta: {len(comparison['definition_changed'])}",
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--official", type=Path, help="JSON capture of the official glossary")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    entries = load_local()
    report: dict[str, Any] = {"inventory": inventory(entries)}
    if args.official:
        report["comparison"] = compare(entries, json.loads(args.official.read_text(encoding="utf-8")))
    sys.stdout.write(markdown(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
