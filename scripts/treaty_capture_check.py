"""Check each row of the T-MEC sample against dof-diff-lab's independent capture of the decree.

The decree (DOF 05-09-2022, note 5663487) works by exception: an originating good is exempt under article 1 unless
its fraction is listed in article 4 or article 5. So a row is checked by one plain fact, read from the capture with no
model in between: in which of those two lists does the fraction appear, and on which line of the text.

For every row of the sample table the script fills «Captura independiente (dof-diff-lab)»:

* ``coincide: …`` when the lists the capture puts the fraction in are the ones the row's «Artículo» names, and every
  line where the capture finds it is cited in the row's «Ubicación en el texto»;
* ``difiere: …`` otherwise, saying what the capture shows.

The capture's ``text`` must hash to ``text_sha256`` and to the hash the sample cites, or nothing is written.
``scripts/review_signoff.py`` then lets a row through without a note only when it ``coincide`` and its «Estado» is not
``dudosa`` or ``discrepa``. Nothing here decides a rate or certifies a row.

    python -m scripts.treaty_capture_check docs/research/treaty-preferences/tmec-muestra.md
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
from pathlib import Path
import re
import sys
from typing import Any

from scripts.decree_review_draft import download_capture

NOTE = 5663487
PUBLISHED = date(2022, 9, 5)
SHA256 = "caf5d95fae2879047caeebc965b753d26302127e80acc05b87f7b704eb09e0ad"
COLUMN = "Captura independiente (dof-diff-lab)"
PERSON = "Correcto (persona)"
FRACTION = re.compile(r"\d{4}\.\d{2}\.\d{2}")
HEADING = re.compile(r"ART[IÍ]CULO (\d+)\.")


def list_lines(text: str) -> dict[str, dict[int, list[int]]]:
    """For each fraction listed in articles 4 and 5: the article and the 1-based lines where it appears."""
    found: dict[str, dict[int, list[int]]] = {}
    article = None
    for number, line in enumerate(text.split("\n"), 1):
        heading = HEADING.match(line.strip())
        if heading:
            article = int(heading.group(1))
        elif line.strip().upper() == "TRANSITORIOS":
            article = None
        elif article in (4, 5) and FRACTION.fullmatch(line.strip()):
            found.setdefault(line.strip(), {}).setdefault(article, []).append(number)
    return found


def verdict(fraction: str, articles_cell: str, location_cell: str, lists: dict[str, dict[int, list[int]]]) -> str:
    in_text = lists.get(fraction, {})
    claimed = {int(n) for n in re.findall(r"\d+", articles_cell)} & {4, 5}
    cited = {int(n) for n in re.findall(r"renglón (\d+)", location_cell)}
    shown = "; ".join(f"art. {a}, renglón {', '.join(map(str, lines))}" for a, lines in sorted(in_text.items()))
    if set(in_text) != claimed:
        where = f"la lista en {shown}" if in_text else "no la lista en los arts. 4 ni 5"
        return f"difiere: la captura {where}; la fila dice art. {articles_cell}"
    uncited = sorted(n for lines in in_text.values() for n in lines if n not in cited)
    if uncited:
        return f"difiere: la captura la lista en {shown}; la fila no cita el renglón {', '.join(map(str, uncited))}"
    return f"coincide: {shown}" if in_text else "coincide: no está en las listas de los arts. 4 y 5"


def fill(document: str, capture_text: str) -> str:
    """The sample with the capture column filled (added before «Correcto (persona)» if missing)."""
    lists = list_lines(capture_text)
    out: list[str] = []
    header: list[str] | None = None
    for line in document.split("\n"):
        if not line.startswith("|"):
            header = None
            out.append(line)
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            if "Artículo" in header and PERSON in header and COLUMN not in header:
                cells.insert(header.index(PERSON), COLUMN)
                header = cells
        elif "Artículo" in header and len(cells) in (len(header), len(header) - 1):
            if set("".join(cells)) <= set("-: "):
                cells = ["---"] * len(header)
            else:
                if len(cells) < len(header):
                    cells.insert(header.index(COLUMN), "")
                at = header.index
                cells[at(COLUMN)] = verdict(cells[0], cells[at("Artículo")], cells[at("Ubicación en el texto")], lists)
        out.append("| " + " | ".join(cells) + " |" if header and "Artículo" in header else line)
    return "\n".join(out)


def checked_text(row: dict[str, Any] | None) -> str:
    if row is None:
        raise ValueError(f"dof-diff-lab has no capture of note {NOTE} for {PUBLISHED}")
    text = str(row["text"])
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if digest != row.get("text_sha256") or digest != SHA256:
        raise ValueError(f"Capture of note {NOTE} hashes to {digest}, not the cited {SHA256}")
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("document", type=Path)
    args = parser.parse_args(argv)
    text = checked_text(download_capture(NOTE, PUBLISHED))
    args.document.write_text(fill(args.document.read_text(encoding="utf-8"), text), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
