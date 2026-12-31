"""Read-only MCP server (stdio) over the published static API ``/data/v1``.

``arancel-mx mcp`` lets an AI agent on the user's own machine query the published release: ``info``, ``lookup``,
``search`` and ``provenance``; ``mcp_sources`` adds DOF notes and wiki articles (``dof_buscar``, ``dof_nota``,
``wiki_buscar``, ``wiki_leer``). It runs locally, holds no keys and writes nothing. It reads the same public files as
the website, over HTTPS:

* it serves only a release whose ``meta.json`` says ``release_verified: true``, with ``manifest.json`` for the same
  ``dataset_version``;
* it fetches only files listed in that manifest, and refuses any whose SHA-256 differs from it;
* it checks for a newer release every ``REFRESH_SECONDS``, and at once when a file no longer matches the manifest it
  holds, so a server left running follows the published release;
* every answer carries ``dataset_version``, the record's sources (``provenance``) and ``legal_certification``
  (``not_certified``): the data are technical, and the DOF is the authoritative publication.

The protocol is JSON-RPC 2.0, one message per line on stdin/stdout (MCP stdio transport), written by hand so the
package needs no new dependency. Nothing here calls a language model.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
import hashlib
import io
import json
from pathlib import Path
import time
from typing import IO, Any
import urllib.error
import urllib.request

from arancel_mx import __version__
from arancel_mx import mcp_sources
from arancel_mx.consumer.errors import QueryError, RecordNotFoundError
from arancel_mx.static_api import StaticApi

DEFAULT_BASE_URL = "https://arancel-mx.vercel.app/data/v1"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_SEARCH = 20
REFRESH_SECONDS = 300.0
NOTICE = (
    "Datos técnicos de una release publicada, no certificados jurídicamente (legal_certification: not_certified). "
    "is_current describe la release observada, no una vigencia jurídica. El DOF es la publicación oficial: cita "
    "dataset_version y la fuente de provenance, y remite al DOF para una operación real."
)

Fetch = Callable[[str], bytes | None]


def http_fetch(url: str) -> bytes | None:
    """The bytes at ``url``, or None on HTTP 404."""
    try:
        with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310 - https URL of the public site
            content: bytes = response.read()
        return content
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


class ReleaseMismatchError(ValueError):
    """A published file differs from the manifest held in memory: usually a newer release replaced it."""


class VerifiedRelease(StaticApi):
    """The static API of the published release, each file checked against its manifest before use."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, fetch: Fetch = http_fetch) -> None:
        super().__init__(Path())  # the root is never read: _json fetches every file from base_url
        self.base_url = base_url.rstrip("/")
        self._fetch = fetch
        self.manifest = self._load("manifest.json")
        self.meta = self._json("meta.json")
        if not isinstance(self.meta, dict) or self.meta.get("release_verified") is not True:
            raise ValueError("la release publicada no está verificada (release_verified no es true): no se sirve")
        if self.meta.get("dataset_version") != self.manifest.get("dataset_version"):
            raise ValueError("meta.json y manifest.json no son de la misma release: no se sirve")

    def _load(self, name: str) -> Any:
        content = self._fetch(f"{self.base_url}/{name}")
        if content is None:
            raise ValueError(f"{self.base_url}/{name} no existe")
        return json.loads(content)

    def _json(self, name: str) -> Any:
        if name not in self._cache:
            expected = self.manifest["files"].get(name)
            if expected is None:  # never fetch a path the release does not list
                self._cache[name] = None
                return None
            content = self._fetch(f"{self.base_url}/{name}")
            if content is None:
                raise ReleaseMismatchError(f"{name} está en el manifiesto pero no se publicó")
            if hashlib.sha256(content).hexdigest() != expected["sha256"]:
                raise ReleaseMismatchError(f"{name} no coincide con el SHA-256 del manifiesto: no se usa")
            self._cache[name] = json.loads(content)
        return self._cache[name]

    def envelope(self, result: Any, provenance: Any) -> dict[str, Any]:
        return {
            "dataset_version": self.meta["dataset_version"],
            "dataset_tag": self.meta.get("dataset_tag"),
            "release_verified": True,
            "legal_certification": self.meta.get("legal_certification"),
            "notice": NOTICE,
            "source": self.base_url,
            "result": result,
            "provenance": provenance,
        }


def _record(item: Any) -> dict[str, Any]:
    data: dict[str, Any] = item.model_dump(mode="json")
    return data


def _code_argument(arguments: dict[str, Any]) -> str:
    code = arguments.get("code")
    if not isinstance(code, str) or not code.strip():
        raise QueryError("code es obligatorio: una fracción de 8 dígitos o un NICO de 10, con o sin puntos")
    return code


def _code_schema() -> dict[str, Any]:
    return {"type": "object", "properties": {"code": {"type": "string", "description": "Código, p. ej. 0101.21.01"}},
            "required": ["code"], "additionalProperties": False}


TOOLS = [
    {"name": "info", "description": "Release publicada de arancel-mx: versión, integridad y estado de certificación.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "lookup", "description": "Registro de un código (capítulo, partida, subpartida, fracción o NICO) con "
     "sus tasas IGI/IGE y sus fuentes. Es la tasa general: una exención de la canasta básica se consulta con "
     "canasta.", "inputSchema": _code_schema()},
    {"name": "search", "description": f"Busca por código o descripción; hasta {MAX_SEARCH} resultados, cada uno con "
     "sus fuentes.", "inputSchema": {
         "type": "object", "additionalProperties": False, "required": ["text"],
         "properties": {"text": {"type": "string"},
                        "limit": {"type": "integer", "minimum": 1, "maximum": MAX_SEARCH, "default": 10}}}},
    {"name": "provenance", "description": "Documentos fuente de un código: autoridad, URL, SHA-256 y fechas.",
     "inputSchema": _code_schema()},
]
for _tool in TOOLS:
    _tool["annotations"] = {"readOnlyHint": True, "openWorldHint": False}
for _tool in mcp_sources.TOOLS:
    _tool["annotations"] = {"readOnlyHint": True, "openWorldHint": True}
TOOLS += mcp_sources.TOOLS


def call_tool(release: VerifiedRelease, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "info":
        keys = ("dataset_tag", "dataset_version", "package_version", "schema_version", "level_counts", "nom_status")
        return release.envelope({key: release.meta.get(key) for key in keys},
                                f"{release.base_url}/provenance/{{capítulo}}.json")
    if name == "lookup":
        code = _code_argument(arguments)
        return release.envelope(_record(release.lookup(code)), [_record(p) for p in release.provenance(code)])
    if name == "provenance":
        code = _code_argument(arguments)
        sources = [_record(p) for p in release.provenance(code)]
        return release.envelope(sources, sources)
    if name == "search":
        text, limit = arguments.get("text"), arguments.get("limit", 10)
        if not isinstance(text, str):
            raise QueryError("text es obligatorio")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_SEARCH:
            raise QueryError(f"limit debe ser un entero de 1 a {MAX_SEARCH}")
        hits = release.search(text, limit=limit)
        return release.envelope(
            [{"record": _record(hit.record), "score": hit.score, "match_kind": hit.match_kind} for hit in hits],
            {hit.record.code: [_record(p) for p in release.provenance(hit.record.code)] for hit in hits},
        )
    raise QueryError(f"herramienta desconocida: {name}")


class Server:
    """Answers MCP messages. The release is opened (and verified) on the first tariff tool call, then kept current."""

    def __init__(self, open_release: Callable[[], VerifiedRelease], sources: mcp_sources.Sources | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._open = open_release
        self._clock = clock
        self._checked_at = 0.0
        self._release: VerifiedRelease | None = None
        self._sources = sources if sources is not None else mcp_sources.Sources(http_fetch)

    def _reopen(self) -> VerifiedRelease:
        self._release = self._open()
        self._checked_at = self._clock()
        return self._release

    def _current(self) -> VerifiedRelease:
        held = self._release
        if held is None:
            return self._reopen()
        if self._clock() - self._checked_at < REFRESH_SECONDS:
            return held
        self._checked_at = self._clock()
        try:
            latest = self._open()
        except (OSError, ReleaseMismatchError):
            return held  # the site is unreachable or mid-publication: keep the last verified release
        except ValueError:
            self._release = None  # the site now publishes a release that must not be served
            raise
        if latest.manifest != held.manifest:
            self._release = held = latest
        return held

    def _tariff(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            return call_tool(self._current(), name, arguments)
        except ReleaseMismatchError:
            return call_tool(self._reopen(), name, arguments)  # once: a second mismatch is an error, never served

    def handle(self, message: Any) -> dict[str, Any] | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return _error(message.get("id") if isinstance(message, dict) else None, -32600, "solicitud inválida")
        if "id" not in message:
            return None  # a notification (e.g. notifications/initialized): no answer
        ident, method, params = message["id"], message["method"], message.get("params") or {}
        if method == "initialize":
            requested = params.get("protocolVersion") if isinstance(params, dict) else None
            return _result(ident, {
                "protocolVersion": requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "arancel-mx", "version": __version__},
                "instructions": NOTICE,
            })
        if method == "ping":
            return _result(ident, {})
        if method == "tools/list":
            return _result(ident, {"tools": TOOLS})
        if method == "tools/call":
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                return _error(ident, -32602, "tools/call necesita name")
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                return _error(ident, -32602, "arguments debe ser un objeto")
            try:
                if params["name"] in mcp_sources.SOURCES:
                    payload = mcp_sources.call(self._sources, params["name"], arguments)
                else:
                    payload = self._tariff(params["name"], arguments)
            except (QueryError, RecordNotFoundError, ValueError, OSError, KeyError, TypeError) as error:
                return _result(ident, {"content": [{"type": "text", "text": f"error: {error}"}], "isError": True})
            text = json.dumps(payload, ensure_ascii=False)
            return _result(ident, {"content": [{"type": "text", "text": text}], "structuredContent": payload})
        return _error(ident, -32601, f"método no soportado: {method}")


def _result(ident: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def _error(ident: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


def serve(lines: Iterable[str], out: IO[str], server: Server) -> None:
    for line in lines:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            answer: dict[str, Any] | None = _error(None, -32700, "JSON inválido")
        else:
            answer = server.handle(message)
        if answer is not None:
            out.write(json.dumps(answer, ensure_ascii=False) + "\n")
            out.flush()


def main(base_url: str = DEFAULT_BASE_URL) -> int:
    import sys

    # MCP is UTF-8, but Windows opens pipes in the system code page (cp1252).
    for stream, errors in ((sys.stdin, "replace"), (sys.stdout, "backslashreplace")):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors=errors)
    serve(sys.stdin, sys.stdout, Server(lambda: VerifiedRelease(base_url)))
    return 0
