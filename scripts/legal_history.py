"""Release-scoped index of documented instruments, separate from current rates."""
from collections import defaultdict
from importlib.resources import files
import json
from typing import Any


def history_files(tag: str) -> dict[str, bytes]:
    cutoff = tag.removeprefix("data-")[:10].replace(".", "-")
    root = files("arancel_mx.sources")
    registry = json.loads(root.joinpath("legal_instruments.json").read_bytes())
    amendments = json.loads(root.joinpath("dof_amendments.json").read_bytes())
    chapters: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for law in registry["instruments"]:
        if law["dof_date"] > cutoff:
            continue
        info = {k: law[k] for k in ("id", "dof_date", "entry_into_force", "validity_end", "source_url")}
        for code, igi, ige in law["rows"]:
            chapters[code[:2]][code].append({**info, "igi": igi, "ige": ige, "kind": "rate"})
    for pending in registry["unmodeled"]:
        if pending["dof_date"] > cutoff:
            continue
        for code in pending["codes"]:
            chapters[code[:2]][code].append({
                "id": pending["id"], "kind": "unmodeled", "dof_date": pending["dof_date"],
                "source_url": pending["source_url"],
            })
    for amendment in amendments["amendments"]:
        if amendment["published_at"] > cutoff:
            continue
        if amendment["baseline_kind"] != "nico":
            continue
        for kind, codes in (("create", [row[0] for row in amendment["create"]]),
                            ("suppress", amendment["suppress"])):
            for code in codes:
                chapters[code[:2]][code[:8]].append({
                    "kind": kind, "nico": code, "id": str(amendment["note"]),
                    "dof_date": amendment["published_at"], "source_url": amendment["url"],
                    "entry_into_force": amendment["effective_from"],
                })
    return {
        f"history/{chapter}.json": json.dumps(
            {"tag": tag, "registry": registry["version"], "rows": rows},
            ensure_ascii=False, separators=(",", ":"), sort_keys=True,
        ).encode() for chapter, rows in chapters.items()
    }
