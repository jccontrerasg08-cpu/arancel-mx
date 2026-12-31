"""Daily, read-only DOF watch through the official SIDOF services (decision 0002).

Checks the last ``--days`` DOF days, so a missed run is caught by the next one,
keeps the notes whose title points to a tariff instrument, and opens one GitHub
issue per new note for human review. An issue is the confirmation step: this
script never builds, changes or publishes data.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from functools import partial
from hashlib import sha256
from itertools import islice
import json
import os
from pathlib import Path
import sys
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import quote
from zoneinfo import ZoneInfo

from requests import RequestException

from arancel_mx.sources.capture import atomic_write_bytes
from arancel_mx.sources.dof_edition_catalog import (
    DOF_EDITION_CATALOG_URL,
    capture_edition_catalog,
    parse_edition_catalog,
)
from arancel_mx.sources.dof_index import IndexHeadingEvidence, fetch_index_headings
from arancel_mx.sources.dof_ledger import DiscoveryEvent, DiscoveryLedger
from arancel_mx.sources.dof_signed_capture import capture_signed_edition_pdfs
from arancel_mx.sources.http import (
    build_official_session,
    decode_fetched_text,
    fetch_official_document,
)
from arancel_mx.sources.sidof import (
    SIDOF_ALLOWED_HOSTS,
    SIDOF_DAY_MAX_BYTES,
    DofNote,
    notes_by_date_url,
    is_tariff_relevant,
    parse_notes,
)
from scripts.github_api import GitHubApi, GitHubApiError, GitHubNotFound

LABEL = "dof-candidate"
LABEL_COLOR = "1d76db"
LABEL_DESCRIPTION = (
    "Instrumento del DOF detectado por la vigilancia diaria; requiere revisión humana"
)
MARKER = "<!-- arancel-mx-dof-note:{cod_nota} -->"
MEXICO_CITY = ZoneInfo("America/Mexico_City")

FetchDay = Callable[[date], Mapping[str, Any]]
CaptureSignedEdition = Callable[[Sequence[DofNote]], tuple[list[dict[str, Any]], list[dict[str, str]]]]


def days_to_check(today: date, days: int) -> list[date]:
    return [today - timedelta(days=offset) for offset in range(days)]


def issue_title(note: DofNote) -> str:
    title = note.title if len(note.title) <= 180 else note.title[:177] + "..."
    return f"DOF {note.published_on:%Y-%m-%d}: {title}"


def _basket_steps(note: DofNote) -> list[str]:
    """A canasta básica decree changes the exemption layer, not the general rate: point to the helper for it."""
    if "canasta basica" not in " ".join(note.title.lower().translate(str.maketrans("áéíóú", "aeiou")).split()):
        return []
    return [
        f"- [ ] Canasta básica: `python -m scripts.basket_decree_ranges --note {note.cod_nota} --date "
        f"{note.published_on:%Y-%m-%d}` propone sus líneas y su plazo; confirmarlos en el texto oficial, sumarlos a "
        "`ARTICLES` y `UNTIL` y regenerar `frontend/src/basket-exemptions.json` con `scripts.build_basket_exemptions`.",
    ]


def issue_body(note: DofNote) -> str:
    return "\n".join(
        [
            "La vigilancia diaria del DOF detectó una publicación que puede cambiar la Tarifa o una medida relacionada.",
            "",
            "| Campo | Valor |",
            "|---|---|",
            f"| Fecha | {note.published_on:%Y-%m-%d} |",
            f"| Edición | {note.edition} · sección {note.section or '—'} · página {note.page or '—'} |",
            f"| Organismo | {note.organism or '—'} |",
            f"| Nota DOF | [{note.cod_nota}]({note.public_url}) |",
            f"| Documento Word | {note.doc_url if note.has_doc else '—'} |",
            f"| Edición completa firmada (PDF) | {note.edition_pdf_url} |",
            "",
            "**Revisión humana**",
            "",
            "- [ ] Confirmar si el instrumento cambia tasas, fracciones, NICO o medidas que sigue el proyecto.",
            "- [ ] Si las cambia, registrar sus operaciones y su entrada en vigor en el inventario de instrumentos y en `scripts/extract_legal_instruments.py` (regenera `legal_instruments.json`).",
            "- [ ] Comprobar que la siguiente release certificada lo refleje, o documentar por qué no.",
            *_basket_steps(note),
            "",
            "Esta alerta no es una interpretación jurídica: es un aviso para revisar la fuente primaria.",
            "",
            MARKER.format(cod_nota=note.cod_nota),
        ]
    )


def _ensure_label(client: GitHubApi) -> None:
    try:
        client.request_json("GET", f"/labels/{quote(LABEL, safe='')}")
        return
    except GitHubNotFound:
        pass
    try:
        client.request_json(
            "POST",
            "/labels",
            json={
                "name": LABEL,
                "color": LABEL_COLOR,
                "description": LABEL_DESCRIPTION,
            },
        )
    except GitHubApiError as error:
        if error.status_code != 422:
            raise


def _known_notes(client: GitHubApi) -> set[int]:
    known: set[int] = set()
    page = 1
    while True:
        issues = client.request_json(
            "GET", f"/issues?state=all&labels={LABEL}&per_page=100&page={page}"
        )
        if not isinstance(issues, list):
            raise ValueError("GitHub issues response must be a list")
        for issue in issues:
            body = str(issue.get("body") or "") if isinstance(issue, Mapping) else ""
            start = body.find("<!-- arancel-mx-dof-note:")
            if start >= 0:
                value = body[start + len("<!-- arancel-mx-dof-note:") :].split(" ", 1)[0]
                if value.isdigit():
                    known.add(int(value))
        if len(issues) < 100:
            break
        page += 1
    return known


def watch(
    fetch_day: FetchDay,
    *,
    today: date,
    days: int,
    client: GitHubApi | None,
    retry_days: Sequence[date] = (),
    ledger: DiscoveryLedger | None = None,
    verify_index: Callable[[date, str], IndexHeadingEvidence] | None = None,
    catalog_editions: Mapping[str, set[str]] | None = None,
    capture_signed_edition: CaptureSignedEdition | None = None,
) -> dict[str, Any]:
    checked: list[str] = []
    failures: list[dict[str, str]] = []
    candidates: list[DofNote] = []
    untitled: list[int] = []
    verified_headings: list[dict[str, Any]] = []
    signed_edition_captures: list[dict[str, Any]] = []
    recent_days = set(days_to_check(today, days))
    days_to_retry = set(retry_days)
    backfill_remaining = False
    if ledger is not None:
        latest_by_day: dict[date, DiscoveryEvent] = {}
        for event in ledger.read():
            day = date.fromisoformat(event.day)
            if day > today:
                raise ValueError("Discovery ledger contains a future date")
            # Renew insertion order so repeated failures go behind older attempts.
            latest_by_day.pop(day, None)
            latest_by_day[day] = event
        pending = (
            day for day, event in latest_by_day.items()
            if not event.is_complete and day not in recent_days and day not in days_to_retry
        )
        days_to_retry.update(islice(pending, days))
        backfill_remaining = next(pending, None) is not None
        if latest_by_day and recent_days:
            first_observed = min(latest_by_day)
            first_recent = min(recent_days)
            missing = (
                day
                for ordinal in range(first_observed.toordinal(), first_recent.toordinal())
                if (day := date.fromordinal(ordinal)) not in latest_by_day
                and day not in days_to_retry
            )
            days_to_retry.update(islice(missing, days))
            backfill_remaining |= next(missing, None) is not None
    if any(day > today for day in days_to_retry):
        raise ValueError("Retry date is in the future")
    for day in sorted(recent_days | days_to_retry, reverse=True):
        try:
            notes = parse_notes(fetch_day(day))
            if any(note.published_on != day for note in notes):
                raise ValueError("SIDOF returned notes for a different date")
        except Exception as error:  # one unreachable day must not hide the others
            failure = {
                "date": day.isoformat(),
                "error": f"{type(error).__name__}: {error}"[:300],
            }
            failures.append(failure)
            if ledger is not None:
                ledger.append(day=day, status="failed", failures=[failure])
            continue

        missing_titles = {(note.edition, note.cod_nota) for note in notes if not note.title}
        index_evidence: dict[tuple[str, int], dict[str, str]] = {}
        day_failures: list[dict[str, str]] = []
        if verify_index is not None:
            listed_editions = catalog_editions.get(day.isoformat(), set()) if catalog_editions else set()
            observed_editions = {note.edition for note in notes}
            day_failures.extend(
                {"date": day.isoformat(), "edition": edition, "source": "SIDOF",
                 "error": "edition listed in the DOF catalog is absent from SIDOF"}
                for edition in sorted(listed_editions - observed_editions)
            )
            for edition in sorted(listed_editions | {edition for edition, _ in missing_titles}):
                try:
                    evidence = verify_index(day, edition)
                except (RequestException, ValueError, OSError) as error:
                    day_failures.append({
                        "date": day.isoformat(), "edition": edition, "source": "DOF index",
                        "error": f"{type(error).__name__}: {error}"[:300],
                    })
                    continue
                matches = sorted(code for current, code in missing_titles if current == edition and code in evidence.ids)
                if matches or edition in listed_editions:
                    source = {"url": evidence.url, "sha256": evidence.sha256}
                    index_evidence.update({(edition, code): source for code in matches})
                    verified_headings.append({
                        "date": day.isoformat(), "edition": edition, "ids": matches, **source,
                        **({"charset": evidence.charset} if evidence.charset is not None else {}),
                    })

        unresolved = missing_titles - index_evidence.keys()
        day_candidates = [note for note in notes if is_tariff_relevant(note.title)]
        if capture_signed_edition is not None and day_candidates:
            receipts, capture_failures = capture_signed_edition(day_candidates)
            signed_edition_captures.extend(receipts)
            day_failures.extend(capture_failures)
        if ledger is not None:
            records = []
            for note in notes:
                record = {**asdict(note), "published_on": note.published_on.isoformat(), "url": note.public_url}
                if not note.title and (proof := index_evidence.get((note.edition, note.cod_nota))) is not None:
                    record["index_heading"] = proof
                records.append(record)
            ledger.append(
                day=day,
                status="degraded" if unresolved or day_failures else "complete",
                editions=[note.edition for note in notes],
                notes=records,
                failures=day_failures,
            )
        failures.extend(day_failures)
        untitled.extend(code for _, code in unresolved)
        candidates.extend(day_candidates)
        checked.append(day.isoformat())

    created: list[int] = []
    if client is not None and candidates:
        _ensure_label(client)
        known = _known_notes(client)
        for note in sorted(
            candidates, key=lambda item: (item.published_on, item.cod_nota)
        ):
            if note.cod_nota in known:
                continue
            client.request_json(
                "POST",
                "/issues",
                json={
                    "title": issue_title(note),
                    "body": issue_body(note),
                    "labels": [LABEL],
                },
            )
            known.add(note.cod_nota)
            created.append(note.cod_nota)

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "days_checked": checked,
        "failures": failures,
        "unclassified_untitled_notes": sorted(set(untitled)),
        "verified_index_headings": verified_headings,
        "signed_edition_captures": signed_edition_captures,
        "candidates": [
            {**asdict(note), "published_on": note.published_on.isoformat()}
            for note in candidates
        ],
        "issues_created_for": created,
        "backfill_remaining": backfill_remaining,
        "status": "failed" if not checked else ("degraded" if failures or backfill_remaining or untitled else "ok"),
    }


def _fetch_day_from_sidof(
    day: date, *, capture: tuple[Path, list[dict[str, Any]]] | None = None,
) -> Mapping[str, Any]:
    session = build_official_session()
    document = fetch_official_document(
        session,
        notes_by_date_url(day),
        SIDOF_ALLOWED_HOSTS,
        ("application/json", "text/plain", "text/html"),
        timeout_s=60.0,
        max_bytes=SIDOF_DAY_MAX_BYTES,
    )
    payload = json.loads(decode_fetched_text(document))
    if not isinstance(payload, Mapping):
        raise ValueError("SIDOF response must be a JSON object")
    if capture is not None:
        evidence_dir, receipts = capture
        if document.final_url != notes_by_date_url(day):
            raise ValueError("SIDOF daily capture URL redirected")
        digest = sha256(document.content).hexdigest()
        atomic_write_bytes(evidence_dir / digest, document.content)
        receipts.append({
            "date": day.isoformat(), "url": document.final_url, "sha256": digest,
            **({"charset": document.charset} if document.charset is not None else {}),
        })
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--today", type=date.fromisoformat, default=None)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--previous-result", type=Path, default=None)
    parser.add_argument("--verify-index-headings", action="store_true",
                        help="Verify untitled SIDOF headings against the public index and record the evidence")
    parser.add_argument("--heading-evidence-dir", type=Path,
                        help="Save the raw DOF HTML for offline verification, named by SHA-256")
    parser.add_argument("--edition-catalog-dir", type=Path,
                        help="Archive the recent DOF edition catalog and selected indices during a dry run")
    parser.add_argument("--sidof-evidence-dir", type=Path,
                        help="Archive raw daily SIDOF responses during a dry run")
    parser.add_argument("--signed-edition-evidence-dir", type=Path,
                        help="Capture complete signed edition PDFs for tariff candidates during a dry run")
    parser.add_argument(
        "--ledger", type=Path, default=None,
        help="Append SIDOF discovery outcomes and retry failed dates from this local ledger",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Do not open GitHub issues"
    )
    args = parser.parse_args(argv)

    if args.days < 1:
        parser.error("--days must be positive")

    if args.ledger is not None and args.ledger.resolve() == args.result.resolve():
        parser.error("--ledger and --result must be different files")
    if args.verify_index_headings and args.ledger is None:
        parser.error("--verify-index-headings requires --ledger")

    if args.heading_evidence_dir is not None and not args.verify_index_headings:
        parser.error("--heading-evidence-dir requires --verify-index-headings")
    if args.edition_catalog_dir is not None and not args.dry_run:
        parser.error("--edition-catalog-dir requires --dry-run")
    if args.sidof_evidence_dir is not None and not args.dry_run:
        parser.error("--sidof-evidence-dir requires --dry-run")
    if args.signed_edition_evidence_dir is not None and not args.dry_run:
        parser.error("--signed-edition-evidence-dir requires --dry-run")

    catalog_digest = None
    catalog_editions: dict[str, set[str]] = {}
    if args.edition_catalog_dir is not None:
        try:
            catalog_digest = capture_edition_catalog(args.edition_catalog_dir)
            if args.verify_index_headings:
                for entry in parse_edition_catalog((args.edition_catalog_dir / catalog_digest).read_bytes()):
                    catalog_editions.setdefault(entry.day, set()).add(entry.edition)
        except (RequestException, ValueError, OSError) as error:
            parser.exit(1, f"DOF edition catalog capture failed: {error}\n")
    today = args.today or datetime.now(MEXICO_CITY).date()
    client = None
    if not args.dry_run:
        client = GitHubApi(
            os.environ["GITHUB_REPOSITORY"],
            os.environ["GITHUB_TOKEN"],
            api_url=os.getenv("GITHUB_API_URL", "https://api.github.com"),
        )
    retry_days: list[date] = []
    if args.previous_result is not None:
        previous = json.loads(args.previous_result.read_text(encoding="utf-8"))
        retry_days = [date.fromisoformat(item["date"]) for item in previous["failures"]]
    verify_index = fetch_index_headings if args.verify_index_headings else None
    index_evidence_dir = args.heading_evidence_dir or args.edition_catalog_dir
    if verify_index is not None and index_evidence_dir is not None:
        verify_index = partial(fetch_index_headings, evidence_dir=index_evidence_dir)
    sidof_receipts: list[dict[str, Any]] = []
    fetch_day: FetchDay = _fetch_day_from_sidof
    if args.sidof_evidence_dir is not None:
        fetch_day = partial(_fetch_day_from_sidof, capture=(args.sidof_evidence_dir, sidof_receipts))
    capture_signed_edition = (
        partial(capture_signed_edition_pdfs, evidence_dir=args.signed_edition_evidence_dir)
        if args.signed_edition_evidence_dir is not None else None
    )
    result = watch(
        fetch_day, today=today, days=args.days, client=client,
        retry_days=retry_days,
        ledger=DiscoveryLedger(args.ledger) if args.ledger else None,
        verify_index=verify_index,
        catalog_editions=catalog_editions,
        capture_signed_edition=capture_signed_edition,
    )
    if catalog_digest is not None:
        result["edition_catalog"] = {"url": DOF_EDITION_CATALOG_URL, "sha256": catalog_digest}
    if args.sidof_evidence_dir is not None:
        result["sidof_day_captures"] = sidof_receipts
    args.result.parent.mkdir(parents=True, exist_ok=True)
    args.result.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "status": result["status"],
                "days_checked": len(result["days_checked"]),
                "failures": len(result["failures"]),
                "backfill_remaining": result["backfill_remaining"],
                "candidates": len(result["candidates"]),
                "unclassified_untitled_notes": result["unclassified_untitled_notes"],
                "verified_index_heading_count": sum(len(item["ids"]) for item in result["verified_index_headings"]),
                "signed_edition_captures": len(result["signed_edition_captures"]),
                "issues_created_for": result["issues_created_for"],
                **({"edition_catalog_sha256": catalog_digest} if catalog_digest is not None else {}),
            }
        )
    )
    # The result file is not uploaded, so the run log is the only place a
    # maintainer can see why SIDOF could not be read.
    for failure in result["failures"]:
        print(f"::warning::{failure.get('source', 'SIDOF')} {failure['date']}: {failure['error']}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
