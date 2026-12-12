"""Reviewed DOF amendments for the exact SNICE snapshots that predate them."""
from __future__ import annotations

from datetime import date
import hashlib
from importlib.resources import files
import json
from typing import Any, cast

from arancel_mx.parsers.nom_annex import NUMERAL_MEANING


def load_amendments() -> tuple[str, list[dict[str, Any]]]:
    raw = files("arancel_mx.sources").joinpath("dof_amendments.json").read_bytes()
    return hashlib.sha256(raw).hexdigest(), json.loads(raw)["amendments"]


def amendment_applies(amendment: dict[str, Any], as_of: date) -> bool:
    """A reviewed amendment stays active through its inclusive last day."""
    start = date.fromisoformat(amendment["effective_from"])
    end = amendment.get("effective_to")
    last = date.fromisoformat(end) if end is not None else None
    if last is not None and last < start:
        raise ValueError("DOF amendment ends before its effective date")
    return start <= as_of and (last is None or as_of <= last)


def amendment_role(amendment: dict[str, Any]) -> str:
    return f"amendment_{amendment['note']}"


def amend_nico(
    rows: list[dict[str, object]], amendment: dict[str, Any], source_id: str
) -> list[dict[str, object]]:
    """Apply the published changes only to the reviewed workbook revision."""
    by_code = {row["code"]: row for row in rows}
    for code in amendment["suppress"]:
        if code not in by_code:
            raise ValueError(f"NICO amendment expected to find {code} before suppression")
        del by_code[code]
    start = date.fromisoformat(amendment["effective_from"])
    published = date.fromisoformat(amendment["published_at"])
    for code, description in amendment["create"]:
        if code in by_code:
            raise ValueError(f"NICO amendment expected {code} to be absent before creation")
        template = next((row for row in rows if str(row["code"])[:8] == code[:8]), None)
        if template is None:
            raise ValueError(f"NICO amendment did not find the reviewed fraction for {code}")
        by_code[code] = {
            **template, "code": code, "description": description,
            "published_at": published, "classification_effective_from": start,
            "source_document_id": source_id,
        }
    return list(by_code.values())


def amend_nom(
    rows: list[dict[str, object]], amendment: dict[str, Any], source_id: str, as_of: date
) -> list[dict[str, object]]:
    """Retain unchanged scope on ellipses and apply explicit NOM updates only."""
    for removal in amendment.get("remove_fractions", []):
        numeral, fraction = removal
        rows = [row for row in rows if (row["numeral"], row["fraction8"]) != (numeral, fraction)]
    for item in amendment["requirements"]:
        if item.get("verified_as_of") and as_of < date.fromisoformat(item["verified_as_of"]):
            continue
        fraction = item["fraction8"]
        numeral = item["numeral"]
        existing = [row for row in rows if row["fraction8"] == fraction and row["numeral"] == numeral]
        nicos = {
            line["nico"]: line for row in existing
            for line in cast(list[dict[str, str]], row.get("nico", []))
        }
        if not item["carry_nicos"]:
            nicos.clear()
        nicos.update({line["nico"]: line for line in item["nico"]})
        replaced = {item["nom"], *item.get("replaces", [])}
        rows = [row for row in rows if row not in existing or row["nom"] not in replaced]
        rows.append({
            **{key: item[key] for key in ("fraction8", "numeral", "section", "nom", "scope", "annex_page")},
            "numeral_meaning": NUMERAL_MEANING[numeral],
            "nico": [nicos[key] for key in sorted(nicos)], "source_document_id": source_id,
        })
    return rows
