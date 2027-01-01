"""Close a `dof-candidate` issue once the project already shows what its DOF note changes.

The daily DOF watch opens one issue per tariff-relevant note. This closes an issue, with a comment that says why,
only when one of these is true:

- the basic-basket layer (``frontend/src/basket-exemptions.json``, built from the official text) cites the note;
- the trade-measures catalog (``frontend/src/trade-measures.json``) links the note to the fractions it cites, and the
  note is not a Tarifa, multi-instrument or NICO amendment (those change rates or codes, so they stay open);
- dof-diff-lab's capture of the note cites no tariff fraction, so it changes nothing per fraction.

Anything else stays open. Closing is bookkeeping, not legal review: releases keep
``legal_certification.status = not_certified`` and nothing here signs or certifies.

    python -m scripts.close_reflected_dof_issues            # dry run: prints what it would close
    python -m scripts.close_reflected_dof_issues --apply    # comments and closes (needs GITHUB_TOKEN)
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
from datetime import date
import gzip
import json
import os
from pathlib import Path
import re
from typing import Any
import urllib.error
import urllib.request

from scripts.github_api import GitHubApi

ROOT = Path(__file__).resolve().parents[1]
LABEL = "dof-candidate"  # scripts.watch_dof.LABEL; not imported so the watchdog job needs only `requests`
CAPTURE_URL = "https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-{month}/{day}.jsonl.gz"
BASKET = ROOT / "frontend/src/basket-exemptions.json"
MEASURES = ROOT / "frontend/src/trade-measures.json"
# Kinds that change rates, fractions or NICO: matching them needs a person or a rate check, not a link.
RATE_KINDS = frozenset({"tigie_amendment", "multi_instrument_amendment", "nico"})
_NOTE = re.compile(r"<!-- arancel-mx-dof-note:(\d+) -->")
_DATE = re.compile(r"^\| Fecha \| (\d{4}-\d{2}-\d{2}) \|", re.MULTILINE)
MARKER = "<!-- arancel-mx-dof-autoclose -->"


def download_day(published: date) -> list[dict[str, Any]] | None:
    """dof-diff-lab's capture of one DOF day, or None when that release or day does not exist yet."""
    url = CAPTURE_URL.format(month=published.strftime("%Y-%m"), day=published.isoformat())
    try:
        with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https URL of a public release
            lines = gzip.decompress(response.read()).decode("utf-8").splitlines()
    except (urllib.error.URLError, OSError):
        return None
    return [json.loads(line) for line in lines if line.strip()]


def _strings(node: object) -> Iterable[str]:
    if isinstance(node, Mapping):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def reason_to_close(
    note: str,
    published: date,
    basket: Mapping[str, Any],
    measures: Mapping[str, Any],
    load_day: Callable[[date], list[dict[str, Any]] | None] = download_day,
) -> str | None:
    """Why the project already reflects this note, or None to keep its issue open."""
    if note in set(_strings(basket)):
        return "La capa de la canasta básica (`frontend/src/basket-exemptions.json`) ya aplica esta nota."
    linked = [m for m in measures.get("measures", []) if str(m.get("note")) == note]
    if linked and not any(m.get("kind") in RATE_KINDS for m in linked):
        kinds = ", ".join(sorted({str(m.get("kind")) for m in linked}))
        count = len({f for m in linked for f in m.get("fractions", [])})
        return (f"El catálogo de medidas (`frontend/src/trade-measures.json`, tipo {kinds}) ya la liga a la ficha de "
                f"las {count} fracciones que cita.")
    if linked:
        return None
    rows = load_day(published)
    capture = next((row for row in rows or [] if str(row.get("code")) == note), None)
    if capture is not None and not capture.get("tariff_items"):
        return ("La captura de dof-diff-lab de esta nota no cita ninguna fracción arancelaria, así que no cambia "
                f"ninguna tasa por fracción (texto `{capture.get('text_sha256', '')}`).")
    return None


def comment(reason: str) -> str:
    return (f"{MARKER}\nCerrado automáticamente por `scripts/close_reflected_dof_issues.py`.\n\n{reason}\n\n"
            "Esto no es una revisión jurídica: las releases siguen en `not_certified`. Si la nota cambia algo que "
            "el proyecto no muestra, reabre el issue.")


def open_candidates(client: GitHubApi) -> list[dict[str, Any]]:
    issues, page = [], 1
    while True:
        batch = client.request_json("GET", f"/issues?state=open&labels={LABEL}&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("GitHub issues response must be a list")
        issues += [issue for issue in batch if "pull_request" not in issue]
        if len(batch) < 100:
            return issues
        page += 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true", help="comment and close (default: dry run)")
    args = parser.parse_args(argv)
    client = GitHubApi(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"],
                       api_url=os.getenv("GITHUB_API_URL", "https://api.github.com"))
    basket = json.loads(BASKET.read_text(encoding="utf-8"))
    measures = json.loads(MEASURES.read_text(encoding="utf-8"))
    for issue in open_candidates(client):
        body = str(issue.get("body") or "")
        note, day = _NOTE.search(body), _DATE.search(body)
        if not note or not day:
            print(f"#{issue['number']}: sin nota o fecha; queda abierto")
            continue
        reason = reason_to_close(note.group(1), date.fromisoformat(day.group(1)), basket, measures)
        if reason is None:
            print(f"#{issue['number']} nota {note.group(1)}: queda abierto")
            continue
        print(f"#{issue['number']} nota {note.group(1)}: se cierra. {reason}")
        if args.apply:
            client.request_json("POST", f"/issues/{issue['number']}/comments", json={"body": comment(reason)})
            client.request_json("PATCH", f"/issues/{issue['number']}", json={"state": "closed", "state_reason": "completed"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
