"""Conservative interpretation of simple DOF transitory clauses."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re
import unicodedata

from arancel_mx.domain.patterns import DATE as _DATE

_MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


@dataclass(frozen=True)
class Window:
    start: date
    last: date | None = None

    def state(self, day: date) -> str:
        if day < self.start:
            return "scheduled"
        return "expired" if self.last and day > self.last else "active"


def _date(parts: tuple[str, ...]) -> date:
    day, month, year = parts
    return date(int(year), 1 + _MONTHS.index(month), 1 if day == "primero" else int(day))


def resolve(published: date, clause: str) -> Window | None:
    """Only one unqualified clause with fully specified dates is machine-readable."""
    text = " ".join(unicodedata.normalize("NFKD", clause).encode("ascii", "ignore").decode().lower().split())
    text = re.split(r"ciudad de mexico, a |rubrica\.", text)[0].strip()
    if re.search(r"excepto|salvo|habiles|contados|prorroga|segundo\b|sujeto|sin perjuicio", text):
        return None
    prefix = r"(?:unico[ .-]+)?(?:el presente (?:acuerdo|decreto|instrumento|ordenamiento) )?entra(?:ra)? en vigor "
    match = re.match(prefix, text)
    if not match:
        return None
    text = text[match.end():].strip(" .")
    relative = re.match(r"(?:al|el) dia siguiente (?:al de |de |a )su publicacion(?: en el diario oficial de la federacion)?", text)
    same = re.match(r"el dia de su publicacion(?: en el diario oficial de la federacion)?", text)
    absolute = re.match("el " + _DATE, text)
    try:
        if relative or same:
            start = published + timedelta(days=int(bool(relative)))
            remainder = text[(relative or same).end():]  # type: ignore[union-attr]
        elif absolute:
            start = _date(absolute.groups())
            remainder = text[absolute.end():]
        else:
            return None
        if start < published:
            return None
        if not remainder:
            return Window(start)
        until = re.fullmatch(r",? y (?:estara vigente|tendra vigencia) hasta el " + _DATE, remainder)
        duration = re.fullmatch(r",? (?:y (?:estara vigente|tendra vigencia) )?(?:durante|por) (\d{1,4}) dias naturales", remainder)
        if until:
            last = _date(until.groups())
        elif duration:
            last = start + timedelta(days=int(duration[1]) - 1)
        else:
            return None
        return Window(start, last) if start <= last else None
    except (ValueError, OverflowError):
        return None
