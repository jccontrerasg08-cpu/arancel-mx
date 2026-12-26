"""Two-tap sign-off for legal review documents: what blocks a merge, and how the signature is written.

A review document is a decree draft (``docs/research/decrees/*.md``) or the phase 02 pre-filled list
(``docs/research/legal-review-prefill.md``). Merging its PR is the reviewer's signature.

* ``blockers(text)`` lists what must be resolved before that merge: a second reading still pending, or a row the
  second reading marked "discrepa" or "dudosa" (or did not read), or that differs from dof-diff-lab's independent
  capture, whose «Correcto (persona)» cell has no note. Where a table has the capture column, a row that matches it
  passes unless its own «Estado» says "dudosa" or "discrepa".
  A document whose rows are all corroborated has no blockers, so it can be merged without editing anything.
* ``sign(text, by=..., on=..., pr=...)`` fills the «Revisor» and «Fecha» line with the GitHub user who merged
  and the merge date, taken from the merge event. It never runs before a merge and never decides anything.

Neither function certifies a row: a language model's second reading is never legal authority here.

    python -m scripts.review_signoff check FILE...      # exit 1 and list blockers
    python -m scripts.review_signoff sign FILE --by USER --on YYYY-MM-DD --pr N
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import sys

PLACEHOLDER = "**Revisor:** ____________________  **Fecha:** __________"
PENDING = re.compile(r"^## Segunda lectura \(IA\)\s*\n\s*Pendiente\.", re.MULTILINE)
STATUS_COLUMNS = ("Estado", "Segunda lectura (IA)")
PERSON_COLUMN = "Correcto (persona)"
CAPTURE_COLUMN = "Captura independiente (dof-diff-lab)"
STATUSES = ("corroborada", "discrepa", "dudosa")


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _status(cell: str) -> str:
    """«corroborada: «…»» and «corroborada» both read as corroborada; anything else is unread."""
    word = cell.split(":", 1)[0].strip().lower()
    return word if word in STATUSES else "sin segunda lectura"


def blockers(text: str) -> list[str]:
    """What keeps this document from being signed by merging it as it is."""
    if PENDING.search(text):
        return ["la segunda lectura sigue pendiente"]
    found: list[str] = []
    header: list[str] | None = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = _cells(line)
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if PERSON_COLUMN not in header or len(cells) != len(header):
            continue
        note = cells[header.index(PERSON_COLUMN)].replace("☐", "").replace("☑", "").strip()
        status_at = next((header.index(name) for name in STATUS_COLUMNS if name in header), None)
        status = _status(cells[status_at]) if status_at is not None else None
        if CAPTURE_COLUMN in header:
            # Independent capture: a row that differs blocks; «no encontrada» is reported, not blocking. A row its own
            # reading marked «dudosa» or «discrepa» still blocks: matching the capture does not settle that doubt.
            if note:
                continue
            if cells[header.index(CAPTURE_COLUMN)].startswith("difiere"):
                found.append(f"fila {cells[0]}: difiere de la captura independiente y sin nota en «{PERSON_COLUMN}»")
            elif status in ("dudosa", "discrepa"):
                found.append(f"fila {cells[0]}: {status} y sin nota en «{PERSON_COLUMN}»")
            continue
        if status is None:
            continue
        if status != "corroborada" and not note:
            found.append(f"fila {cells[0]}: {status} y sin nota en «{PERSON_COLUMN}»")
    return found


def sign(text: str, *, by: str, on: date, pr: int) -> str:
    """Write who merged and when into the signature line. Refuses a document already signed."""
    if text.count(PLACEHOLDER) != 1:
        raise ValueError("The document has no blank signature line (already signed, or not a review document)")
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", by):
        raise ValueError(f"Not a GitHub user name: {by!r}")
    line = f"**Revisor:** @{by} (fusionó el PR #{pr})  **Fecha:** {on.isoformat()}"
    return text.replace(PLACEHOLDER, line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="list what blocks signing each document by merging it")
    check.add_argument("files", nargs="*", type=Path)
    signing = commands.add_parser("sign", help="fill the signature line from the merge event")
    signing.add_argument("file", type=Path)
    signing.add_argument("--by", required=True)
    signing.add_argument("--on", required=True, type=date.fromisoformat)
    signing.add_argument("--pr", required=True, type=int)
    args = parser.parse_args(argv)
    if args.command == "sign":
        args.file.write_text(sign(args.file.read_text(encoding="utf-8"), by=args.by, on=args.on, pr=args.pr), encoding="utf-8")
        return 0
    failed = False
    for path in args.files:
        if not path.exists():
            continue  # deleted by the PR
        for problem in blockers(path.read_text(encoding="utf-8")):
            failed = True
            print(f"{path}: {problem}")
    if failed:
        print("Antes de fusionar (firmar): anota en «Correcto (persona)» lo que dice el documento oficial en cada fila marcada.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
