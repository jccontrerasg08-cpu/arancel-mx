#!/usr/bin/env python3
"""Build the data behind /maps: Mexico's merchandise trade by partner country and by state, plus world context.

Every figure is copied from an official publication, never estimated:

- Partner countries: INEGI, Balanza Comercial de Mercancías de México (BCMM), through the Secretaría de
  Economía's DataMéxico API (cube ``inegi_foreign_trade_country``). Annual exports (FOB, country of last known
  destination) and imports (country of origin), plus the year to date.
- Tariff chapters traded with each partner and each state's partners and chapters: Secretaría de Economía, customs
  records (pedimentos) through DataMéxico (cubes ``economy_foreign_trade_nat`` and ``economy_foreign_trade_ent``,
  chapter level, which keeps the most value; finer levels drop confidential lines).
- State exports: INEGI, Exportaciones por Entidad Federativa (ETEF), cube ``inegi_foreign_trade_state``.
- Every country's own merchandise trade: World Bank, World Development Indicators (WTO data),
  ``TX.VAL.MRCH.CD.WT`` and ``TM.VAL.MRCH.CD.WT``.

Standard library only. Values are millions of current US dollars, rounded to one decimal. Run:
    python3 scripts/build_trade_maps.py [--retrieved YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_WORLD = ROOT / "frontend" / "src" / "trade-maps-world.json"
OUT_STATES = ROOT / "frontend" / "src" / "trade-maps-states.json"

DATAMEXICO = "https://www.economia.gob.mx/apidatamexico/tesseract/data.jsonrecords"
WORLD_BANK = "https://api.worldbank.org/v2/country/all/indicator/{indicator}"
FIRST_YEAR = 2015
TOP = 5
EXPORTS, IMPORTS = 2, 1
# DataMéxico groupings that are not countries; they stay out of the country map but count in the totals.
MAX_RESPONSE_BYTES = 64 * 1024 * 1024  # largest cube reply today is well under 10 MiB

NOT_COUNTRIES = {"xxa", "xxb", "xxc", "xxd", "xxe", "xxf", "xxg", "xxh", "xxi", "xxx", "zzz", "unk", "oth"}


class ResponseTooLarge(ValueError):
    pass


def read_capped(response: object, limit: int = MAX_RESPONSE_BYTES) -> bytes:
    """Read at most ``limit`` bytes; refuse a larger body instead of buffering it."""
    body = response.read(limit + 1)  # type: ignore[attr-defined]
    if len(body) > limit:
        raise ResponseTooLarge(f"response body exceeds {limit} bytes")
    return body


def fetch_json(url: str, params: dict[str, str], *, attempts: int = 4) -> object:
    if not url.startswith("https://"):
        raise ValueError(f"only HTTPS sources are fetched: {url}")
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": "arancel-mx-build/1.0"})  # noqa: S310
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:  # noqa: S310 - HTTPS checked above
                return json.loads(read_capped(response))
        except ResponseTooLarge:
            raise
        except (OSError, ValueError):
            if attempt == attempts - 1:
                raise
            time.sleep(2 ** attempt * 3)
    raise AssertionError("unreachable")


def cube(name: str, drilldowns: str, **cuts: str) -> list[dict]:
    params = {"cube": name, "drilldowns": drilldowns, "measures": "Trade Value", "locale": "es", **cuts}
    payload = fetch_json(DATAMEXICO, params)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError(f"DataMéxico returned an unexpected payload for {name}")
    return payload["data"]


def millions(value: float) -> float:
    return round(value / 1_000_000, 1)


def top(pairs: dict[str, float], n: int = TOP) -> list[list]:
    ranked = sorted(((key, value) for key, value in pairs.items() if value > 0), key=lambda item: (-item[1], item[0]))
    return [[key, millions(value)] for key, value in ranked[:n]]


def latest_complete_year(monthly: list[dict]) -> tuple[int, str]:
    months = sorted({row["Month ID"] for row in monthly})
    last = months[-1]
    year, month = divmod(last, 100)
    return (year if month == 12 else year - 1), f"{year}-{month:02d}"


def build_partners() -> dict:
    monthly = cube("inegi_foreign_trade_country", "Month,Flow")
    last_full_year, last_month = latest_complete_year(monthly)
    years = list(range(FIRST_YEAR, last_full_year + 1))
    ytd_year, ytd_month = int(last_month[:4]), int(last_month[5:])

    annual = cube("inegi_foreign_trade_country", "Year,Country,Flow")
    values: dict[str, dict[int, dict[int, float]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    names: dict[str, str] = {}
    totals: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    for row in annual:
        year = row["Year"]
        if year < FIRST_YEAR or year > last_full_year:
            continue
        code = row["Country ID"]
        totals[year][row["Flow ID"]] += row["Trade Value"]
        if code in NOT_COUNTRIES:
            continue
        names[code] = row["Country"]
        values[code][row["Flow ID"]][year] += row["Trade Value"]

    # Year to date and the same months a year earlier, so the comparison is like for like.
    ytd: dict[str, dict[str, dict[int, float]]] = defaultdict(lambda: {"now": defaultdict(float), "before": defaultdict(float)})
    ytd_totals = {"now": defaultdict(float), "before": defaultdict(float)}
    for year, key in ((ytd_year, "now"), (ytd_year - 1, "before")):
        rows = cube("inegi_foreign_trade_country", "Month,Country,Flow", Year=str(year))
        for row in rows:
            if row["Month ID"] % 100 > ytd_month:
                continue
            ytd_totals[key][row["Flow ID"]] += row["Trade Value"]
            if row["Country ID"] in NOT_COUNTRIES:
                continue
            ytd[row["Country ID"]][key][row["Flow ID"]] += row["Trade Value"]

    chapters: dict[str, dict[int, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    for row in cube("economy_foreign_trade_nat", "Country,HS2 2 Digit,Flow", Year=str(last_full_year), **{"Product Level": "2"}):
        chapter = str(row["HS2 2 Digit ID"])[-2:].zfill(2)
        chapters[row["Country ID"]][row["Flow ID"]][chapter] = chapters[row["Country ID"]][row["Flow ID"]].get(chapter, 0) + row["Trade Value"]

    partners = []
    for code in sorted(values):
        series = values[code]
        exports = [millions(series[EXPORTS].get(year, 0.0)) for year in years]
        imports = [millions(series[IMPORTS].get(year, 0.0)) for year in years]
        if not any(exports) and not any(imports):
            continue
        partners.append({
            "iso3": code.upper(),
            "name": names[code],
            "exports": exports,
            "imports": imports,
            "ytd": {
                "exports": millions(ytd[code]["now"][EXPORTS]), "imports": millions(ytd[code]["now"][IMPORTS]),
                "exports_before": millions(ytd[code]["before"][EXPORTS]), "imports_before": millions(ytd[code]["before"][IMPORTS]),
            },
            "chapters": {"exports": top(chapters[code][EXPORTS]), "imports": top(chapters[code][IMPORTS])},
        })
    return {
        "years": years,
        "ytd_period": {"year": ytd_year, "through_month": ytd_month, "last_month": last_month},
        "mexico": {
            "exports": [millions(totals[year][EXPORTS]) for year in years],
            "imports": [millions(totals[year][IMPORTS]) for year in years],
            "ytd": {"exports": millions(ytd_totals["now"][EXPORTS]), "imports": millions(ytd_totals["now"][IMPORTS]),
                    "exports_before": millions(ytd_totals["before"][EXPORTS]), "imports_before": millions(ytd_totals["before"][IMPORTS])},
        },
        "partners": partners,
    }


def build_world() -> dict:
    """Each economy's latest published merchandise exports and imports (World Bank WDI, WTO source)."""
    result: dict[str, dict] = {}
    for indicator, key in (("TX.VAL.MRCH.CD.WT", "exports"), ("TM.VAL.MRCH.CD.WT", "imports")):
        payload = fetch_json(WORLD_BANK.format(indicator=indicator), {"format": "json", "per_page": "20000", "mrv": "5"})
        if not isinstance(payload, list) or len(payload) != 2:
            raise ValueError(f"World Bank returned an unexpected payload for {indicator}")
        meta, rows = payload
        for row in rows or []:
            code = row.get("countryiso3code") or ""
            if len(code) != 3 or row.get("value") is None:
                continue
            year = int(row["date"])
            entry = result.setdefault(code, {"iso3": code, "name": row["country"]["value"]})
            if year > entry.get(f"{key}_year", 0):
                entry[key] = millions(row["value"])
                entry[f"{key}_year"] = year
        result.setdefault("_meta", {})[key] = meta.get("lastupdated")
    meta = result.pop("_meta")
    # Aggregates (regions, income groups) use World Bank codes that are not ISO countries; the map keeps them out
    # by matching geometry ISO codes, and the World total is kept for shares.
    economies = sorted(result.values(), key=lambda item: item["iso3"])
    return {"last_updated": meta, "economies": economies}


def build_states(chapter_year: int) -> dict:
    quarterly = cube("inegi_foreign_trade_state", "State,Quarter")
    quarters = sorted({row["Quarter ID"] for row in quarterly})
    keep = [quarter for quarter in quarters if quarter // 10 >= FIRST_YEAR]
    etef: dict[int, dict[int, float]] = defaultdict(dict)
    for row in quarterly:
        etef[row["State ID"]][row["Quarter ID"]] = row["Trade Value"]

    se_totals: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    se_partners: dict[int, dict[int, dict[str, float]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    for row in cube("economy_foreign_trade_ent", "State,Country,Flow", Year=str(chapter_year), **{"Product Level": "2"}):
        state, flow = row["State ID"], row["Flow ID"]
        se_totals[state][flow] += row["Trade Value"]
        if row["Country ID"] not in NOT_COUNTRIES:
            se_partners[state][flow][row["Country ID"].upper()] += row["Trade Value"]
    se_chapters: dict[int, dict[int, dict[str, float]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    for row in cube("economy_foreign_trade_ent", "State,HS2 2 Digit,Flow", Year=str(chapter_year), **{"Product Level": "2"}):
        chapter = str(row["HS2 2 Digit ID"])[-2:].zfill(2)
        se_chapters[row["State ID"]][row["Flow ID"]][chapter] += row["Trade Value"]

    states = []
    for state_id in sorted(etef):
        states.append({
            "cve_ent": f"{state_id:02d}",
            "etef": [millions(etef[state_id].get(quarter, 0.0)) for quarter in keep],
            "customs": {
                "exports": millions(se_totals[state_id][EXPORTS]),
                "imports": millions(se_totals[state_id][IMPORTS]),
                "partners": {"exports": top(se_partners[state_id][EXPORTS]), "imports": top(se_partners[state_id][IMPORTS])},
                "chapters": {"exports": top(se_chapters[state_id][EXPORTS]), "imports": top(se_chapters[state_id][IMPORTS])},
            },
        })
    labels = [f"{quarter // 10}-T{quarter % 10}" for quarter in keep]
    return {"quarters": labels, "customs_year": chapter_year, "states": states}


SOURCES = {
    "partners": {
        "publisher": "INEGI",
        "dataset": "Balanza Comercial de Mercancías de México (BCMM)",
        "url": "https://www.inegi.org.mx/programas/comext/",
        "via": "https://www.economia.gob.mx/datamexico/",
        "note": "Exportaciones FOB por país del último destino conocido; importaciones por país de origen.",
    },
    "chapters": {
        "publisher": "Secretaría de Economía",
        "dataset": "Comercio exterior por pedimento (DataMéxico), nivel capítulo",
        "url": "https://www.economia.gob.mx/datamexico/",
        "note": "Registros aduaneros; los totales difieren ligeramente de la BCMM por confidencialidad y criterios de registro.",
    },
    "states": {
        "publisher": "INEGI",
        "dataset": "Exportaciones por Entidad Federativa (ETEF)",
        "url": "https://www.inegi.org.mx/temas/exportacionesef/",
        "note": "Excluye comercio y servicios y operaciones no vinculadas al RENEM; no suma la BCMM.",
    },
    "world": {
        "publisher": "Banco Mundial",
        "dataset": "World Development Indicators: TX.VAL.MRCH.CD.WT y TM.VAL.MRCH.CD.WT (datos de la OMC)",
        "url": "https://data.worldbank.org/indicator/TX.VAL.MRCH.CD.WT",
        "note": "Último año publicado de cada economía; puede no coincidir entre países.",
    },
}


def coverage(world_file: dict, states_file: dict) -> dict[str, str]:
    """The latest period each series reaches. Every value is YYYY, YYYY-MM or YYYY-Tn, so they compare as text.

    The World Bank series is compared per economy and flow in ``world_bank_advances``, since one country can catch
    up to a year another already has.
    """
    return {
        "INEGI partners, full year": str(world_file["years"][-1]),
        "INEGI partners, year to date": world_file["ytd_period"]["last_month"],
        "INEGI ETEF, quarter": states_file["quarters"][-1],
        "Economía customs records, full year": str(states_file["customs_year"]),
    }


def newer_periods(committed: dict[str, str], fresh: dict[str, str]) -> list[str]:
    return [f"{series}: {committed[series]} -> {fresh[series]}" for series in committed if fresh[series] > committed[series]]


def latest_full_year(month_ids: list[int]) -> int:
    """The last year whose December is published (month IDs look like 202512); later months are a partial year."""
    years = [month_id // 100 for month_id in month_ids if month_id % 100 == 12]
    if not years:
        raise ValueError("no complete year in the published months")
    return max(years)


def customs_full_year() -> int:
    """Economía's customs cube publishes on its own schedule, so the check reads its months rather than INEGI's year."""
    return latest_full_year([row["Month ID"] for row in cube("economy_foreign_trade_ent", "Month")])


def world_bank_advances(committed_world: dict, fresh_world: dict) -> list[str]:
    """Economy and flow pairs whose latest World Bank year moved forward, or that appear for the first time."""
    flows = ("exports", "imports")
    before = {(item["iso3"], flow): item.get(f"{flow}_year") for item in committed_world["economies"] for flow in flows}
    advances = []
    for item in fresh_world["economies"]:
        for flow in flows:
            year = item.get(f"{flow}_year")
            old = before.get((item["iso3"], flow))
            if year and (old or 0) < year:
                advances.append(f"World Bank {item['iso3']} {flow}: {old or 'none'} -> {year}")
    return advances


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--retrieved", default=dt.date.today().isoformat())
    parser.add_argument("--check", action="store_true",
                        help="download and compare periods with the committed files; write nothing; exit 1 if a source is newer")
    args = parser.parse_args()
    partners = build_partners()
    world = build_world()
    # Customs records come from Economía on their own schedule, so their year is read from that cube, not INEGI's.
    states = build_states(customs_full_year())
    unit = "millones de dólares corrientes"
    world_file = {
        "retrieved": args.retrieved, "unit": unit,
        "sources": {key: SOURCES[key] for key in ("partners", "chapters", "world")},
        **partners, "world": world,
    }
    states_file = {
        "retrieved": args.retrieved, "unit": unit,
        "sources": {key: SOURCES[key] for key in ("states", "chapters")},
        **states,
    }
    if args.check:
        committed_world = json.loads(OUT_WORLD.read_text(encoding="utf-8"))
        committed = coverage(committed_world, json.loads(OUT_STATES.read_text(encoding="utf-8")))
        fresh = coverage(world_file, states_file)
        for series, period in committed.items():
            print(f"{series}: committed {period}, published {fresh[series]}")
        advances = world_bank_advances(committed_world["world"], world)
        print(f"World Bank: {len(advances)} economy and flow periods are newer than the committed ones")
        newer = newer_periods(committed, fresh) + advances
        if newer:
            print("New official data is published; run `npm run build:trade-maps` and open a PR:\n  " + "\n  ".join(newer))
            return 1
        print("The /maps data covers every published period.")
        return 0
    OUT_WORLD.write_text(json.dumps(world_file, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    OUT_STATES.write_text(json.dumps(states_file, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(partners['partners'])} partners {partners['years'][0]}-{partners['years'][-1]}, "
          f"YTD through {partners['ytd_period']['last_month']}; {len(world['economies'])} World Bank economies; "
          f"{len(states['states'])} states, {len(states['quarters'])} quarters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
