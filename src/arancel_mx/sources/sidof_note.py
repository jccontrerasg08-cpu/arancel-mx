"""Identify and verify SIDOF note captures for signed editions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

SIDOF_NOTE_EVIDENCE_SEPARATOR = " | SHA-256 ficha SIDOF="

_SIDOF_EDITION_PDF = re.compile(r"/dof/sidof/documentos/pdf/([0-9]+)/?")
_SIDOF_NEWSLETTER = re.compile(
    r"/notas/getNewsletter/([0-9]{2}-[0-9]{2}-[0-9]{4})/(Matutina|Vespertina|Extraordinaria)/([0-9]+)/?"
)
_SIDOF_NOTE_DOCUMENT = re.compile(r"/notas/docFuente/([0-9]+)/?")


def sidof_edition(source_url: str) -> tuple[str, tuple[str, str, str] | None] | None:
    """Identify a full SIDOF edition URL and its optional newsletter metadata."""
    parsed = urlsplit(source_url)
    edition_pdf = _SIDOF_EDITION_PDF.fullmatch(parsed.path)
    newsletter = _SIDOF_NEWSLETTER.fullmatch(parsed.path)
    if (
        (parsed.hostname == "sidofqa.segob.gob.mx" and edition_pdf is None)
        or (parsed.path.startswith("/notas/getNewsletter/") and newsletter is None)
    ):
        raise ValueError("SIDOF edition URL must identify the official PDF")
    if (edition_pdf or newsletter) and (
        parsed.scheme != "https"
        or parsed.hostname not in {"sidof.segob.gob.mx", "sidofqa.segob.gob.mx", "dof.gob.mx"}
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("SIDOF edition URL must identify an official HTTPS host")
    if edition_pdf:
        return edition_pdf[1], None
    if newsletter:
        return newsletter[3], (newsletter[1], newsletter[2], newsletter[3])
    return None


class _SidofNoteLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.note_ids: set[int] = set()
        self.editions: set[tuple[str, str, str]] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a" or not (href := dict(attrs).get("href")):
            return
        target = urlsplit(urljoin("https://sidof.segob.gob.mx/", href))
        if (target.scheme, target.netloc) != ("https", "sidof.segob.gob.mx"):
            return
        if match := _SIDOF_NOTE_DOCUMENT.fullmatch(target.path):
            self.note_ids.add(int(match[1]))
        if match := _SIDOF_NEWSLETTER.fullmatch(target.path):
            self.editions.add((match[1], match[2], match[3]))


@dataclass(frozen=True)
class VerifiedSidofNote:
    sha256: str
    edition_id: int
    edition_name: str


def read_verified_sidof_note(
    path: Path, expected_sha256: str, *, note_id: int, published_at: str, edition_id: str,
    newsletter: tuple[str, str, str] | None,
) -> VerifiedSidofNote:
    """Verify the captured note bytes, document identity, and edition link."""
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if digest != expected_sha256:
        raise ValueError("SIDOF note HTML does not match the expected SHA-256")
    links = _SidofNoteLinks()
    links.feed(content.decode("utf-8"))
    links.close()
    if links.note_ids != {note_id}:
        raise ValueError("SIDOF note identity differs from the requested note")
    if len(links.editions) != 1:
        raise ValueError("SIDOF note does not identify one official edition")
    edition, = links.editions
    if (
        edition[0] != date.fromisoformat(published_at).strftime("%d-%m-%Y")
        or edition[2] != edition_id
        or (newsletter is not None and edition != newsletter)
    ):
        raise ValueError("SIDOF note edition differs from the requested PDF or publication date")
    return VerifiedSidofNote(digest, int(edition[2]), edition[1])


def verify_sidof_note(
    path: Path, expected_sha256: str, *, note_id: int, published_at: str, edition_id: str,
    newsletter: tuple[str, str, str] | None,
) -> str:
    """Return the digest of the verified SIDOF note capture."""
    return read_verified_sidof_note(
        path, expected_sha256, note_id=note_id, published_at=published_at, edition_id=edition_id,
        newsletter=newsletter,
    ).sha256
