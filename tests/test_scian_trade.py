"""Joining HS6 trade with INEGI's TIGIE-SCIAN table never splits or invents a class."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_scian_trade", ROOT / "scripts/build_scian_trade.py")
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

CROSSWALK = {
    "classes": {"111110": "Cultivo de soya", "334110": "Computadoras", "334220": "Equipo de comunicación"},
    "mappings": {
        "1201900100": "111110",
        "8471300100": "334110",
        "8471300200": "334110",
        "85171301": "334220",
        "8517620100": "334110",
        "8517620200": "334220",
    },
}


def row(hs6_id: int, flow: int, value: float) -> dict:
    return {"HS6 ID": hs6_id, "Flow ID": flow, "Trade Value": value}


def test_assigns_only_subheadings_with_one_class_and_reports_the_rest() -> None:
    rows = [
        row(16847130, 2, 5_000_000),   # 8471.30: both codes are 334110
        row(16851713, 2, 2_000_000),   # 8517.13: one code, 334220
        row(16851762, 2, 3_000_000),   # 8517.62: two classes -> ambiguous
        row(16899999, 2, 1_000_000),   # not in the table -> unmatched
        row(2120190, 1, 4_000_000),    # 1201.90 import
    ]
    result = module.aggregate(rows, CROSSWALK)
    exports = result["exports"]
    assert exports["coverage"] == {"total": 11.0, "assigned": 7.0, "ambiguous": 3.0, "unmatched": 1.0}
    assert exports["classes"] == [["334110", "Computadoras", 5.0, 1], ["334220", "Equipo de comunicación", 2.0, 1]]
    assert result["imports"]["classes"] == [["111110", "Cultivo de soya", 4.0, 1]]


def test_published_snapshot_is_consistent() -> None:
    data = json.loads((ROOT / "frontend/src/scian-trade.json").read_text(encoding="utf-8"))
    assert data["sources"]["classes"]["scian_version"] == "2023"
    for flow in ("exports", "imports"):
        coverage = data["flows"][flow]["coverage"]
        parts = coverage["assigned"] + coverage["ambiguous"] + coverage["unmatched"]
        assert abs(parts - coverage["total"]) <= 0.3
        classes = data["flows"][flow]["classes"]
        assert classes == sorted(classes, key=lambda item: (-item[2], item[0]))
        assert sum(item[2] for item in classes) <= coverage["assigned"] + 0.1


def test_latest_complete_year_needs_all_twelve_months() -> None:
    months = [202400 + m for m in range(1, 13)] + [202500 + m for m in range(1, 13)] + [202601, 202602]
    assert module.latest_complete_year(months) == 2025
    assert module.latest_complete_year([202601, 202602]) is None
