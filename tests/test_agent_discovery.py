"""Static files that let an agent find the data without scraping: DCAT catalog, RFC 9727 API catalog, Link header."""

from __future__ import annotations

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "src" / "arancel_mx" / "api" / "static" / "site"
ORIGIN = "https://arancel-mx.vercel.app"
RELEASE_DOWNLOAD = "https://github.com/jccontrerasg08-cpu/arancel-mx/releases/latest/download/"


def _headers(source: str) -> dict[str, str]:
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    rule = next(rule for rule in config["headers"] if rule["source"] == source)
    return {header["key"]: header["value"] for header in rule["headers"]}


def _routes() -> set[str]:
    source = (ROOT / "frontend" / "src" / "routes.js").read_text(encoding="utf-8")
    return set(re.findall(r"path: '([^']+)'", source))


def _ids(node: object) -> list[str]:
    if isinstance(node, dict):
        found = [node["@id"]] if isinstance(node.get("@id"), str) else []
        return found + [value for item in node.values() for value in _ids(item)]
    if isinstance(node, list):
        return [value for item in node for value in _ids(item)]
    return []


def test_dcat_catalog_describes_the_tariff_and_points_only_to_real_places() -> None:
    catalog = json.loads((SITE / "catalog.jsonld").read_text(encoding="utf-8"))

    assert catalog["@type"] == "dcat:Catalog"
    assert catalog["@context"]["dcat"] == "http://www.w3.org/ns/dcat#"
    assert "no es una certificación jurídica" in catalog["dct:description"]
    assert "Diario Oficial de la Federación" in catalog["dct:description"]
    datasets = {dataset["@id"].split("#")[1]: dataset for dataset in catalog["dcat:dataset"]}
    assert set(datasets) == {"tarifa", "cambios-dof"}
    downloads = [item["dcat:downloadURL"]["@id"] for item in datasets["tarifa"]["dcat:distribution"] if "dcat:downloadURL" in item]
    assert {url.removeprefix(RELEASE_DOWNLOAD) for url in downloads} >= {"arancel_mx.csv", "arancel_mx.json", "SHA256SUMS", "manifest.json"}

    for url in _ids(catalog):
        if url.startswith(RELEASE_DOWNLOAD) or url.startswith(("http://www.w3.org/", "http://publications.europa.eu/", "https://www.apache.org/")):
            continue
        assert url.startswith(ORIGIN + "/"), f"{url} leaves the public site"
        path = url.removeprefix(ORIGIN).split("#")[0]
        assert path in _routes() or path in {"/catalog.jsonld", "/data/v1/", "/data/v1/openapi.json", "/feeds/dof-changes.xml"}, path


def test_api_catalog_is_an_rfc9727_linkset_served_with_its_media_type() -> None:
    linkset = json.loads((SITE / ".well-known" / "api-catalog").read_text(encoding="utf-8"))["linkset"]

    assert len(linkset) == 1
    entry = linkset[0]
    assert entry["anchor"] == ORIGIN + "/data/v1/"
    assert entry["service-desc"] == [{"href": ORIGIN + "/data/v1/openapi.json", "type": "application/json"}]
    assert {link["href"] for link in entry["describedby"]} == {ORIGIN + "/llms.txt", ORIGIN + "/catalog.jsonld"}
    assert (SITE / "llms.txt").is_file()
    assert _headers("/.well-known/api-catalog")["Content-Type"].startswith("application/linkset+json")
    assert _headers("/catalog.jsonld")["Content-Type"] == "application/ld+json; charset=utf-8"


def test_home_announces_the_discovery_files_in_a_link_header() -> None:
    link = _headers("/")["Link"]

    assert '</.well-known/api-catalog>; rel="api-catalog"' in link
    assert '</llms.txt>; rel="describedby"; type="text/plain"' in link
    assert '</catalog.jsonld>; rel="describedby"; type="application/ld+json"' in link


def test_robots_keeps_crawling_open_and_states_search_and_ai_input_signals() -> None:
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")

    assert "Allow: /" in robots
    assert "search=yes, ai-input=yes" in robots
    # Lighthouse marks robots.txt invalid (SEO below its floor) on any directive it does not know, so the
    # signals travel as a comment and every live line is a standard directive.
    for line in robots.splitlines():
        if line and not line.startswith("#"):
            assert line.split(":", 1)[0] in {"User-agent", "Allow", "Disallow", "Sitemap"}, line
    assert "ai-train" not in robots  # training preference is the owner's decision, not set here
