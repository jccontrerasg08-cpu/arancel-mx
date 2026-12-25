"""Read when a LIGIE decree enters into force, and until when, from its transitory article.

Only a few literal formulas are recognized. Anything else returns ``None`` so a caller must stop and ask a person,
never guess. The result is shadow evidence for replay; it is not a legal interpretation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re

_NUMBERS = {"un": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10}
_NUMBER = r"(\d+|" + "|".join(_NUMBERS) + r")"
_HEADING = re.compile(r"\bTRANSITORIOS?\b", re.IGNORECASE)
_END = re.compile(r"Ciudad de México|Dado en")
_NEXT_DAY = re.compile(r"entra(?:rá)? en vigor al día siguiente (?:al|de) (?:su|la) publicación", re.IGNORECASE)
_SAME_DAY = re.compile(r"entra(?:rá)? en vigor (?:el|al) día de su publicación", re.IGNORECASE)
_AFTER_DAYS = re.compile(r"entra(?:rá)? en vigor a los " + _NUMBER + r" días (?:naturales )?(?:de|siguientes a) su publicación", re.IGNORECASE)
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
    if not text:
        return None
    found = [
        (rule, start)
        for rule, pattern, start in (
            ("día siguiente a la publicación", _NEXT_DAY, lambda m: published + timedelta(days=1)),
            ("día de la publicación", _SAME_DAY, lambda m: published),
            ("a los N días de la publicación", _AFTER_DAYS, lambda m: published + timedelta(days=_number(m.group(1)))),
        )
        for m in [pattern.search(text)]
        if m
        for start in [start(m)]
    ]
    if len(found) != 1:
        return None
    rule, start = found[0]
    terms = _TERM_YEARS.findall(text)
    if len(terms) > 1:
        return None
    end = _add_years(start, _number(terms[0])) if terms else None
    return EntryIntoForce(start, end, rule + (f"; vigencia de {terms[0]} años" if terms else ""), text)
