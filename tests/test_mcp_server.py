"""The stdio MCP server answers from a verified release only, and every answer says what it is."""

from __future__ import annotations

from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any
import urllib.error

import pytest

from arancel_mx import mcp_server
from arancel_mx.static_api import build_static_api
from tests.consumer.conftest import create_consumer_duckdb

BASE = "https://example.test/data/v1"


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    root = tmp_path / "static"
    build_static_api(create_consumer_duckdb(tmp_path / "fixture.duckdb"), root, dataset_tag="data-2026.08.11",
                     release_verified=True, generated_at=datetime(2026, 8, 11, tzinfo=timezone.utc))
    return root


def _fetcher(root: Path, calls: list[str] | None = None, override: dict[str, bytes] | None = None):
    def fetch(url: str) -> bytes | None:
        assert url.startswith(BASE + "/")
        name = url.removeprefix(BASE + "/")
        if calls is not None:
            calls.append(name)
        if override and name in override:
            return override[name]
        path = root / name
        return path.read_bytes() if path.is_file() else None
    return fetch


def _server(root: Path, **kwargs: Any) -> mcp_server.Server:
    return mcp_server.Server(lambda: mcp_server.VerifiedRelease(BASE, _fetcher(root, **kwargs)))


def _call(server: mcp_server.Server, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    answer = server.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                            "params": {"name": name, "arguments": arguments or {}}})
    assert answer is not None and answer["id"] == 7
    return answer["result"]


def _a_code(root: Path) -> str:
    records = json.loads(next((root / "records").glob("*.json")).read_text(encoding="utf-8"))
    return next(item["code"] for item in records if item["level"] == "fraccion8")


def test_handshake_and_tool_list(tree):
    server = _server(tree)
    init = server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t"}}})
    assert init["result"]["protocolVersion"] == "2025-03-26"
    assert init["result"]["capabilities"] == {"tools": {}}
    assert "not_certified" in init["result"]["instructions"]
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
    assert [tool["name"] for tool in tools] == ["info", "lookup", "search", "provenance", "dof_buscar", "dof_nota",
                                                 "canasta", "wiki_buscar", "wiki_leer"]
    assert all(tool["annotations"]["readOnlyHint"] for tool in tools)
    unknown = server.handle({"jsonrpc": "2.0", "id": 3, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}})
    assert unknown["result"]["protocolVersion"] == mcp_server.PROTOCOL_VERSIONS[0]


@pytest.mark.parametrize("tool", ["info", "lookup", "search", "provenance"])
def test_every_answer_carries_version_sources_and_the_certification_warning(tree, tool):
    code = _a_code(tree)
    arguments = {"info": {}, "lookup": {"code": code}, "search": {"text": code}, "provenance": {"code": code}}[tool]
    result = _call(_server(tree), tool, arguments)
    assert "isError" not in result
    payload = result["structuredContent"]
    assert json.loads(result["content"][0]["text"]) == payload
    meta = json.loads((tree / "meta.json").read_text(encoding="utf-8"))
    assert payload["dataset_version"] == meta["dataset_version"]
    assert payload["legal_certification"]["status"] == "not_certified"
    assert "DOF" in payload["notice"] and payload["release_verified"] is True
    assert payload["source"] == BASE and payload["provenance"] is not None


def test_lookup_returns_the_record_and_its_sources(tree):
    code = _a_code(tree)
    payload = _call(_server(tree), "lookup", {"code": code})["structuredContent"]
    assert payload["result"]["code"] == code
    links = json.loads((tree / f"provenance/{code[:2]}.json").read_text(encoding="utf-8"))["links"].get(code, [])
    assert [p["source_document_id"] for p in payload["provenance"]] == [link[0] for link in links]


def test_a_file_that_does_not_match_the_manifest_is_never_served(tree):
    code = _a_code(tree)
    result = _call(_server(tree, override={f"records/{code[:2]}.json": b"[]"}), "lookup", {"code": code})
    assert result["isError"] is True and "SHA-256" in result["content"][0]["text"]


def test_an_unverified_release_is_not_served(tree):
    meta = json.loads((tree / "meta.json").read_text(encoding="utf-8"))
    tampered = json.dumps({**meta, "release_verified": False}).encode()
    manifest = json.loads((tree / "manifest.json").read_text(encoding="utf-8"))
    import hashlib
    manifest["files"]["meta.json"]["sha256"] = hashlib.sha256(tampered).hexdigest()
    server = _server(tree, override={"meta.json": tampered, "manifest.json": json.dumps(manifest).encode()})
    result = _call(server, "info")
    assert result["isError"] is True and "release_verified" in result["content"][0]["text"]


def test_only_files_listed_in_the_manifest_are_fetched(tree):
    calls: list[str] = []
    server = _server(tree, calls=calls)
    result = _call(server, "lookup", {"code": "99999999"})
    assert result["isError"] is True
    manifest = json.loads((tree / "manifest.json").read_text(encoding="utf-8"))
    assert set(calls) <= set(manifest["files"]) | {"manifest.json"}


@pytest.mark.parametrize(("tool", "arguments"), [
    ("lookup", {}), ("search", {"text": "x", "limit": 0}), ("search", {"text": "x", "limit": 21}),
    ("search", {"text": "x", "limit": True}), ("search", {}), ("nope", {}),
])
def test_bad_arguments_are_a_tool_error_not_a_crash(tree, tool, arguments):
    result = _call(_server(tree), tool, arguments)
    assert result["isError"] is True and result["content"][0]["text"].startswith("error: ")


def test_protocol_errors(tree):
    server = _server(tree)
    assert server.handle({"jsonrpc": "2.0", "id": 1, "method": "resources/list"})["error"]["code"] == -32601
    assert server.handle({"id": 1, "method": "ping"})["error"]["code"] == -32600
    assert server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {}})["error"]["code"] == -32602
    assert server.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})["result"] == {}


def test_stdio_loop_answers_one_line_per_request(tree):
    out = io.StringIO()
    lines = [json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}), "",
             json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), "{not json",
             json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "info"}})]
    mcp_server.serve(lines, out, _server(tree))
    answers = [json.loads(line) for line in out.getvalue().splitlines()]
    assert [a.get("id") for a in answers] == [1, None, 2]
    assert answers[1]["error"]["code"] == -32700
    assert answers[2]["result"]["structuredContent"]["legal_certification"]["status"] == "not_certified"


def _publish(tmp_path: Path, tag: str, verified: bool = True) -> Path:
    root = tmp_path / tag
    build_static_api(create_consumer_duckdb(tmp_path / f"{tag}.duckdb"), root, dataset_tag=tag,
                     release_verified=verified, generated_at=datetime(2026, 8, 12, tzinfo=timezone.utc))
    return root


class _Site:
    """A public site whose release can be replaced, or go offline, while the server keeps running."""

    def __init__(self, root: Path) -> None:
        self.root, self.now, self.offline = root, 0.0, False
        self.calls: list[str] = []
        self.server = mcp_server.Server(lambda: mcp_server.VerifiedRelease(BASE, self.fetch), clock=lambda: self.now)

    def fetch(self, url: str) -> bytes | None:
        if self.offline:
            raise urllib.error.URLError("offline")
        return _fetcher(self.root, self.calls)(url)

    def tag(self, tool: str = "info", arguments: dict[str, Any] | None = None) -> str:
        result = _call(self.server, tool, arguments)
        assert "isError" not in result, result["content"][0]["text"]
        return result["structuredContent"]["dataset_tag"]


def test_a_release_published_while_running_does_not_break_lookups(tree, tmp_path):
    site = _Site(tree)
    assert site.tag() == "data-2026.08.11"
    site.root = _publish(tmp_path, "data-2026.08.12")
    code = _a_code(tree)
    # A chapter not loaded yet may differ from the old manifest: force it, since both fixtures hold the same records.
    site.server._release.manifest["files"][f"records/{code[:2]}.json"]["sha256"] = "0" * 64
    assert site.tag("lookup", {"code": code}) == "data-2026.08.12"


def test_a_loaded_release_is_replaced_after_the_refresh_interval(tree, tmp_path):
    site = _Site(tree)
    lookup = ("lookup", {"code": _a_code(tree)})
    assert site.tag(*lookup) == "data-2026.08.11"
    site.root = _publish(tmp_path, "data-2026.08.12")
    site.now = mcp_server.REFRESH_SECONDS - 1
    assert site.tag(*lookup) == "data-2026.08.11"
    site.now = mcp_server.REFRESH_SECONDS
    assert site.tag(*lookup) == "data-2026.08.12"


def test_an_unchanged_release_keeps_its_loaded_files(tree):
    site = _Site(tree)
    code = _a_code(tree)
    site.tag("lookup", {"code": code})
    site.calls.clear()
    site.now = mcp_server.REFRESH_SECONDS
    site.tag("lookup", {"code": code})
    assert sorted(site.calls) == ["manifest.json", "meta.json"]


def test_an_outage_keeps_the_last_verified_release(tree):
    site = _Site(tree)
    lookup = ("lookup", {"code": _a_code(tree)})
    site.tag(*lookup)
    site.offline, site.now = True, mcp_server.REFRESH_SECONDS
    assert site.tag(*lookup) == "data-2026.08.11"


def test_a_running_server_stops_serving_when_the_new_release_is_unverified(tree, tmp_path):
    site = _Site(tree)
    site.tag()
    site.root, site.now = _publish(tmp_path, "data-2026.08.12", verified=False), mcp_server.REFRESH_SECONDS
    for _ in range(2):
        result = _call(site.server, "info")
        assert result["isError"] is True and "release_verified" in result["content"][0]["text"]


def test_a_persistent_mismatch_is_retried_once_and_refused(tree):
    calls: list[str] = []
    code = _a_code(tree)
    name = f"records/{code[:2]}.json"
    result = _call(_server(tree, calls=calls, override={name: b"[]"}), "lookup", {"code": code})
    assert result["isError"] is True and "SHA-256" in result["content"][0]["text"]
    assert calls.count(name) == 2


def test_stdio_is_utf8_whatever_the_system_encoding():
    """Windows opens the pipes in cp1252; MCP requires UTF-8 both ways."""
    script = (
        "from arancel_mx import mcp_server\n"
        "class Echo:\n"
        "    def handle(self, message):\n"
        "        return {'texto': message['texto'], 'largo': len(message['texto'])}\n"
        "mcp_server.Server = lambda *args, **kwargs: Echo()\n"
        "raise SystemExit(mcp_server.main())\n"
    )
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    line = json.dumps({"texto": "burdéganos ≥"}, ensure_ascii=False).encode("utf-8")
    # A byte that is not UTF-8 must not end the session: the next request is still answered.
    done = subprocess.run([sys.executable, "-c", script], input=b"\xff\n" + line + b"\n", capture_output=True,
                          env=env, timeout=60, check=True)
    answers = [json.loads(answer) for answer in done.stdout.decode("utf-8").splitlines()]
    assert answers[0]["error"]["code"] == -32700
    assert answers[1] == {"texto": "burdéganos ≥", "largo": 12}


def test_the_cli_starts_the_server(monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(mcp_server, "main", lambda base_url: seen.append(base_url) or 0)
    from arancel_mx.cli import main
    assert main(["mcp"]) == 0 and seen == [mcp_server.DEFAULT_BASE_URL]
    assert main(["mcp", "--base-url", BASE]) == 0 and seen[-1] == BASE
