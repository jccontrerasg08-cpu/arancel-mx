"""The published Atom feed lists every DOF instrument of /changes and can be discovered and served."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "src" / "arancel_mx" / "api" / "static" / "site"
FEED = SITE / "feeds" / "dof-changes.xml"
ORIGIN = "https://arancel-mx.vercel.app"
ATOM = "{http://www.w3.org/2005/Atom}"


def _feed() -> ET.Element:
    return ET.parse(FEED).getroot()  # noqa: S314 - repository-generated file, not untrusted input


def _instruments() -> list[dict]:
    return json.loads((ROOT / "frontend" / "src" / "dof-changes.json").read_text(encoding="utf-8"))["instruments"]


def test_feed_is_atom_with_self_link_and_the_newest_dof_date_as_updated() -> None:
    feed = _feed()
    assert feed.tag == f"{ATOM}feed"
    assert feed.findtext(f"{ATOM}id") == f"{ORIGIN}/feeds/dof-changes.xml"
    links = {link.get("rel"): link.get("href") for link in feed.findall(f"{ATOM}link")}
    assert links == {"self": f"{ORIGIN}/feeds/dof-changes.xml", "alternate": f"{ORIGIN}/changes"}
    assert feed.findtext(f"{ATOM}author/{ATOM}name") == "arancel-mx"
    updated = [datetime.fromisoformat(entry.findtext(f"{ATOM}updated") or "") for entry in feed.findall(f"{ATOM}entry")]
    assert datetime.fromisoformat(feed.findtext(f"{ATOM}updated") or "") == max(updated)
    assert "DOF" in (feed.findtext(f"{ATOM}subtitle") or "")


def test_feed_has_one_entry_per_instrument_newest_first_with_page_and_pdf_links() -> None:
    entries = _feed().findall(f"{ATOM}entry")
    instruments = {item["id"]: item for item in _instruments()}
    ids = [entry.findtext(f"{ATOM}id") or "" for entry in entries]
    assert len(ids) == len(set(ids)) == len(instruments)
    assert {value.removeprefix(f"{ORIGIN}/changes/") for value in ids} == set(instruments)
    dates = [entry.findtext(f"{ATOM}published") for entry in entries]
    assert dates == sorted(dates, reverse=True)
    for entry in entries:
        instrument = instruments[(entry.findtext(f"{ATOM}id") or "").rsplit("/", 1)[1]]
        assert entry.findtext(f"{ATOM}title") == instrument["title"]
        assert entry.findtext(f"{ATOM}published") == f"{instrument['dof_date']}T00:00:00-06:00"
        links = {link.get("rel"): link.get("href") for link in entry.findall(f"{ATOM}link")}
        assert links["alternate"] == f"{ORIGIN}/changes/{instrument['id']}"
        assert links.get("related") == instrument["pdf"]
        summary = entry.findtext(f"{ATOM}summary") or ""
        assert summary.startswith(f"Publicado en el DOF el {instrument['dof_date']}.")
        assert summary.endswith("Consulta el DOF para efectos legales.")


def test_changes_page_announces_the_feed_and_vercel_serves_it_as_atom() -> None:
    html = (SITE / "changes.html").read_text(encoding="utf-8")
    assert '<link rel="alternate" type="application/atom+xml" title="Cambios del DOF a la Tarifa" href="/feeds/dof-changes.xml" />' in html
    assert not re.search(r'application/atom\+xml', (SITE / "index.html").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    rule = next(rule for rule in config["headers"] if rule["source"] == "/feeds/(.*)\\.xml")
    values = {header["key"]: header["value"] for header in rule["headers"]}
    assert values["Content-Type"] == "application/atom+xml; charset=utf-8"
    for rewrite in config["rewrites"]:
        assert not re.fullmatch(rewrite["source"].replace(":path*", ".*"), "/feeds/dof-changes.xml"), rewrite
