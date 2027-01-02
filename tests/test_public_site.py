from __future__ import annotations

import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "src" / "arancel_mx" / "api" / "static" / "site"


def test_vercel_deploys_the_standalone_public_site() -> None:
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))

    assert config["framework"] is None
    assert config["outputDirectory"] == "src/arancel_mx/api/static/site"
    assert "installCommand" not in config
    assert "buildCommand" not in config
    assert "crons" not in config
    assert "functions" not in config
    assert config["rewrites"] == [
        {"source": "/trade", "destination": "/trade.html"},
        {"source": "/trade-analytics", "destination": "/trade-analytics.html"},
        {
            "source": "/data/v1/:path*",
            "destination": "https://jccontrerasg08-cpu.github.io/arancel-mx/v1/:path*",
        },
        {"source": "/(app(?:/.*)?|chapters|changes(?:/.*)?|data|learn|moa|wiki|glossary|trade-context|maps|documentation|trust|records|features|releases|release-analytics|community)", "destination": "/"},
    ]
    assert config["redirects"] == [
        {"source": "/v1/meta", "destination": "/data/v1/meta.json", "permanent": True},
        {"source": "/v1/sections", "destination": "/data/v1/sections.json", "permanent": True},
        {"source": "/v1/chapters", "destination": "/data/v1/chapters.json", "permanent": True},
        {"source": "/v1", "destination": "/documentation", "permanent": True},
        {"source": "/v1/:path*", "destination": "/documentation", "permanent": True},
        {"source": "/docs", "destination": "/documentation", "permanent": True},
        {"source": "/docs/:path*", "destination": "/documentation", "permanent": True},
        {"source": "/pricing", "destination": "/releases", "permanent": True},
        {"source": "/analytics", "destination": "/release-analytics", "permanent": True},
        {"source": "/product", "destination": "/app", "permanent": True},
        {"source": "/explorer", "destination": "/app", "permanent": True},
        {"source": "/moa-guide", "destination": "/moa", "permanent": True},
    ]
    assert "fastapicloud.dev" not in json.dumps(config)


def test_vercel_cache_policy_only_marks_hashed_bundles_immutable() -> None:
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))

    cache_rules = [
        rule
        for rule in config["headers"]
        if rule["source"] not in {"/(.*)", "/v1(.*)", "/", "/.well-known/api-catalog", "/catalog.jsonld"}
    ]
    assert cache_rules == [
        {
            "source": "/assets/index-(.*)",
            "headers": [
                {
                    "key": "Cache-Control",
                    "value": "public, max-age=31536000, immutable",
                }
            ],
        },
        {
            "source": "/assets/((?!index-).*)",
            "headers": [
                {
                    "key": "Cache-Control",
                    "value": "public, max-age=0, must-revalidate",
                }
            ],
        },
        {
            "source": "/feeds/(.*)\\.xml",
            "headers": [
                {"key": "Content-Type", "value": "application/atom+xml; charset=utf-8"},
                {"key": "Cache-Control", "value": "public, max-age=0, must-revalidate"},
            ],
        },
    ]


def test_public_site_serves_the_react_shell_with_canonical_brand_assets() -> None:
    index = (SITE / "index.html").read_text(encoding="utf-8")
    logo = (SITE / "assets" / "arancel-mx-logo.svg").read_text(encoding="utf-8")

    assert (SITE / "favicon.svg").is_file()
    assert (SITE / "assets" / "arancel-mx-mark.svg").is_file()
    assert (SITE / "assets" / "arancel-mx-logo.svg").is_file()
    assert '<div id="root"></div>' in index
    match = re.search(r'/assets/(index-[a-f0-9]{12}\.js)', index)
    assert match is not None
    assert (SITE / "assets" / match.group(1)).is_file()
    assert 'type="module"' in index

    assert "/assets/hub-search.css" not in index
    assert "/assets/hub-search.js" not in index
    assert "data-arancel-hub-search" not in index
    assert "/assets/site-brand.css" in index
    assert '<link rel="icon" type="image/svg+xml" href="/favicon.svg" />' in index
    assert "/assets/site-bridge.js" in index
    assert "/assets/hub-interactions.js" in index
    assert "const legacyRoute" in index
    assert index.index("const legacyRoute") < index.index('type="module"')

    assert "manus-runtime" not in index
    assert "/__manus__/debug-collector.js" not in index
    assert "manus-analytics.com" not in index

    # The identity approved in January 2027 ("con franjas") is flat: the lock and the
    # document in navy ink, framed by the green and red stripes of the flag, with a green
    # verification check. Flat fills keep it sharp at favicon size and in both themes.
    assert "#10264B" in logo
    assert "#008A5B" in logo
    assert "#CE1126" in logo
    assert "linearGradient" not in logo
    assert "filter" not in logo
    assert ">arancel<" in logo


def test_public_site_interactions_link_results_to_verified_record_data() -> None:
    interactions = (SITE / "assets" / "hub-interactions.js").read_text(encoding="utf-8")

    assert "Inspect verified record" in interactions
    assert "/v1/lookup/" in interactions
    assert "/v1/codes/" in interactions
    assert "displayValue" in interactions
    assert "unit_name" in interactions
    assert "data-arancel-record-panel" in interactions


def test_public_site_does_not_declare_a_vercel_fastapi_entrypoint() -> None:
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

    assert "[tool.vercel]" not in project
    assert "[tool.fastapi]" in project


def test_public_site_bridge_keeps_current_release_and_route_aliases() -> None:
    bridge = (SITE / "assets" / "site-bridge.js").read_text(encoding="utf-8")

    assert "fetch('/data/v1/meta.json'" in bridge
    assert "['/moa-guide', '/moa']" in bridge
    assert "['/product', '/app']" in bridge
    assert ".release-window code" in bridge
    assert r"data-\d{4}" in bridge
    assert "document.addEventListener('DOMContentLoaded'" in bridge
    assert "new MutationObserver(applyPublicSiteBridge)" not in bridge
    assert "window.setInterval" in bridge
    assert "attempts >= 12" in bridge
    assert "currentReleasePattern" not in bridge
    assert "node.nodeValue.replace(currentReleasePattern" not in bridge


def test_v1_retirement_record_matches_vercel_json_and_decision_0002() -> None:
    """Keep the /v1 retirement record aligned with vercel.json and decision 0002."""

    runbook = (ROOT / "docs" / "operations" / "v1-sunset.md").read_text(encoding="utf-8")
    vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))

    assert "retirada" in runbook
    assert "2026-11-20" in runbook
    assert "/data/v1/records/{hs2}.json" in runbook
    for source in ("/v1/meta", "/v1/sections", "/v1/chapters"):
        assert source in runbook
        assert any(rule["source"] == source for rule in vercel["redirects"])


def test_trade_desk_publishes_a_visual_source_atlas_with_accessible_flags() -> None:
    trade = (SITE / "trade.html").read_text(encoding="utf-8")
    style = (SITE / "assets" / "trade-desk.css").read_text(encoding="utf-8")

    assert 'data-testid="trade-visual-atlas"' in trade
    assert 'data-testid="trade-partner-flags"' in trade
    assert 'src="/assets/flags/mx.svg"' in trade
    assert 'src="/assets/flags/us.svg"' in trade
    assert 'src="/assets/flags/ca.svg"' in trade
    assert 'alt="Bandera de México"' in trade
    assert 'alt="Bandera de Estados Unidos"' in trade
    assert 'alt="Bandera de Canadá"' in trade
    assert 'visuals/trade-route-atlas.jpg' in style
    assert 'visuals/evidence-ledger.jpg' in trade

    for relative_path in (
        "assets/visuals/trade-route-atlas.jpg",
        "assets/visuals/evidence-ledger.jpg",
        "assets/flags/mx.svg",
        "assets/flags/us.svg",
        "assets/flags/ca.svg",
        "assets/flags/NOTICE",
    ):
        assert (SITE / relative_path).is_file()


def test_visual_atlas_docs_do_not_claim_unimplemented_flag_attributes() -> None:
    atlas = (ROOT / "docs" / "visual-atlas.md").read_text(encoding="utf-8")

    assert "`srcset`" not in atlas
    assert "`alt` específico por país, `src` explícito y dimensiones reservadas" in atlas


def test_vercel_applies_safe_defensive_headers_to_public_documents() -> None:
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    document_headers = next(rule["headers"] for rule in config["headers"] if rule["source"] == "/(.*)")
    values = {header["key"]: header["value"] for header in document_headers}

    assert values["X-Content-Type-Options"] == "nosniff"
    assert values["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert values["Permissions-Policy"] == "geolocation=(), microphone=(), camera=()"
    assert values["X-Frame-Options"] == "DENY"
    assert values["Strict-Transport-Security"] == "max-age=63072000; includeSubDomains; preload"


def test_csp_allows_every_inline_script_and_handler_the_site_ships() -> None:
    """Changing an inline script or handler without updating its hash in vercel.json must fail here, not in
    browsers, where the enforced policy would block it. The policy was enforced only after a preview deployment
    showed no violations on 21 routes, including Vercel's own insights scripts."""

    import base64
    import hashlib

    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    document_headers = next(rule["headers"] for rule in config["headers"] if rule["source"] == "/(.*)")
    keys = {header["key"] for header in document_headers}
    assert "Content-Security-Policy-Report-Only" not in keys
    policy = {header["key"]: header["value"] for header in document_headers}["Content-Security-Policy"]
    directives = dict(part.strip().split(" ", 1) for part in policy.split(";") if part.strip())
    script_src = directives["script-src"]

    def allowed(code: str) -> bool:
        digest = base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode()
        return f"'sha256-{digest}'" in script_src

    from html.parser import HTMLParser

    class InlineCode(HTMLParser):
        """Collects inline <script> bodies (any case, any attributes, no src) and on* handler attributes."""

        def __init__(self) -> None:
            super().__init__(convert_charrefs=False)
            self.scripts: list[str] = []
            self.handlers: list[str] = []
            self._inline = False

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            names = {name for name, _ in attrs}
            self.handlers.extend(value or "" for name, value in attrs if name.startswith("on"))
            if tag == "script" and "src" not in names:
                self._inline = True
                self.scripts.append("")

        def handle_endtag(self, tag: str) -> None:
            if tag == "script":
                self._inline = False

        def handle_data(self, data: str) -> None:
            if self._inline:
                self.scripts[-1] += data

    pages = sorted(SITE.glob("*.html"))
    assert pages
    found = 0
    for page in pages:
        parser = InlineCode()
        parser.feed(page.read_text(encoding="utf-8"))
        for code in parser.scripts:
            found += 1
            assert allowed(code), f"inline script in {page.name} is not hashed in the CSP"
        for code in parser.handlers:
            assert "'unsafe-hashes'" in script_src and allowed(code), f"handler {code!r} in {page.name} is not hashed"
    assert found, "no inline scripts found: the parser or the build changed"
    assert "'unsafe-inline'" not in script_src
    assert directives["object-src"] == "'none'"
    assert directives["frame-ancestors"] == "'none'"


def test_maintained_architecture_docs_describe_the_local_public_surface() -> None:
    for relative_path in (
        "docs/project-overview.md",
        "docs/brand.md",
        "docs/consumer-quickstart.md",
    ):
        text = (ROOT / relative_path).read_text(encoding="utf-8")

        assert "/documentation" in text
        assert "runtime FastAPI" not in text
        assert "FastAPI reusable" not in text
        assert "fastapicloud.dev" not in text


def test_trade_desk_follows_the_saved_theme_and_has_dark_styles() -> None:
    html = (SITE / "trade.html").read_text(encoding="utf-8")
    css = (SITE / "assets" / "trade-desk.css").read_text(encoding="utf-8")

    assert html.index("localStorage.getItem('theme')") < html.index("/assets/trade-desk.css"), "the theme is applied before the styles paint"
    assert "dataset.theme" in html
    assert ":root[data-theme='dark']" in css
    for token in ("--trade-paper", "--trade-panel", "--trade-ink", "--trade-line"):
        dark_block = css.split(":root[data-theme='dark'] {", 1)[1].split("}", 1)[0]
        assert token in dark_block, f"{token} has a dark value"


_ROUTE_ALIASES = {"/product", "/moa-guide"}


def _public_routes() -> list[str]:
    source = (ROOT / "frontend" / "src" / "routes.js").read_text(encoding="utf-8")
    return re.findall(r"path: '([^']+)'", source)


def test_every_public_route_is_served_by_vercel_and_the_local_app() -> None:
    from arancel_mx.api.app import _MARKETING_PAGES, _MOVED_PAGES

    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    rewrites = config["rewrites"]
    shell = next(item["source"] for item in rewrites if item["destination"] == "/")
    shell_pattern = re.compile(f"^{shell}$")
    dedicated = {item["source"] for item in rewrites}
    served_locally = set(_MARKETING_PAGES) | {"/app", "/trade", "/trade-analytics"}
    redirected = {item["source"]: item["destination"] for item in config["redirects"]}

    for route in _public_routes():
        if route in _ROUTE_ALIASES:
            assert route in redirected, f"{route} is an alias and must redirect on Vercel"
            assert route in _MOVED_PAGES, f"{route} is an alias and must redirect in the local app"
            continue
        concrete = re.sub(r":[A-Za-z]+", "x", route)
        assert concrete == "/" or concrete in dedicated or shell_pattern.fullmatch(concrete), route
        assert concrete.split("/x")[0] in served_locally or concrete.startswith("/app/"), route


def test_sitemap_lists_each_canonical_route_once_and_no_alias() -> None:
    sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    listed = re.findall(r"<loc>https://arancel-mx\.vercel\.app([^<]*)</loc>", sitemap)
    expected = [
        route
        for route in _public_routes()
        if ":" not in route and route not in _ROUTE_ALIASES
    ]

    assert sorted(listed) == sorted("/" if route == "/" else route for route in expected)
    assert len(listed) == len(set(listed))
    assert "Sitemap: https://arancel-mx.vercel.app/sitemap.xml" in robots


def test_every_static_page_declares_the_svg_icon_so_browsers_do_not_request_favicon_ico() -> None:
    for page in ("index.html", "trade.html", "404.html"):
        html = (SITE / page).read_text(encoding="utf-8")
        assert re.search(r'<link rel="icon"[^>]*href="/favicon\.svg"', html), f"{page} has no icon link"


def test_trade_desk_links_only_real_pages_and_shares_the_site_groups() -> None:
    html = (SITE / "trade.html").read_text(encoding="utf-8")
    hrefs = re.findall(r'href="(/[^"#?]*)"', html)

    assert '"/docs"' not in html, "/docs is Swagger in the local app and a redirect on Vercel; link /documentation"
    nav = html.split('class="trade-nav__actions"', 1)[1].split("</div>", 1)[0]
    assert re.findall(r'href="(/[a-z-]+)"', nav) == ["/app", "/learn", "/data", "/trust", "/trade"]
    for href in hrefs:
        if href.startswith("/assets/") or href in {"/favicon.svg"}:
            continue
        assert href in {"/", "/app", "/learn", "/data", "/trust", "/trade", "/documentation", "/trade-context", "/moa", "/wiki", "/glossary", "/records", "/changes"}, f"unexpected internal link {href}"


def test_every_public_page_shares_with_a_png_card_that_exists() -> None:
    card = SITE / "assets" / "arancel-mx-social.png"
    data = card.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(data[16:20], "big") == 1280 and int.from_bytes(data[20:24], "big") == 640

    pages = sorted(path for path in SITE.glob("*.html") if path.name != "404.html")
    assert pages
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert (
            '<meta property="og:image" content="https://arancel-mx.vercel.app/assets/arancel-mx-social.png"' in html
        ), page.name
        assert '<meta name="twitter:card" content="summary_large_image"' in html, page.name
        assert '<meta name="twitter:image" content="https://arancel-mx.vercel.app/assets/arancel-mx-social.png"' in html, page.name


def test_llms_txt_links_only_real_routes_and_files_and_warns_that_data_is_not_certified() -> None:
    from arancel_mx.static_openapi import build_static_openapi

    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    # "/records/{chapter}.json" -> ^/records/[^/]+\.json$
    data_paths = [re.compile("^" + re.sub(r"\\\{[^}]+\\\}", "[^/]+", re.escape(path)) + "$") for path in build_static_openapi()["paths"]]
    links = re.findall(r"https?://[^)\s`]+", text) + ["https://arancel-mx.vercel.app" + path for path in re.findall(r"`(/data/v1/[^`]+)`", text)]

    assert links
    for link in links:
        assert link.startswith("https://arancel-mx.vercel.app/"), f"{link} leaves the public site"
        path = link.removeprefix("https://arancel-mx.vercel.app")
        if path.startswith("/data/v1/"):
            file = path.removeprefix("/data/v1").replace("{capítulo}", "01")
            assert any(pattern.match(file) for pattern in data_paths), f"{path} is not in the static OpenAPI contract"
        else:
            assert path in _public_routes(), f"{path} is not a public route"
    for rule in ("no certificada jurídicamente", "dataset_version", "generated_at", "SHA-256", "legal_certification.status", "el DOF es la publicación oficial"):
        assert rule in text, f"llms.txt lost the citation rule: {rule}"
    assert "vigente en sentido jurídico" in text
