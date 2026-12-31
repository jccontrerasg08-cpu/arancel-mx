"""Write the canasta básica import-duty exemption as a layer apart from the general rate.

The decree of 2023-01-06 (DOF note 5676565) exempts from import duty the fractions its article Primero lists, for
a limited time; later decrees add fractions to that list, remove others and extend the term. This reads those
notes from dof-diff-lab's capture, with the line ranges a person read in ``decree_tariff_comparison.ARTICLES``, and
writes ``frontend/src/basket-exemptions.json``: for each fraction still on the list on ``--as-of``, the note and line
that list it, the fingerprint of the captured text and the end of the term with the line it comes from.

The general IGI/IGE rate of the release is not changed. A row whose rate is not a plain «Ex.» is marked
"por confirmar"; a row with a limitation (ACOTACIÓN column) keeps its text, because it narrows the goods covered.

A new decree that changes the list goes into ``ARTICLES`` first; ``python -m scripts.basket_decree_ranges --note N
--date AAAA-MM-DD`` proposes its line ranges and term lines for the person who checks them in the official text.

    python -m scripts.build_basket_exemptions --as-of 2026-12-26
    python -m scripts.build_basket_exemptions --as-of 2026-12-26 --captures 2023-01-06.jsonl.gz ...
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

from scripts.decree_review_draft import download_day
from scripts.decree_tariff_comparison import ARTICLES, Row, compare, load_notes

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend/src/basket-exemptions.json"
BASKET = tuple(a for a in ARTICLES if a.get("layer") == "canasta" or a.get("removes_from") == "canasta")
# End of the term: transitorio Primero of 5676565 as reformed by 5809121 (artículo Tercero, in force since its
# publication on 2026-12-28). Checked against the captured line on every build, so a different text stops the build
# instead of publishing a wrong date.
UNTIL = {"note": "5809121", "line": 234, "date": "2027-12-31",
         "quote": "estará vigente hasta el 31 de diciembre de 2027"}


# DOF day of each note, where dof-diff-lab files its capture.
NOTE_DAYS = {"5676565": "2023-01-06", "5689268": "2023-05-18", "5693309": "2023-06-23", "5746532": "2024-12-31",
             "5777651": "2025-12-31", "5809121": "2026-12-28"}


def _download(articles: Sequence[dict[str, object]]) -> dict[str, dict[str, Any]]:
    wanted = {str(a["note"]) for a in articles} | {UNTIL["note"]}
    notes: dict[str, dict[str, Any]] = {}
    for day in sorted({NOTE_DAYS[code] for code in wanted}):
        for row in download_day(date.fromisoformat(day)) or []:
            if str(row.get("code")) in wanted and str(row["code"]) not in notes:
                if hashlib.sha256(row["text"].encode()).hexdigest() != row["text_sha256"]:
                    raise ValueError(f"text_sha256 does not match note {row['code']}")
                notes[str(row["code"])] = row
    missing = wanted - set(notes)
    if missing:
        raise ValueError(f"Missing captures for notes: {sorted(missing)}")
    return notes


def _check_until(notes: dict[str, dict[str, Any]]) -> dict[str, str]:
    note = notes[UNTIL["note"]]
    line = note["text"].split("\n")[UNTIL["line"] - 1]
    if UNTIL["quote"] not in line:
        raise ValueError(f"line {UNTIL['line']} of note {UNTIL['note']} no longer states the end of the term")
    return {"date": UNTIL["date"], "note": UNTIL["note"], "line": str(UNTIL["line"]), "quote": UNTIL["quote"],
            "textSha256": note["text_sha256"], "url": str(note.get("url", ""))}


def build(notes: dict[str, dict[str, Any]], as_of: date) -> dict[str, Any]:
    until = _check_until(notes)
    by_fraction = _list_on(notes, as_of, until)
    # A change already published but not yet in force (an addition or removal with a later start) is written with
    # its date, so the page shows the right list on that day without waiting for the next build.
    for start in sorted({str(a["start"]) for a in BASKET if str(a["start"]) > as_of.isoformat()}):
        later = _list_on(notes, date.fromisoformat(start), until)
        for code, item in later.items():
            if code not in by_fraction:
                by_fraction[code] = {**item, "from": start}
        for code, item in by_fraction.items():
            if code not in later and "removedFrom" not in item and item.get("from", "") < start:
                item["removedFrom"] = start
    return {
        "source": "dof-diff-lab texto-AAAA-MM (captura independiente del DOF)",
        "certified": False,
        "asOf": as_of.isoformat(),
        "decree": "5676565",
        "until": until,
        "byFraction": dict(sorted(by_fraction.items())),
    }


def _list_on(notes: dict[str, dict[str, Any]], as_of: date, until: dict[str, str]) -> dict[str, dict[str, Any]]:
    _, results = compare(notes, {}, as_of, BASKET)
    by_fraction: dict[str, dict[str, Any]] = {}
    for key in ("canasta: exención vigente que la tasa general no refleja", "canasta: la tasa publicada ya coincide",
                "canasta: revisión"):
        for entry in results.get(key, []):
            article = entry["latest"]["article"]  # type: ignore[index]
            row: Row = entry["latest"]["row"]  # type: ignore[index]
            note = notes[str(article["note"])]  # type: ignore[index]
            qualifier = row.problem.removeprefix("acotación: «").removesuffix("»") if row.problem.startswith("acotación") else ""
            if as_of.isoformat() > until["date"]:
                status = "vencida"
            elif row.problem and not qualifier or (row.igi, row.ige) != ("Ex.", "Ex."):
                status = "por confirmar"
            else:
                status = "vigente"
            by_fraction[str(entry["code"])] = {
                "status": status, "igi": row.igi, "ige": row.ige, "qualifier": qualifier,
                "note": str(article["note"]), "published": note["publication_date"],  # type: ignore[index]
                "article": str(article["article"]), "line": row.line,  # type: ignore[index]
                "textSha256": note["text_sha256"], "url": str(note.get("url", "")),
            }
    return by_fraction


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--captures", type=Path, nargs="*", help="Local AAAA-MM-DD.jsonl.gz captures (default: download)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    notes = load_notes(args.captures, BASKET + ({"note": UNTIL["note"]},)) if args.captures else _download(BASKET)
    result = build(notes, args.as_of)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for item in result["byFraction"].values():
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    print(f"{len(result['byFraction'])} fractions on the list on {args.as_of}: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
