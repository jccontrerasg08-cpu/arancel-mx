"""Link trade-measure notes of the DOF to the tariff fractions they cite: countervailing duties (antidumping, reviews,
sunset reviews, safeguards), estimated prices, quotas, import or export permits and regulations, amendments to the
NOM annex (2.4.1) of the SE foreign-trade rules, treaty commission decisions, decrees amending the TIGIE, changes to
the NICO, amendments to Annex 10 of the RGCE (sector importer register) and PROSEC decrees.

Discovery comes from the independent daily capture dof-diff-lab publishes (``texto-AAAA-MM/AAAA-MM-DD.jsonl.gz``):
each note's title, official URL, ``text_sha256`` and the tariff items its body cites. This writes
``frontend/src/trade-measures.json`` for the record page, which shows each note next to the fractions it cites,
apart from the general IGI/IGE rate and marked as not certified.

It never copies a duty amount: no figure here was checked against the official copy, so the page shows the link to
the DOF and the fingerprint of the capture, not the duty. It does not decide whether a duty is in force, nor which
goods or origins of a fraction it covers: the resolution itself says that.

    python -m scripts.build_trade_measures --start 2026-09-01 --end 2026-12-24
    python -m scripts.build_trade_measures --end 2027-01-04   # from 2020-01-01, where dof-diff-lab's history starts

The weekly workflow rebuilds from 2020-01-01, so the days dof-diff-lab's history job recovers, and a day it captured
late, are picked up on the next run. A day with no capture yet answers 404 and is skipped.
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import re
from typing import Any, Callable, Iterable
import unicodedata

from scripts.decree_review_draft import download_day

ROOT = Path(__file__).resolve().parents[1]
HISTORY_START = date(2020, 1, 1)
OUT = ROOT / "frontend/src/trade-measures.json"
_REMEDY = re.compile(r"antidumping|dumping|cuotas? compensatorias?|subvenci|salvaguarda")
# Other measures, read from the title alone. Order matters: the first match names the kind.
_OTHER = (
    ("estimated_price", "precios estimados", re.compile(r"precios? estimados?")),
    ("quota", "cupo", re.compile(r"\bcupos?\b|arancel-cupo")),
    ("permit", "permiso o regulación", re.compile(
        r"permiso previo|aviso automatico|sujetas? a regulacion|cuya (?:importacion|exportacion)|certificado laboral")),
    ("prosec", "decreto PROSEC", re.compile(r"programas? de promocion sectorial|\bprosec\b")),
    ("treaty", "decisión de comisión de tratado", re.compile(
        r"comision (?:administradora|de libre comercio)|tratado de libre comercio|acuerdo de (?:complementacion|alcance parcial)")),
    ("tigie_amendment", "decreto que modifica la TIGIE", re.compile(r"modifica la tarifa de la ley de los impuestos generales")),
    ("nico", "cambio de NICO", re.compile(r"numeros de identificacion comercial|\bnico\b")),
)
# The partner of a treaty, read from "... entre X y Y": the side that is not Mexico.
_PARTNER = re.compile(r"entre (.+?) y (.+?)(?:\.|,|$)")
_MEXICO = re.compile(r"estados unidos mexicanos", re.I)
_ORIGIN = re.compile(r"originari[oa]s? de (?:la |el |los |las )?(.+?)(?:, independientemente|\.$|$)", re.I)


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()


# The agency a permit or regulation comes from, read from the title. The first match wins.
_AGENCY = (
    ("SADER", re.compile(r"agricultura|sader|senasica")),
    ("Salud", re.compile(r"secretaria de salud|cofepris")),
    ("SEMARNAT", re.compile(r"medio ambiente|semarnat")),
    ("Energía", re.compile(r"secretaria de energia|sener\b")),
    ("Defensa", re.compile(r"defensa nacional|sedena")),
    ("STPS", re.compile(r"trabajo y prevision social|certificado laboral")),
    ("SE", re.compile(r"secretaria de economia")),
)


# Amendments to the SE foreign-trade rules all share one title; the annex their text names says what they change.
_SE_RULES = re.compile(r"reglas y criterios de caracter general en materia de comercio exterior")
_ANNEX = re.compile(r"Anexo (2\.4\.1|2\.2\.\d+)\b")


def _partner(title: str) -> str:
    match = _PARTNER.search(" ".join(title.split()))
    if not match:
        return ""
    sides = [side.strip() for side in match.groups() if not _MEXICO.search(side)]
    return re.sub(r"^(?:la|el|los|las) ", "", sides[0]) if len(sides) == 1 else ""


# SAT's foreign-trade rules (RGCE) list in the title the annexes each amendment changes; Annex 10 is the sector
# importer register (padrón de importadores de sectores específicos).
_RGCE = re.compile(r"reglas generales de comercio exterior")
_RGCE_ANNEXES = re.compile(r"anexos? ((?:\d+(?:, | y )?)+)")


def classify(title: str, text: str = "") -> dict[str, str] | None:
    """Kind, procedure, stage and origin read from the title; None when the note is not a trade measure.

    The text is read only for amendments to the SE foreign-trade rules, to name the annex they change."""
    folded = _fold(title)
    if _RGCE.search(folded):
        listed = _RGCE_ANNEXES.search(folded)
        if listed and "10" in re.findall(r"\d+", listed.group(1)):
            return {"kind": "sector_register", "procedure": "modificación del Anexo 10 de las RGCE", "stage": "", "origin": ""}
        return None
    if _SE_RULES.search(folded):
        annexes = sorted(set(_ANNEX.findall(text)))
        if "2.4.1" in annexes:
            return {"kind": "nom", "procedure": "modificación del Anexo 2.4.1", "stage": "", "origin": ""}
        if annexes:
            return {"kind": "permit", "procedure": "modificación del Anexo " + " y ".join(annexes), "stage": "", "origin": ""}
        return None
    if not _REMEDY.search(folded):
        kind = next(((kind, label) for kind, label, pattern in _OTHER if pattern.search(folded)), None)
        if kind is None:
            return None
        agency = next((name for name, pattern in _AGENCY if pattern.search(folded)), None)
        procedure = f"regulación de {agency}" if kind[0] == "permit" and agency else kind[1]
        return {"kind": kind[0], "procedure": procedure, "stage": "", "origin": _partner(title) if kind[0] == "treaty" else ""}
    if folded.startswith("aviso"):
        procedure = "aviso"
    elif "examen de vigencia" in folded:
        procedure = "examen de vigencia"
    elif "revision" in folded:
        procedure = "revisión"
    elif "salvaguarda" in folded:
        procedure = "salvaguarda"
    elif "subvenci" in folded:
        procedure = "investigación antisubvenciones"
    else:
        procedure = "investigación antidumping"
    stage = next((label for word, label in (("inicio", "inicio"), ("preliminar", "preliminar"), ("final", "final")) if word in folded), "")
    origin = _ORIGIN.search(" ".join(title.split()))
    return {"kind": "countervailing_duty", "procedure": procedure, "stage": stage,
            "origin": origin.group(1).strip() if origin else ""}


def measures(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    found = []
    for row in rows:
        title = " ".join(str(row.get("title", "")).split())
        kind = classify(title, str(row.get("text", "")))
        fractions = sorted({item.replace(".", "") for item in row.get("tariff_items") or [] if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", item)})
        if kind is None or not fractions:
            continue
        found.append({
            "note": str(row.get("code")), "published": str(row.get("publication_date")), "title": title,
            "url": str(row.get("url", "")), "textSha256": str(row.get("text_sha256", "")), **kind, "fractions": fractions,
        })
    return found


def build(start: date, end: date, load_day: Callable[[date], list[dict[str, Any]] | None] = download_day) -> dict[str, Any]:
    days, first, found = 0, None, []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        rows = load_day(day)
        if rows is None:
            continue
        days += 1
        first = first or day
        found += measures(rows)
    found.sort(key=lambda m: (m["published"], m["note"]))
    by_fraction: dict[str, list[int]] = {}
    for index, measure in enumerate(found):
        for fraction in measure["fractions"]:
            by_fraction.setdefault(fraction, []).append(index)
    return {
        "source": "dof-diff-lab texto-AAAA-MM (captura independiente del DOF)",
        "period": {"start": (first or start).isoformat(), "end": end.isoformat(), "daysWithCapture": days},
        "certified": False,
        "measures": found,
        "byFraction": dict(sorted(by_fraction.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", type=date.fromisoformat, default=HISTORY_START,
                        help="First day to look for a capture (default: 2020-01-01)")
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    result = build(args.start, args.end)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(result['measures'])} measures, {len(result['byFraction'])} fractions, {result['period']['daysWithCapture']} days")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
