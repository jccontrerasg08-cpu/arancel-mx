"""Read-only discovery. A changed page is evidence to inspect, never a tariff."""
from __future__ import annotations

from datetime import date, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from arancel_mx.sources.dof_index import fetch_index_headings
from arancel_mx.sources.http import build_official_session, fetch_official_document
from arancel_mx.sources.registry import load_source_registry
from arancel_mx.sources.sidof import is_tariff_relevant
from scripts.decree_review_draft import download_day
from scripts.dof_review import dashboard, investigate
from scripts.watch_dof import MEXICO_CITY, _fetch_day_from_sidof, watch


REGISTERED_PAGES = ("diputados_ligie", "ligie", "nico", "national_notes")


def official_pages(year: int) -> dict[str, str]:
    # The loader rejects a canonical page whose host is outside the entry's allowlist.
    registry = load_source_registry()
    pages = {k: registry[k].canonical_page for k in REGISTERED_PAGES}
    pages["sat_rgce"] = f"https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce{year}.html"
    pages["economia"] = "https://www.snice.gob.mx/cs/avi/snice/home.html"
    pages["immex"] = "https://www.snice.gob.mx/cs/avi/snice/progfom.immex.normatividad.html"
    return pages


def scan(previous: dict, now: datetime, full: bool) -> dict:
    from datetime import date

    retries = [date.fromisoformat(day) for day in previous.get("retry", [])]
    # An untitled SIDOF note is usually a section heading. The official pipeline confirms that against the
    # public DOF index with the same function; a confirmed heading no longer counts as unclassified.
    report = watch(_fetch_day_from_sidof, today=now.date(), days=3, client=None,
                   retry_days=retries[:3], verify_index=fetch_index_headings)
    # Failed attempts go to the back, so a persistent outage cannot starve later dates. Only unreadable SIDOF
    # dates are retried: an unreachable DOF index leaves discovery incomplete (a warning), not failed.
    pending = [d.isoformat() for d in retries[3:] if d.isoformat() not in report["days_checked"]]
    sidof_failures = [f for f in report["failures"] if f.get("source", "SIDOF") == "SIDOF"]
    report["retry"] = list(dict.fromkeys(pending + [f["date"] for f in sidof_failures]))
    report["sources"] = dict(previous.get("sources", {}))
    report["changed"] = []
    report["unavailable"] = []
    session = build_official_session()
    for key, url in official_pages(now.year).items():
        prior = report["sources"].get(key)
        if not full and prior and key not in previous.get("unavailable", []):
            continue
        try:
            page = fetch_official_document(session, url, (urlparse(url).netloc,),
                                           ("text/html",), timeout_s=15, max_bytes=8_000_000)
            digest = hashlib.sha256(page.content).hexdigest()
            if prior and prior["sha256"] != digest:
                report["changed"].append(key)
            report["sources"][key] = {"url": url, "sha256": digest, "checked": now.isoformat()}
        except (OSError, ValueError, RuntimeError):
            report["unavailable"].append(key)
    return report


def body_citations(days: list[str], load_day: Callable[[date], list[dict] | None] = download_day) -> dict:
    """Notes whose body cites tariff items but whose title the SIDOF filter does not flag, read from the independent
    capture dof-diff-lab publishes per day (``texto-AAAA-MM``). A day without a capture yet is listed, not guessed.

    Between 2 Sep and 24 Dec 2026 that capture found 31 notes citing tariff items; 15 of them (antidumping
    resolutions, export regulations, the price-guarantee annex) had titles the filter does not flag. They are evidence
    for a person to read, never candidates on their own."""
    notes, missing = [], []
    for day in sorted(set(days)):
        rows = load_day(date.fromisoformat(day))
        if rows is None:
            missing.append(day)
            continue
        notes += [
            {"date": day, "code": str(row.get("code")), "title": " ".join(str(row.get("title", "")).split())[:300],
             "url": str(row.get("url", "")), "tariff_items": list(row.get("tariff_items") or [])[:20],
             "text_sha256": str(row.get("text_sha256", ""))}
            for row in rows
            if row.get("tariff_items") and not is_tariff_relevant(str(row.get("title", "")))
        ]
    return {"cited_in_body": notes, "capture_missing_days": missing}


def sidof_fallback(failures: list[dict], load_day: Callable[[date], list[dict] | None] = download_day) -> dict:
    """When SIDOF cannot be read for a day, list that day's tariff notes from dof-diff-lab's independent capture.

    A note counts when its title passes the SIDOF filter or its body cites tariff items. This is evidence that tells
    a person what was published while SIDOF was down; it opens no issue and writes no review draft, because a draft
    is built only from the official document and its SHA-256. The day stays in the retry list."""
    days = sorted({item["date"] for item in failures if item.get("source", "SIDOF") == "SIDOF" and "date" in item})
    notes, missing = [], []
    for day in days:
        rows = load_day(date.fromisoformat(day))
        if rows is None:
            missing.append(day)
            continue
        notes += [
            {"date": day, "code": str(row.get("code")), "title": " ".join(str(row.get("title", "")).split())[:300],
             "url": str(row.get("url", "")), "tariff_items": list(row.get("tariff_items") or [])[:20],
             "text_sha256": str(row.get("text_sha256", ""))}
            for row in rows
            if is_tariff_relevant(str(row.get("title", ""))) or row.get("tariff_items")
        ]
    return {"sidof_fallback": notes, "sidof_fallback_missing_days": missing}


def format_summary(report: dict, now: datetime) -> str:
    unresolved = report.get("unclassified_untitled_notes", [])
    status = report.get("status", "unknown")
    return (
        f"DOF · {now.isoformat()} · descubrimiento {status} · "
        f"{len(unresolved)} notas sin título sin evidencia de índice · "
        f"{len(report['candidates'])} candidatos · "
        f"{len(report.get('cited_in_body', []))} notas que citan fracciones sin título arancelario · "
        f"{len(report.get('sidof_fallback', []))} notas de respaldo para días sin SIDOF · "
        f"cambios {report['changed']} · "
        f"sin respuesta {report['unavailable']} · fechas pendientes {report['retry']}"
    )


def _cell(value: object) -> str:
    return " ".join(str(value).split()).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def citations_table(report: dict) -> str:
    """Markdown list for the job summary; untrusted capture text is escaped for a table cell."""
    rows = report.get("cited_in_body", [])
    lines = ["", "### Notas que citan fracciones sin título arancelario (captura de dof-diff-lab)", ""]
    if not rows:
        lines.append("Ninguna en los días revisados.")
    else:
        lines += ["| Fecha | Nota | Título | Fracciones citadas |", "|---|---|---|---|"]
        lines += [
            f"| {r['date']} | [{_cell(r['code'])}]({_cell(r['url'])}) | {_cell(r['title'][:160])} | {_cell(', '.join(r['tariff_items'][:6]))} |"
            for r in rows
        ]
    if report.get("capture_missing_days"):
        lines += ["", f"Sin captura todavía: {', '.join(report['capture_missing_days'])}."]
    fallback = report.get("sidof_fallback", [])
    if fallback or report.get("sidof_fallback_missing_days"):
        lines += ["", "### Respaldo para días que SIDOF no respondió (captura de dof-diff-lab)", "",
                  "Evidencia para leer, no fuente oficial: el día sigue en reintento y no se abre issue ni borrador.", ""]
        if fallback:
            lines += ["| Fecha | Nota | Título | Fracciones citadas |", "|---|---|---|---|"]
            lines += [
                f"| {r['date']} | [{_cell(r['code'])}]({_cell(r['url'])}) | {_cell(r['title'][:160])} | {_cell(', '.join(r['tariff_items'][:6]))} |"
                for r in fallback
            ]
        else:
            lines.append("Ninguna nota arancelaria en la captura de esos días.")
        if report.get("sidof_fallback_missing_days"):
            lines += ["", f"Sin captura tampoco: {', '.join(report['sidof_fallback_missing_days'])}."]
    return "\n".join(lines) + "\n"


def discovery_warning(report: dict) -> str | None:
    """Name the actual reasons discovery is incomplete; None when it is complete."""
    status = report.get("status", "unknown")
    if status == "ok":
        return None
    reasons = []
    failures = report.get("failures") or []
    sidof = [item for item in failures if item.get("source", "SIDOF") == "SIDOF"]
    if sidof:
        reasons.append(f"{len(sidof)} SIDOF dates could not be read")
    if len(failures) > len(sidof):
        reasons.append(f"{len(failures) - len(sidof)} DOF index pages could not be read")
    if report.get("unclassified_untitled_notes"):
        reasons.append(
            f"{len(report['unclassified_untitled_notes'])} untitled notes lack index-heading evidence"
        )
    if report.get("backfill_remaining"):
        reasons.append("backfill is still pending")
    detail = "; ".join(reasons) or "see the monitor artifact"
    return f"DOF discovery is {status}: {detail}."


def main() -> int:
    path = Path("out/monitor.json")
    path.parent.mkdir(exist_ok=True)
    previous = json.loads(path.read_bytes()) if path.exists() else {}
    now = datetime.now(MEXICO_CITY)
    last = previous.get("full_scan")
    full = not last or (now - datetime.fromisoformat(last)).total_seconds() >= 21600
    report = scan(previous, now, full)
    report.update(investigate(report["candidates"], previous, now.date()))
    report.update(body_citations(report["days_checked"]))
    report.update(sidof_fallback(report.get("failures") or []))
    report["full_scan"] = now.isoformat() if full else last
    path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    summary = format_summary(report, now)
    print(summary)
    warning = discovery_warning(report)
    if warning:
        print(f"::warning::{warning}")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary + "\n\n" + dashboard(report) + "\n" + citations_table(report))
    conflict = any(item["status"] == "conflict" for item in report["documents"].values())
    return int(bool(report["retry"] or report["unavailable"] or report["pending_documents"] or conflict))


if __name__ == "__main__":
    raise SystemExit(main())
