#!/usr/bin/env python3
"""Build Mexico's merchandise trade by SCIAN 2023 class for /trade-analytics.

Two official sources, joined without estimates:

- Trade: Secretaría de Economía, DataMéxico cube ``economy_foreign_trade_nat`` (BCMM), annual value by
  HS6 subheading and flow, for the latest complete year.
- Classes: INEGI's TIGIE-SCIAN correlation table (2025 update, SCIAN 2023), packaged as
  ``src/arancel_mx/sources/scian_2025.json``.

An HS6 subheading is assigned to a SCIAN class only when every TIGIE code under it maps to that one class.
Subheadings whose codes map to several classes are counted as ``ambiguous`` and never split; subheadings
absent from INEGI's table are ``unmatched``. Values are millions of current US dollars, rounded to one decimal.
Run:
    python3 scripts/build_scian_trade.py [--year 2025] [--retrieved YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_trade_maps import DATAMEXICO, fetch_json  # noqa: E402

CROSSWALK = ROOT / "src/arancel_mx/sources/scian_2025.json"
OUTPUT = ROOT / "frontend/src/scian-trade.json"
CUBE = "economy_foreign_trade_nat"
FLOWS = {1: "imports", 2: "exports"}
TOP = 15


def hs6_classes(mappings: dict[str, str]) -> dict[str, set[str]]:
    classes: dict[str, set[str]] = defaultdict(set)
    for code, scian in mappings.items():
        classes[code[:6]].add(scian)
    return classes


def hs6_code(row: dict) -> str:
    # DataMéxico prefixes the subheading with its section number: 1010129 is HS 0101.29.
    return str(row["HS6 ID"])[-6:].zfill(6)


def millions(value: float) -> float:
    return round(value / 1_000_000, 1)


def aggregate(rows: list[dict], crosswalk: dict) -> dict:
    by_hs6 = hs6_classes(crosswalk["mappings"])
    names = crosswalk["classes"]
    result: dict[str, dict] = {}
    for flow_id, flow in FLOWS.items():
        totals = {"total": 0.0, "assigned": 0.0, "ambiguous": 0.0, "unmatched": 0.0}
        values: dict[str, float] = defaultdict(float)
        subheadings: dict[str, int] = defaultdict(int)
        for row in rows:
            if row["Flow ID"] != flow_id:
                continue
            value = float(row["Trade Value"])
            totals["total"] += value
            classes = by_hs6.get(hs6_code(row))
            if not classes:
                totals["unmatched"] += value
            elif len(classes) > 1:
                totals["ambiguous"] += value
            else:
                (scian,) = classes
                totals["assigned"] += value
                values[scian] += value
                subheadings[scian] += 1
        ranked = sorted(values.items(), key=lambda item: (-item[1], item[0]))[:TOP]
        result[flow] = {
            "coverage": {key: millions(value) for key, value in totals.items()},
            "classes": [[code, names.get(code, ""), millions(value), subheadings[code]] for code, value in ranked],
        }
    return result


def build(year: int, retrieved: str) -> dict:
    crosswalk = json.loads(CROSSWALK.read_text(encoding="utf-8"))
    payload = fetch_json(DATAMEXICO, {
        "cube": CUBE, "drilldowns": "HS6,Flow", "measures": "Trade Value", "Year": str(year), "locale": "es",
    })
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list) or not payload["data"]:
        raise ValueError(f"DataMéxico returned no HS6 rows for {year}")
    return {
        "retrieved": retrieved,
        "year": year,
        "unit": "millones de dólares corrientes",
        "sources": {
            "trade": {
                "publisher": "Secretaría de Economía",
                "dataset": "Comercio exterior (BCMM) por subpartida HS6, DataMéxico",
                "url": "https://www.economia.gob.mx/datamexico/",
            },
            "classes": {
                "publisher": "INEGI",
                "dataset": crosswalk["source"]["title"],
                "url": crosswalk["source"]["url"],
                "scian_version": crosswalk["source"]["scian_version"],
            },
        },
        "method": "assigned_only_when_every_tigie_code_in_the_hs6_maps_to_one_class",
        "flows": aggregate(payload["data"], crosswalk),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--year", type=int, default=dt.date.today().year - 1)
    parser.add_argument("--retrieved", default=dt.date.today().isoformat())
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    data = build(args.year, args.retrieved)
    args.output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    exports = data["flows"]["exports"]["coverage"]
    print(f"Wrote {args.output}: {args.year} exports {exports['total']} M USD, assigned {exports['assigned']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
