"""Audit untitled SIDOF rows against edition headings in the public DOF index."""

from __future__ import annotations

import argparse
from datetime import date
import json

from arancel_mx.sources.dof_index import fetch_index_headings
from arancel_mx.sources.sidof import parse_notes
from scripts.watch_dof import _fetch_day_from_sidof


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("days", type=date.fromisoformat, nargs="+")
    args = parser.parse_args()
    incomplete = False
    for day in sorted(set(args.days)):
        untitled: dict[str, set[int]] = {}
        for note in parse_notes(_fetch_day_from_sidof(day)):
            if not note.title:
                untitled.setdefault(note.edition, set()).add(note.cod_nota)

        for edition, candidates in sorted(untitled.items()):
            evidence = fetch_index_headings(day, edition)
            confirmed = candidates & evidence.ids
            unresolved = candidates - confirmed
            incomplete |= bool(unresolved)
            print(json.dumps({
                "date": day.isoformat(), "edition": edition, "url": evidence.url,
                "sha256": evidence.sha256, "headings": sorted(confirmed),
                "unresolved": sorted(unresolved),
            }, sort_keys=True))
    return int(incomplete)


if __name__ == "__main__":
    raise SystemExit(main())
