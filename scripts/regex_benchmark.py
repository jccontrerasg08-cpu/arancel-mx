#!/usr/bin/env python3
"""Measure the DOF regular expressions before and after normalization.

For each family (fraction, NICO, date) it compares the previous pattern with
the one in ``arancel_mx.domain.patterns`` on the cases in
``tests/fixtures/regex_cases.json`` and prints hits, false positives and misses.
With ``--corpus`` it also counts matches in dof-diff-lab captures
(``AAAA-MM-DD.jsonl.gz``) and lists every match only one version finds.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Sequence
from datetime import date
import gzip
import json
from pathlib import Path
import re
import sys
import unicodedata

from arancel_mx.domain.patterns import DATE, FRACTION, fraction_codes, nico_codes

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "tests" / "fixtures" / "regex_cases.json"
_MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()

# Patterns in the repository before this change, kept here only to measure them.
OLD_FRACTION = re.compile(r"\b(\d{4})\.(\d{2})\.(\d{2})\b")
OLD_DATE = r"(\d{1,2}) de ([a-z]+) de(?:l)? (\d{4})"


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().split())


def _dates(pattern: str) -> Callable[[str], list[str]]:
    def find(text: str) -> list[str]:
        found = []
        for day, month, year in re.findall(pattern, _normalize(text)):
            if month in _MONTHS:
                found.append(date(int(year), 1 + _MONTHS.index(month), 1 if day == "primero" else int(day)).isoformat())
        return found
    return find


FAMILIES: dict[str, tuple[Callable[[str], list[str]], Callable[[str], list[str]]]] = {
    "fraction": (lambda t: ["".join(m) for m in OLD_FRACTION.findall(t)], fraction_codes),
    # Before, no pattern read a NICO from DOF text.
    "nico": (lambda t: [], nico_codes),
    "date": (_dates(OLD_DATE), _dates(DATE)),
}


def score(cases: list[dict[str, object]]) -> dict[str, dict[str, Counter[str]]]:
    result: dict[str, dict[str, Counter[str]]] = {}
    for family, (old, new) in FAMILIES.items():
        result[family] = {}
        for label, find in (("antes", old), ("después", new)):
            total: Counter[str] = Counter()
            for case in cases:
                if case["family"] != family:
                    continue
                expected, found = Counter(case["expected"]), Counter(find(str(case["text"])))  # type: ignore[arg-type]
                total["casos"] += 1
                total["aciertos"] += sum((expected & found).values())
                total["falsos_positivos"] += sum((found - expected).values())
                total["faltantes"] += sum((expected - found).values())
                total["casos_correctos"] += int(expected == found)
            result[family][label] = total
    return result


def corpus(paths: Sequence[Path]) -> None:
    seen: set[str] = set()
    counts: Counter[str] = Counter()
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for line in handle:
                note = json.loads(line)
                if note["code"] in seen or not note.get("text"):
                    continue
                seen.add(note["code"])
                text = " ".join(note["text"].split())
                old = {m.start() for m in OLD_FRACTION.finditer(text)}
                new = {m.start(): m for m in FRACTION.finditer(text)}
                counts["fracciones_antes"] += len(old)
                counts["fracciones_después"] += len(new)
                counts["nico_después"] += sum(1 for m in new.values() if m.group(4))
                for start in sorted(old ^ set(new)):
                    side = "solo antes" if start in old else "solo después"
                    print(f"  {side} {note['code']}: …{text[max(0, start - 30):start + 22]}…")
                normalized = _normalize(note["text"])
                for label, pattern in (("fechas_antes", OLD_DATE), ("fechas_después", DATE)):
                    counts[label] += len(re.findall(r"entra(?:ra)? en vigor el " + pattern, normalized))
    print(f"notas: {len(seen)}")
    for key, value in counts.items():
        print(f"{key}: {value}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--corpus", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
    print("| Familia | Versión | Casos | Correctos | Aciertos | Falsos positivos | Faltantes |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for family, versions in score(cases).items():
        for label, t in versions.items():
            print(f"| {family} | {label} | {t['casos']} | {t['casos_correctos']} | {t['aciertos']} | "
                  f"{t['falsos_positivos']} | {t['faltantes']} |")
    if args.corpus:
        corpus(args.corpus)
    return 0


if __name__ == "__main__":
    sys.exit(main())
