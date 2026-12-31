"""Compare, note by note, arancel-mx's SIDOF reading of each DOF day with dof-diff-lab's capture of the same day.

The Legal shadow watcher archives the SIDOF list of each day (``sidof_day_captures`` in its result). dof-diff-lab
publishes, per day, the notes whose text it read (``texto-AAAA-MM/AAAA-MM-DD.jsonl.gz``), an index of the notes it
listed without page text (``AAAA-MM-DD.sin-texto.json``) and, on some days, the text of those notes taken from the DOF
Word file (``AAAA-MM-DD.word.jsonl.gz``). A note in the index counts as captured like the others. For every note both
readings have, this script checks that the number, the date, the title (spacing and letter case aside) and the edition
are the same, and that dof-diff-lab's ``text_sha256`` is the SHA-256 of its own ``text`` (page text or Word text). A
match says which kind it is: with page text, without page text but with the Word text, an index entry whose Word file
is a whole section of the index (``kind: seccion``), or without page text at all. A
note dof-diff-lab keeps with page text and also lists in the index as «solo_titulo» (its page text is only the title) is
one note, checked on its Word text when there is one; any other note in both files is a repeated number.
A note only one reading has is listed too.

The report ends with an «Aviso de IA (no es fuente)»: dof-diff-lab's second reading by a language model
(``AAAA-MM-DD.revision-ia.json``), already generated there, only read here. It lists first the notes for which that
reading suggests tariff changes or finds tariff items the capture does not, so a person knows what to read first. It
counts nothing, decides nothing and is not a source: a missing (404), unreadable or malformed file leaves it empty
with its reason, and the run goes on.

Nothing here fails the run because of a difference (title, date, edition, a repeated note number, a hash that does not
match): each one is written to the report for a person to review. The script fails only when its own inputs are broken:
an archived SIDOF file that does not match its hash, or a release file that cannot be downloaded after one retry (only
an HTTP 404 means dof-diff-lab has no such file for that day). No model reads anything.

    python -m scripts.compare_dof_readings --watch out/dof-watch.json --evidence-dir out/evidence \
        --out out/dof-readings.json
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import date, datetime
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from arancel_mx.sources.http import decode_official_text
from arancel_mx.sources.sidof import SIDOF_DAY_MAX_BYTES, parse_notes

# The same public releases scripts/decree_review_draft.py reads; kept here so this check needs only the runtime install.
RELEASE_URL = "https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-{month}/{day}{suffix}"
CAPTURE_URL = RELEASE_URL.replace("{suffix}", ".jsonl.gz")


def _download(published: date, suffix: str, what: str) -> bytes | None:
    """One release file of one DOF day, or None only when GitHub answers 404 (dof-diff-lab has no such file).

    Any other error is retried once and then raised, so a network failure is never read as a missing file."""
    url = RELEASE_URL.format(month=published.strftime("%Y-%m"), day=published.isoformat(), suffix=suffix)
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - fixed https URL of a public release
                content: bytes = response.read()
            return content
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            failure: Exception = error
        except (urllib.error.URLError, OSError) as error:
            failure = error
        if attempt == 1:
            time.sleep(5)
    raise RuntimeError(f"no se pudo descargar {what} de dof-diff-lab del {published.isoformat()} ({url}): {failure}")


def _json_lines(content: bytes) -> list[dict[str, Any]]:
    return [json.loads(line) for line in gzip.decompress(content).decode("utf-8").splitlines() if line.strip()]


def download_day(published: date) -> list[dict[str, Any]] | None:
    """Every note dof-diff-lab captured with page text for one DOF day, or None when it has no capture of that day."""
    content = _download(published, ".jsonl.gz", "la captura")
    return None if content is None else _json_lines(content)


def download_untexted(published: date) -> list[dict[str, Any]] | None:
    """dof-diff-lab's index of the notes it listed without page text for one DOF day, or None when there is none."""
    content = _download(published, ".sin-texto.json", "el índice sin texto")
    if content is None:
        return None
    rows = json.loads(content.decode("utf-8"))
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"el índice sin texto de dof-diff-lab del {published.isoformat()} no es una lista de notas")
    return rows


def download_word(published: date) -> list[dict[str, Any]] | None:
    """The Word text of the notes without page text for one DOF day, or None when dof-diff-lab has none."""
    content = _download(published, ".word.jsonl.gz", "el texto de Word")
    return None if content is None else _json_lines(content)


# SIDOF's edition codes, in the words dof-diff-lab uses.
EDITIONS = {"MAT": "matutina", "VES": "vespertina", "EXT": "extraordinaria"}


def normalize_title(title: object) -> str:
    """A title without spacing or letter-case differences. A missing title (``null`` or absent) is the empty string, the
    same as arancel-mx's SIDOF reading of a note without ``titulo``."""
    return " ".join(unicodedata.normalize("NFC", "" if title is None else str(title)).split()).casefold()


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


WITH_TEXT, WITH_WORD, WITHOUT_TEXT = "con texto", "sin texto de página, con Word", "sin texto de página"
TITLE_ONLY_WORD, TITLE_ONLY = "solo título en página, con Word", "solo título en página"
# An index entry whose Word file is a whole section of the DOF index (``kind: seccion``, no title of its own): both
# readings list it, but its text is the section's notes, not a note's own text.
SECTION = "sección del índice, con Word de la sección"
KINDS = (WITH_TEXT, TITLE_ONLY_WORD, TITLE_ONLY, WITH_WORD, SECTION, WITHOUT_TEXT)


def _url_date(url: object) -> str | None:
    """The DOF date in a nota_detalle URL (``fecha=DD/MM/AAAA``), as AAAA-MM-DD."""
    for value in urllib.parse.parse_qs(urllib.parse.urlparse(str(url)).query).get("fecha", []):
        try:
            return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
        except ValueError:
            pass
    return None


def untexted_rows(untexted: list[dict[str, Any]], word: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The index of notes without page text, as capture rows: with the Word text when dof-diff-lab has it.

    The index carries no date: it is the Word file's publication_date, else the date in the note's DOF URL."""
    texts: dict[str, dict[str, Any]] = {}
    for row in word or []:
        texts.setdefault(str(row.get("code")), row)
    rows = []
    for entry in untexted:
        code = str(entry.get("code"))
        row = {"code": code, "title": entry.get("title"), "edition": entry.get("edition"),
               "publication_date": _url_date(entry.get("url")), "kind": WITHOUT_TEXT}
        if code in texts:
            text = texts[code]
            section = text.get("kind") == "seccion" or not text.get("title")
            row.update(text=text.get("text"), text_sha256=text.get("text_sha256"), kind=SECTION if section else WITH_WORD)
            row["publication_date"] = text.get("publication_date") or row["publication_date"]
        rows.append(row)
    return rows


def compare_day(day: str, sidof_list: list[dict[str, str]], capture: list[dict[str, Any]] | None,
                untexted: list[dict[str, Any]] | None = None, word: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if capture is None and untexted is None and word is None:
        return {"date": day, "sidof_notes": len(sidof_list), "capture": "sin captura de dof-diff-lab", "review": []}
    review: list[dict[str, Any]] = []
    listed = {str(entry.get("code")) for entry in untexted or []}
    review.extend({"note_id": code, "problem": "texto de Word sin nota en el índice sin texto de dof-diff-lab"}
                  for code in sorted({str(row.get("code")) for row in word or []} - listed))
    # A page whose text is only the title, also in the index as «solo_titulo», is one note: the index row with the
    # Word text when there is one, else the page row.
    page_codes = {str(row.get("code")) for row in capture or []}
    title_only = {str(e.get("code")) for e in untexted or [] if e.get("reason") == "solo_titulo"} & page_codes
    worded = {str(row.get("code")) for row in word or []}
    index = untexted_rows([e for e in untexted or [] if str(e.get("code")) not in title_only - worded], word)
    for row in index:
        if row["code"] in title_only:
            row["kind"] = TITLE_ONLY_WORD
    with_word = {row["code"] for row in index if row["kind"] == TITLE_ONLY_WORD}
    capture = [{**row, "kind": TITLE_ONLY if str(row.get("code")) in title_only else WITH_TEXT}
               for row in capture or [] if str(row.get("code")) not in with_word] + index
    # A note number must appear once per reading (page text and index together): a repeated one is flagged, and
    # only its first entry is compared.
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
    # Every captured note's text_sha256 must be the hash of its own text, whatever SIDOF says about the note. A note
    # in the index without the Word text has no text to check.
    bad_hash = {}
    hashed = {code: row for code, row in captured.items() if row["kind"] != WITHOUT_TEXT}
    for code, row in hashed.items():
        text = row.get("text")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest() if isinstance(text, str) else None
        if digest != row.get("text_sha256"):
            bad_hash[code] = f"text_sha256 {row.get('text_sha256')} no es el hash de su texto ({digest})"
    hash_mismatches = len(bad_hash)
    matches = dict.fromkeys(KINDS, 0)
    # A note only one reading has may be the same note under another number: pair it when its title is unique on
    # both sides. It still goes to review; it is never counted as a match.
    only_sidof = {c: normalize_title(n["title"]) for c, n in sidof.items() if c not in captured}
    only_capture = {c: normalize_title(r.get("title", "")) for c, r in captured.items() if c not in sidof}
    sidof_titles, capture_titles = Counter(only_sidof.values()), Counter(only_capture.values())
    renumbered = {c: next(d for d, t in only_capture.items() if t == title) for c, title in only_sidof.items()
                  if title and sidof_titles[title] == 1 and capture_titles[title] == 1}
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
            placeholder = normalize_title(theirs.get("title")) == normalize_title(f"Nota DOF {code}")
            problems.append(f"título distinto (dof-diff-lab solo trae «Nota DOF {code}»)" if placeholder else "título distinto")
        if theirs.get("edition") != ours["edition"]:
            problems.append(f"edición: SIDOF {ours['edition']}, dof-diff-lab {theirs.get('edition')}")
        if code in bad_hash:
            problems.append(bad_hash.pop(code))
        if problems:
            review.append({"note_id": code, "problem": "; ".join(problems),
                           "sidof_title": ours["title"], "dof_diff_lab_title": theirs.get("title")})
        else:
            matches[theirs["kind"]] += 1
    review.extend({"note_id": code, "problem": problem} for code, problem in sorted(bad_hash.items()))
    return {"date": day, "sidof_notes": len(sidof_list), "dof_diff_lab_notes": len(capture), "editions": editions,
            "matches": sum(matches.values()), "matches_by_kind": matches, "untexted_listed": len(untexted or []),
            "word_texts": len(word or []), "renumbered": len(renumbered), "hash_checked": len(hashed),
            "hash_mismatches": hash_mismatches, "review": review}


Fetch = Callable[[date], "list[dict[str, Any]] | None"]

AI_NOTICE = "Aviso de IA (no es fuente)"


def download_ai_review(published: date) -> bytes | None:
    """dof-diff-lab's language-model reading of one DOF day as raw bytes, or None when it has none (404)."""
    return _download(published, ".revision-ia.json", "la revisión de IA")


def _strings(value: object) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, (str, int)) for item in value):
        raise ValueError("una lista de fracciones no es una lista de textos")
    return [str(item) for item in value]


def _short(value: object, limit: int = 300) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def ai_notice_day(day: str, fetch: Callable[[date], bytes | None]) -> dict[str, Any]:
    """The notes of one day to read first, by dof-diff-lab's language-model reading. Never raises: a missing,
    unreadable or malformed file gives no notes and says why."""
    try:
        content = fetch(date.fromisoformat(day))
    except RuntimeError as error:
        return {"date": day, "status": f"no se pudo leer: {error}", "notes": []}
    if content is None:
        return {"date": day, "status": "sin archivo de revisión de IA en dof-diff-lab", "notes": []}
    try:
        payload = json.loads(content.decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("notas"), list):
            raise ValueError("no trae una lista «notas»")
        notes = []
        for note in payload["notas"]:
            if not isinstance(note, dict) or "code" not in note:
                raise ValueError("una nota no es un objeto con «code»")
            changes = note.get("ai_changes") or []
            if not isinstance(changes, list) or not all(isinstance(c, dict) for c in changes):
                raise ValueError(f"los cambios de la nota {note['code']} no son una lista de objetos")
            only_capture = _strings(note.get("tariff_items_only_in_capture"))
            only_ai = _strings(note.get("tariff_items_only_in_ai"))
            if changes or only_capture or only_ai:
                notes.append({
                    "note_id": str(note["code"]), "title": _short(note.get("title"), 160),
                    "summary": _short(note.get("ai_summary")),
                    "changes": [{key: _short(c.get(key), 40) for key in ("tariff_item", "before", "after", "effective")}
                                for c in changes],
                    "tariff_items_only_in_capture": only_capture, "tariff_items_only_in_ai": only_ai,
                })
    except (UnicodeDecodeError, ValueError) as error:  # json.JSONDecodeError is a ValueError
        return {"date": day, "status": f"archivo mal formado, sin usar: {error}", "notes": []}
    notes.sort(key=lambda n: (not n["changes"], n["note_id"]))
    return {"date": day, "status": f"modelo {_short(payload.get('model'), 60) or 'sin nombre'}", "notes": notes}


def compare(watch: Mapping[str, Any], evidence_dir: Path, fetch: Fetch = download_day, *,
            fetch_untexted: Fetch = download_untexted, fetch_word: Fetch = download_word,
            fetch_ai: Callable[[date], bytes | None] = download_ai_review) -> dict[str, Any]:
    days = []
    receipts = sorted(watch.get("sidof_day_captures", []), key=lambda r: r["date"])
    for receipt in receipts:
        published = date.fromisoformat(receipt["date"])
        days.append(compare_day(receipt["date"], sidof_notes(receipt, evidence_dir), fetch(published),
                                fetch_untexted(published), fetch_word(published)))
    return {
        "ai_notice": [ai_notice_day(receipt["date"], fetch_ai) for receipt in receipts],
        "days": days,
        "matches": sum(d.get("matches", 0) for d in days),
        "matches_by_kind": {kind: sum(d.get("matches_by_kind", {}).get(kind, 0) for d in days)
                            for kind in KINDS},
        "review": sum(len(d["review"]) for d in days),
        "days_without_capture": [d["date"] for d in days if "capture" in d],
    }


SHOWN = 20  # notes listed per day in the job summary; the JSON report keeps them all


def summary(report: Mapping[str, Any]) -> str:
    kinds = "; ".join(f"{kind} {count}" for kind, count in report["matches_by_kind"].items())
    lines = [f"lecturas DOF: {report['matches']} notas coinciden; {report['review']} para revisión humana "
             f"(coinciden {kinds})"]
    for day in report["days"]:
        if "capture" in day:
            lines.append(f"  {day['date']}: {day['sidof_notes']} notas en SIDOF; {day['capture']}")
            continue
        kinds = "; ".join(f"{kind} {count}" for kind, count in day["matches_by_kind"].items())
        by_edition = "; ".join(f"{who} {', '.join(f'{k} {v}' for k, v in counts.items())}"
                               for who, counts in day["editions"].items())
        lines.append(f"  {day['date']}: SIDOF {day['sidof_notes']}, dof-diff-lab {day['dof_diff_lab_notes']}, "
                     f"coinciden {day['matches']} ({kinds}), en el índice sin texto {day['untexted_listed']} "
                     f"(con Word {day['word_texts']}), mismo título con otro número {day['renumbered']}, "
                     f"text_sha256 que no cuadra {day['hash_mismatches']} de {day['hash_checked']} (por edición: {by_edition})")
        lines.extend(f"    nota {item['note_id']}: {item['problem']}" for item in day["review"][:SHOWN])
        if len(day["review"]) > SHOWN:
            lines.append(f"    … y {len(day['review']) - SHOWN} más en el reporte JSON")
    lines.append(f"{AI_NOTICE}: sugerencias de un modelo de lenguaje en dof-diff-lab para decidir qué leer primero; "
                 "no cuentan como coincidencia ni revisión y no cambian nada")
    for notice in report.get("ai_notice", []):
        lines.append(f"  {notice['date']}: {notice['status']}; {len(notice['notes'])} notas para leer primero")
        for note in notice["notes"][:SHOWN]:
            changes = "; ".join(f"{c['tariff_item']} {c['before']} → {c['after']} ({c['effective']})" for c in note["changes"])
            diffs = "; ".join(f"{label} {', '.join(items)}" for label, items in (
                ("solo en la captura", note["tariff_items_only_in_capture"]),
                ("solo en la IA", note["tariff_items_only_in_ai"])) if items)
            detail = " | ".join(part for part in (changes, diffs, note["summary"]) if part)
            lines.append(f"    nota {note['note_id']}: {detail}")
        if len(notice["notes"]) > SHOWN:
            lines.append(f"    … y {len(notice['notes']) - SHOWN} más en el reporte JSON")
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
