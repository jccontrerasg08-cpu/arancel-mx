"""Compare, note by note, arancel-mx's SIDOF reading of each DOF day with dof-diff-lab's capture of the same day.

The Legal shadow watcher archives the SIDOF list of each day (``sidof_day_captures`` in its result). dof-diff-lab
publishes, per day, the notes whose text it read (``texto-AAAA-MM/AAAA-MM-DD.jsonl.gz``). For every note both readings
have, this script checks that the number, the date and the title (spacing and letter case aside) are the same, and that
dof-diff-lab's ``text_sha256`` is the SHA-256 of its own ``text``. A note only one reading has is listed too.

Nothing here fails the run because of a difference (title, date, edition, a repeated note number, a hash that does not
match): each one is written to the report for a person to review. The script fails only when its own inputs are broken:
an archived SIDOF file that does not match its hash, or a capture that cannot be downloaded after one retry (only an
HTTP 404 means dof-diff-lab has no capture of that day). No model reads anything.

    python -m scripts.compare_dof_readings --watch out/dof-watch.json --evidence-dir out/evidence \
        --out out/dof-readings.json
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any
import unicodedata
import urllib.error
import urllib.request

from arancel_mx.sources.http import decode_official_text
from arancel_mx.sources.sidof import SIDOF_DAY_MAX_BYTES, parse_notes

# The same public releases scripts/decree_review_draft.py reads; kept here so this check needs only the runtime install.
CAPTURE_URL = "https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-{month}/{day}.jsonl.gz"


def download_day(published: date) -> list[dict[str, Any]] | None:
    """Every note dof-diff-lab captured for one DOF day, or None only when GitHub answers 404 (no capture of that day).

    Any other error is retried once and then raised, so a network failure is never read as a missing capture."""
    url = CAPTURE_URL.format(month=published.strftime("%Y-%m"), day=published.isoformat())
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https URL of a public release
                lines = gzip.decompress(response.read()).decode("utf-8").splitlines()
            return [json.loads(line) for line in lines if line.strip()]
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            failure: Exception = error
        except (urllib.error.URLError, OSError) as error:
            failure = error
        if attempt == 1:
            time.sleep(5)
    raise RuntimeError(f"no se pudo descargar la captura de dof-diff-lab del {published.isoformat()} ({url}): {failure}")


# SIDOF's edition codes, in the words dof-diff-lab uses.
EDITIONS = {"MAT": "matutina", "VES": "vespertina", "EXT": "extraordinaria"}


def normalize_title(title: object) -> str:
    return " ".join(unicodedata.normalize("NFC", str(title)).split()).casefold()


def sidof_notes(receipt: Mapping[str, Any], evidence_dir: Path) -> list[dict[str, str]]:
    """The notes of one archived SIDOF day, in order, after checking the file against its receipt."""
    content = (evidence_dir / str(receipt["sha256"])).read_bytes()
    if len(content) > SIDOF_DAY_MAX_BYTES or hashlib.sha256(content).hexdigest() != receipt["sha256"]:
        raise ValueError(f"archived SIDOF day {receipt['date']} does not match its SHA-256")
    payload = json.loads(decode_official_text(content, charset=receipt.get("charset")))
    return [
        {"code": str(note.cod_nota), "date": note.published_on.isoformat(), "title": note.title,
         "edition": EDITIONS[note.edition]}
        for note in parse_notes(payload)
    ]


def compare_day(day: str, sidof_list: list[dict[str, str]], capture: list[dict[str, Any]] | None) -> dict[str, Any]:
    if capture is None:
        return {"date": day, "sidof_notes": len(sidof_list), "capture": "sin captura de dof-diff-lab", "review": []}
    # A note number must appear once per reading: a repeated one is flagged, and only its first entry is compared.
    review: list[dict[str, Any]] = []
    for who, codes in (("SIDOF", [n["code"] for n in sidof_list]), ("dof-diff-lab", [str(r.get("code")) for r in capture])):
        review.extend({"note_id": code, "problem": f"número repetido en {who} ({times} veces)"}
                      for code, times in sorted(Counter(codes).items()) if times > 1)
    sidof: dict[str, dict[str, str]] = {}
    for note in sidof_list:
        sidof.setdefault(note["code"], note)
    captured: dict[str, dict[str, Any]] = {}
    for row in capture:
        captured.setdefault(str(row.get("code")), row)
    editions = {
        "sidof": dict(sorted(Counter(n.get("edition", "") for n in sidof_list).items())),
        "dof_diff_lab": dict(sorted(Counter(str(r.get("edition", "")) for r in capture).items())),
    }
    # Every captured note's text_sha256 must be the hash of its own text, whatever SIDOF says about the note.
    bad_hash = {}
    for code, row in captured.items():
        text = row.get("text")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest() if isinstance(text, str) else None
        if digest != row.get("text_sha256"):
            bad_hash[code] = f"text_sha256 {row.get('text_sha256')} no es el hash de su texto ({digest})"
    hash_mismatches = len(bad_hash)
    matches = 0
    # A note only one reading has may be the same note under another number: pair it when its title is unique on
    # both sides. It still goes to review; it is never counted as a match.
    only_sidof = {c: normalize_title(n["title"]) for c, n in sidof.items() if c not in captured}
    only_capture = {c: normalize_title(r.get("title", "")) for c, r in captured.items() if c not in sidof}
    sidof_titles, capture_titles = Counter(only_sidof.values()), Counter(only_capture.values())
    renumbered = {c: next(d for d, t in only_capture.items() if t == title) for c, title in only_sidof.items()
                  if sidof_titles[title] == 1 and capture_titles[title] == 1}
    paired = set(renumbered.values())
    for code in sorted(sidof.keys() | captured.keys()):
        ours, theirs = sidof.get(code), captured.get(code)
        if code in paired:
            continue
        if code in renumbered:
            review.append({"note_id": code, "problem": f"mismo título con otro número en dof-diff-lab ({renumbered[code]})",
                           "sidof_title": sidof[code]["title"]})
            continue
        if ours is None:
            review.append({"note_id": code, "problem": "solo en dof-diff-lab", "dof_diff_lab_title": theirs.get("title") if theirs else None})
            continue
        if theirs is None:
            review.append({"note_id": code, "problem": "solo en SIDOF (dof-diff-lab no guardó su texto)",
                           "sidof_title": ours["title"]})
            continue
        problems = []
        if theirs.get("publication_date") != ours["date"]:
            problems.append(f"fecha: SIDOF {ours['date']}, dof-diff-lab {theirs.get('publication_date')}")
        if normalize_title(theirs.get("title", "")) != normalize_title(ours["title"]):
            problems.append("título distinto")
        if theirs.get("edition") != ours["edition"]:
            problems.append(f"edición: SIDOF {ours['edition']}, dof-diff-lab {theirs.get('edition')}")
        if code in bad_hash:
            problems.append(bad_hash.pop(code))
        if problems:
            review.append({"note_id": code, "problem": "; ".join(problems),
                           "sidof_title": ours["title"], "dof_diff_lab_title": theirs.get("title")})
        else:
            matches += 1
    review.extend({"note_id": code, "problem": problem} for code, problem in sorted(bad_hash.items()))
    return {"date": day, "sidof_notes": len(sidof_list), "dof_diff_lab_notes": len(capture), "editions": editions,
            "matches": matches, "renumbered": len(renumbered), "hash_checked": len(captured),
            "hash_mismatches": hash_mismatches, "review": review}


def compare(watch: Mapping[str, Any], evidence_dir: Path,
            fetch: Callable[[date], list[dict[str, Any]] | None] = download_day) -> dict[str, Any]:
    days = [compare_day(r["date"], sidof_notes(r, evidence_dir), fetch(date.fromisoformat(r["date"])))
            for r in sorted(watch.get("sidof_day_captures", []), key=lambda r: r["date"])]
    return {
        "days": days,
        "matches": sum(d.get("matches", 0) for d in days),
        "review": sum(len(d["review"]) for d in days),
        "days_without_capture": [d["date"] for d in days if "capture" in d],
    }


SHOWN = 20  # notes listed per day in the job summary; the JSON report keeps them all


def summary(report: Mapping[str, Any]) -> str:
    lines = [f"lecturas DOF: {report['matches']} notas coinciden; {report['review']} para revisión humana"]
    for day in report["days"]:
        if "capture" in day:
            lines.append(f"  {day['date']}: {day['sidof_notes']} notas en SIDOF; {day['capture']}")
            continue
        by_edition = "; ".join(f"{who} {', '.join(f'{k} {v}' for k, v in counts.items())}"
                               for who, counts in day["editions"].items())
        lines.append(f"  {day['date']}: SIDOF {day['sidof_notes']}, dof-diff-lab {day['dof_diff_lab_notes']}, "
                     f"coinciden {day['matches']}, mismo título con otro número {day['renumbered']}, "
                     f"text_sha256 que no cuadra {day['hash_mismatches']} de {day['hash_checked']} (por edición: {by_edition})")
        lines.extend(f"    nota {item['note_id']}: {item['problem']}" for item in day["review"][:SHOWN])
        if len(day["review"]) > SHOWN:
            lines.append(f"    … y {len(day['review']) - SHOWN} más en el reporte JSON")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--watch", type=Path, required=True, help="result JSON of scripts.watch_dof")
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = compare(json.loads(args.watch.read_text(encoding="utf-8")), args.evidence_dir)
    except (RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(summary(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
