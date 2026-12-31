"""Propose the line ranges of a canasta básica decree for a person to check and copy into ``ARTICLES``.

A decree that changes the canasta básica list (the exemption of DOF note 5676565) adds and removes fractions in
numbered parts («I. Se adicionan…», «II. Se eliminan…») and may move the end of the term. This reads the note from
dof-diff-lab's capture (``text_sha256`` checked) and prints, for each part that has a table, the article it belongs
to, its lines, its fractions, and every line that states an end of term or an entry into force.

It only proposes. Which list a part changes, from when, and whether it goes into ``ARTICLES`` and
``build_basket_exemptions.UNTIL`` is read by a person in the official text.

    python -m scripts.basket_decree_ranges --note 5809121 --date 2026-12-28
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import re
from typing import Any

from scripts.decree_review_draft import download_capture
from scripts.decree_tariff_comparison import read_rows

_ARTICLE = re.compile(r"^Art[íi]culo\s+\w+", re.I)
_PART = re.compile(r"\bSe\s+(adicionan?|eliminan?|suprimen?)\b", re.I)
_END = re.compile(r"^TRANSITORIOS?\b", re.I)
_TERM = re.compile(r"vigente hasta|entra(?:rá|n)? en vigor|entrarán en vigor", re.I)


def propose(text: str) -> dict[str, list[dict[str, Any]]]:
    lines = text.split("\n")
    marks = [i for i, line in enumerate(lines, 1) if _ARTICLE.match(line.strip()) or _END.match(line.strip())
             or (_PART.search(line) and i < len(lines) and lines[i].strip().upper().startswith("CÓDIGO"))]
    parts, article = [], ""
    for n, first in enumerate(marks):
        line = lines[first - 1].strip()
        if _ARTICLE.match(line):
            article = line
        last = (marks[n + 1] - 1) if n + 1 < len(marks) else len(lines)
        rows = read_rows(text, first, last)
        if rows and _PART.search(line):
            parts.append({"article": article[:160], "heading": line[:160], "lines": (first, last),
                          "action": "quita" if re.search(r"elimin|suprim", line, re.I) else "adiciona",
                          "codes": [row.code for row in rows]})
    terms = [{"line": i, "text": line.strip()[:240]} for i, line in enumerate(lines, 1) if _TERM.search(line)]
    return {"parts": parts, "terms": terms}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--note", type=int, required=True)
    parser.add_argument("--date", type=date.fromisoformat, required=True, help="DOF publication day (AAAA-MM-DD)")
    args = parser.parse_args()
    capture = download_capture(args.note, args.date)
    if capture is None:
        raise SystemExit(f"dof-diff-lab has no capture of note {args.note} on {args.date}")
    if hashlib.sha256(capture["text"].encode()).hexdigest() != capture["text_sha256"]:
        raise SystemExit(f"text_sha256 does not match note {args.note}")
    result = propose(capture["text"])
    print(f"Nota {args.note} ({args.date}), text_sha256 {capture['text_sha256']}. Propuesta para revisión, no es fuente.")
    for part in result["parts"]:
        first, last = part["lines"]
        heading = "" if part["heading"] == part["article"] else f"\n  {part['heading']}"
        print(f"\n{part['article']}{heading}\n  L{first}-{last}: {part['action']} {len(part['codes'])}: "
              + ", ".join(part["codes"]))
    print("\nLíneas con vigencia o entrada en vigor:")
    for term in result["terms"]:
        print(f"  L{term['line']}: {term['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
