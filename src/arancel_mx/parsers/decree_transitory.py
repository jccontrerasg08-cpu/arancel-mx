"""Read when a LIGIE decree enters into force, and until when, from its transitory article.

Only a few literal formulas are recognized. Anything else returns ``None`` so a caller must stop and ask a person,
never guess. The result is shadow evidence for replay; it is not a legal interpretation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re

from arancel_mx.pipeline.dof_dates import resolve

_NUMBERS = {"un": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10}
_NUMBER = r"(\d+|" + "|".join(_NUMBERS) + r")"
_HEADING = re.compile(r"\bTRANSITORIOS?\b", re.IGNORECASE)
_END = re.compile(r"Ciudad de México|Dado en")
_NEXT_DAY = re.compile(r"entra(?:rá)? en vigor (?:al|el) día siguiente (?:al de|al|de) (?:su|la) publicación", re.IGNORECASE)
_SAME_DAY = re.compile(r"entra(?:rá)? en vigor (?:el|al) día de su publicación", re.IGNORECASE)
_AFTER_DAYS = re.compile(r"entra(?:rá)? en vigor a los " + _NUMBER + r" días (?:naturales )?(?:de|siguientes a) su publicación", re.IGNORECASE)
# A second date for part of the decree, or a count in business days, needs a person: one date would be wrong.
_EXCEPTION = re.compile(r"con excepción|salvo|excepto|días hábiles", re.IGNORECASE)
# A fixed date ("el 1o. de enero de 2027") or an end date ("vigente hasta el ...", "durante N días naturales") is read
# by the stricter resolver in ``pipeline.dof_dates``; a mention it cannot read stops the parse.
_FIXED_DATE = re.compile(r"entra(?:rá)? en vigor el (?:\d|primero)", re.IGNORECASE)
_END_DATE = re.compile(r"\bhasta\b|\bdurante\b", re.IGNORECASE)
_TERM_YEARS = re.compile(r"vigencia de " + _NUMBER + r" años contados a partir de su entrada en vigor", re.IGNORECASE)


@dataclass(frozen=True)
class EntryIntoForce:
    effective_from: date
    effective_to: date | None  # first day it no longer applies (exclusive); None when the decree sets no term
    rule: str
    text: str


def _number(value: str) -> int:
    return int(value) if value.isdigit() else _NUMBERS[value.lower()]


def _add_years(start: date, years: int) -> date:
    try:
        return start.replace(year=start.year + years)
    except ValueError:  # 29 February
        return start.replace(year=start.year + years, day=28)


def transitory_text(document_text: str) -> str | None:
    """The text after the last TRANSITORIO heading, up to the signature block."""
    text = " ".join(document_text.split())
    headings = list(_HEADING.finditer(text))
    if not headings:
        return None
    tail = text[headings[-1].end():]
    end = _END.search(tail)
    return (tail[: end.start()] if end else tail).strip() or None


def parse_entry_into_force(document_text: str, published: date) -> EntryIntoForce | None:
    """Return the entry into force for one unambiguous formula, or None when a person must read it."""
    text = transitory_text(document_text)
    if not text or _EXCEPTION.search(text):
        return None
    found: list[tuple[str, date]] = []
    if _NEXT_DAY.search(text):
        found.append(("día siguiente a la publicación", published + timedelta(days=1)))
    if _SAME_DAY.search(text):
        found.append(("día de la publicación", published))
    days = _AFTER_DAYS.search(text)
    if days:
        found.append(("a los N días de la publicación", published + timedelta(days=_number(days.group(1)))))
    window = resolve(published, text)
    if not found and window is not None and _FIXED_DATE.search(text):
        found.append(("fecha fija", window.start))
    if len(found) != 1:
        return None
    rule, start = found[0]
    terms: list[str] = _TERM_YEARS.findall(text)
    if len(terms) > 1:
        return None
    if _END_DATE.search(text):
        if terms or window is None or window.last is None or window.start != start:
            return None
        return EntryIntoForce(start, window.last + timedelta(days=1), f"{rule}; vigente hasta {window.last.isoformat()}", text)
    if not terms:
        return EntryIntoForce(start, None, rule, text)
    return EntryIntoForce(start, _add_years(start, _number(terms[0])), f"{rule}; vigencia de {terms[0]} años", text)
