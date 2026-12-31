"""DOF notes (dof-diff-lab) and wiki articles (wiki-comercio-exterior-mx) for ``arancel-mx mcp``.

Both are public files, read over HTTPS with no keys:

* **DOF:** ``texto-AAAA-MM/AAAA-MM-DD.jsonl.gz`` from dof-diff-lab's monthly releases, one note per line with its
  official ``dof.gob.mx`` URL and the SHA-256 of its text; a note whose text does not match that hash is dropped.
  ``AAAA-MM-DD.word.jsonl.gz`` holds the text of the notes the DOF page does not carry (taken from their Word file),
  checked the same way and marked ``texto_de: word``. An entry with no title (``kind: seccion``) is the Word of a whole
  section of the DOF index, holding notes that come with their own text: it is skipped, not shown as a note.
  ``AAAA-MM-DD.revision-ia.json`` holds a language model's reading: it is returned only marked ``oficial: false``.
* **Canasta:** the basket exemption list the site shows (``frontend/src/basket-exemptions.json`` on main), each
  entry with its DOF note, line and the SHA-256 of that note's text. A change that starts later carries its date.
* **Wiki:** the published site's ``search/search_index.json`` (page text) and ``assets/data/knowledge-index.json``
  (each curated page's official sources and review status). The wiki explains; it is not a legal source.

Every answer says what it is (information, not legal advice or certification) and where the official text is.
Nothing here calls a language model.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, timedelta
import gzip
import hashlib
import html
import json
import math
import re
from typing import Any
import unicodedata

from arancel_mx.consumer.errors import QueryError
from arancel_mx.consumer.query import _normalize_text

DOF_RELEASES = "https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download"
WIKI_SITE = "https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx"
# The basket list the site shows, as merged to main after review (scripts/build_basket_exemptions.py)
BASKET_URL = "https://raw.githubusercontent.com/jccontrerasg08-cpu/arancel-mx/main/frontend/src/basket-exemptions.json"
MAX_DAYS = 31
MAX_TEXT = 20_000
TOPICS = ("administrative_calendar", "administrative_organization", "data_protection", "electoral", "energy",
          "environment", "financial", "fiscal", "foreign_affairs", "gender", "health", "intellectual_property",
          "intergovernmental", "judicial", "labor", "land", "public_integrity", "public_procurement",
          "religious_affairs", "standards", "trade", "transport", "other")
NOTICE = (
    "Información, no asesoría ni certificación jurídica. La fuente oficial es la publicación en el DOF "
    "(dof.gob.mx) o la de la autoridad que se cita: verifica ahí antes de cualquier operación. Las etiquetas, "
    "fracciones y fechas citadas son coincidencias de reglas, no una calificación jurídica ni de vigencia."
)
AI_LABEL = "Sugerencia de un modelo de lenguaje (dof-diff-lab), no oficial y no es fuente: verifica contra el DOF."

Fetch = Callable[[str], bytes | None]


def _day(value: Any, name: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise QueryError(f"{name} debe ser una fecha AAAA-MM-DD") from None


def _digits(value: Any) -> str:
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if not isinstance(value, str) or len(digits) not in (4, 6, 8):
        raise QueryError("fraccion debe tener 4, 6 u 8 dígitos, con o sin puntos")
    return digits


def _tokens(text: Any) -> list[str]:
    if not isinstance(text, str):
        raise QueryError("texto debe ser una cadena")
    return [token for token in _normalize_text(text).split(" ") if token]


# Words too common in Spanish legal text to tell two pages apart.
STOPWORDS = frozenset("a al con de del el en la las lo los o para por que se su sus un una y".split())
TAG = re.compile(r"<[^>]+>")


def _wordlist(text: str) -> list[str]:
    """Normalized words, so punctuation, HTML tags and code marks do not hide an identifier or a SIDOF note."""
    return re.findall(r"\w+", _normalize_text(TAG.sub(" ", text)))


def _words(text: str) -> set[str]:
    return set(_wordlist(text))


def _window(line: str, words: list[str], width: int) -> str | None:
    """``width`` characters of ``line`` from a little before ``words`` in a row (accents, case, marks ignored)."""
    hit = re.search(r"(?<!\w)" + r"\W+".join(map(re.escape, words)) + r"(?!\w)", _normalize_text(line))
    if hit is None:
        return None
    start = max(0, hit.start() - width // 4) if len(line) > width else 0
    return ("…" if start else "") + line[start:start + width]


def _snippet(text: str, tokens: list[str], width: int = 300, key: str | None = None) -> str:
    """The text around the whole query, else around its rarest word, without HTML."""
    lines = [line for line in (" ".join(html.unescape(TAG.sub(" ", raw)).split()) for raw in text.splitlines())
             if line]
    if not lines:
        return ""
    phrase = " ".join(tokens)
    for line in lines:
        if phrase and phrase in " ".join(_wordlist(line)):
            return _window(line, tokens, width) or line[:width]
    best = max(lines, key=lambda line: (key in _words(line) if key else 0, len(set(tokens) & _words(line))))
    return (_window(best, [key], width) if key else None) or best[:width]


def _fold(text: str) -> str:
    """Lowercase without accents, one character per character, so positions match the original text."""
    return "".join((unicodedata.normalize("NFKD", ch)[:1] or ch).casefold()[:1] or ch for ch in text)


def _passages(text: str, query: Any, width: int = 600, limit: int = 10) -> dict[str, Any]:
    """Where a phrase or a tariff item appears in the whole note, also past the ``texto`` cut."""
    if not isinstance(query, str) or not query.strip():
        raise QueryError("buscar debe ser un texto no vacío, p. ej. una fracción o TRANSITORIO")
    item = re.fullmatch(r"(\d{4})\.?(\d{2})\.?(\d{2})", query.strip())
    pattern = (rf"(?<!\d){item[1]}\.?{item[2]}\.?{item[3]}(?!\d)" if item
               else r"\s+".join(re.escape(_fold(word)) for word in query.split()))
    hits = [m.start() for m in re.finditer(pattern, _fold(text))]
    return {"buscar": {"total": len(hits), "fragmentos": [
        {"desde": max(0, at - width // 4), "texto": text[max(0, at - width // 4):max(0, at - width // 4) + width]}
        for at in hits[:limit]]}}


def _sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class Sources:
    """Reads and caches the public DOF and wiki files."""

    def __init__(self, fetch: Fetch) -> None:
        self._fetch = fetch
        self._days: dict[date, dict[str, Any]] = {}
        self._wiki: dict[str, Any] | None = None
        self._basket: dict[str, Any] | None = None

    # DOF ---------------------------------------------------------------------------------------------------------
    def _dof_file(self, day: date, suffix: str) -> tuple[str, bytes | None]:
        name = f"texto-{day:%Y-%m}/{day.isoformat()}{suffix}"
        return name, self._fetch(f"{DOF_RELEASES}/{name}")

    def dof_day(self, day: date) -> dict[str, Any]:
        if day not in self._days:
            name, content = self._dof_file(day, ".jsonl.gz")
            notes, dropped = _verified(content)
            files = [name] if content is not None else []
            word_name, word = self._dof_file(day, ".word.jsonl.gz") if content is not None else ("", None)
            if word is not None:
                files.append(word_name)
                word_notes, word_dropped = _verified(word)
                dropped += word_dropped
                # The Word text only stands in for a note whose page text is missing or shorter (e.g. its title).
                by_code = {str(n.get("code")): i for i, n in enumerate(notes)}
                for note in word_notes:
                    if note.get("kind") == "seccion" or not note.get("title"):
                        continue  # the Word of a whole index section, not a note
                    note["source"] = "word"
                    i = by_code.get(str(note.get("code")))
                    if i is None:
                        notes.append(note)
                    elif len(note["text"]) > len(notes[i]["text"]):
                        notes[i] = {**notes[i], **note, "title": notes[i].get("title") or note.get("title"),
                                    "tags": notes[i].get("tags", [])}
            self._days[day] = {"file": name, "files": files, "found": content is not None, "notes": notes,
                               "dropped": dropped, "sha256": _sha(content) if content is not None else None,
                               "word_sha256": _sha(word) if word is not None else None}
        return self._days[day]

    def dof_ai(self, day: date) -> list[dict[str, Any]]:
        try:
            _, content = self._dof_file(day, ".revision-ia.json")
            payload = json.loads(content) if content is not None else {}
            notes = payload.get("notas") if isinstance(payload, dict) else None
        except (OSError, ValueError):
            return []
        if not isinstance(notes, list):
            return []
        return [{"code": str(note.get("code")), "oficial": False, "aviso": AI_LABEL, "modelo": payload.get("model"),
                 "resumen": note.get("ai_summary"), "cambios": note.get("ai_changes") or []}
                for note in notes if isinstance(note, dict)]

    def dof_search(self, arguments: dict[str, Any]) -> dict[str, Any]:
        start = _day(arguments.get("desde"), "desde")
        end = _day(arguments.get("hasta", arguments.get("desde")), "hasta")
        if end < start or (end - start).days >= MAX_DAYS:
            raise QueryError(f"el rango debe ir de desde a hasta, con máximo {MAX_DAYS} días")
        tokens = _tokens(arguments.get("texto", ""))
        prefix = _digits(arguments["fraccion"]) if arguments.get("fraccion") else None
        topic = arguments.get("tema")
        if topic is not None and topic not in TOPICS:
            raise QueryError("tema desconocido; usa uno de: " + ", ".join(TOPICS))
        limit = arguments.get("limit", 20)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
            raise QueryError("limit debe ser un entero de 1 a 50")
        hits: list[dict[str, Any]] = []
        files: list[str] = []
        missing: list[str] = []
        day = start
        while day <= end:
            loaded = self.dof_day(day)
            if loaded["found"]:
                files.extend(loaded["files"])
            else:
                missing.append(day.isoformat())
            for note in loaded["notes"]:
                haystack = _normalize_text(f"{note.get('title') or ''} {note['text']}")
                items = ["".join(ch for ch in item if ch.isdigit()) for item in note.get("tariff_items", [])]
                if tokens and not all(token in haystack for token in tokens):
                    continue
                if prefix and not any(item.startswith(prefix) for item in items):
                    continue
                if topic and not any(t.get("name") == "topic" and t.get("value") == topic for t in note.get("tags", [])):
                    continue
                hits.append(_brief(note, _snippet(note["text"], tokens)))
            day += timedelta(days=1)
        return {"dataset_version": files, "dias_sin_archivo": missing, "total": len(hits), "notas": hits[:limit]}

    def dof_note(self, arguments: dict[str, Any]) -> dict[str, Any]:
        day = _day(arguments.get("fecha"), "fecha")
        code = str(arguments.get("code", "")).strip()
        loaded = self.dof_day(day)
        note = next((n for n in loaded["notes"] if str(n.get("code")) == code), None)
        if note is None:
            raise QueryError(f"no hay nota {code or '(sin code)'} con texto verificado en {loaded['file']}")
        text = note["text"]
        detail = _brief(note, None) | {
            "texto": text[:MAX_TEXT], "texto_truncado": len(text) > MAX_TEXT, "tablas": note.get("tables", [])[:20],
            "sugerencias_ia": [s for s in self.dof_ai(day) if s["code"] == code],
        }
        if arguments.get("buscar") is not None:
            detail |= _passages(text, arguments["buscar"])
        source_sha256 = loaded["word_sha256"] if note.get("source") == "word" else loaded["sha256"]
        return {"dataset_version": loaded["files"] if note.get("source") == "word" else loaded["file"],
                "archivo_sha256": source_sha256, "nota": detail}

    # Wiki --------------------------------------------------------------------------------------------------------
    def _wiki_load(self) -> dict[str, Any]:
        if self._wiki is None:
            search = self._fetch(f"{WIKI_SITE}/search/search_index.json")
            index = self._fetch(f"{WIKI_SITE}/assets/data/knowledge-index.json")
            if search is None or index is None:
                raise QueryError("la wiki publicada no tiene su índice de búsqueda o de fuentes")
            knowledge = json.loads(index)
            pages: dict[str, dict[str, Any]] = {}
            for doc in json.loads(search)["docs"]:
                page = pages.setdefault(doc["location"].split("#")[0], {"title": "", "sections": []})
                if "#" not in doc["location"]:
                    page["title"] = doc["title"]
                page["sections"].append({"titulo": doc["title"], "texto": doc["text"]})
            self._wiki = {"pages": pages, "knowledge": knowledge,
                          "version": {"search_index_sha256": _sha(search), "knowledge_index_sha256": _sha(index)}}
        return self._wiki

    def _wiki_meta(self, location: str) -> dict[str, Any]:
        knowledge = self._wiki_load()["knowledge"]
        stem = location.rstrip("/")
        paths = {f"docs/{stem}.md", f"docs/{stem}/index.md"} if stem else {"docs/index.md"}
        meta = next((p for p in knowledge.get("pages", []) if p.get("path") in paths), None)
        if meta is None:
            return {"fuentes": [], "revision_legal": "sin ficha de fuentes en la wiki"}
        sources = knowledge.get("sources", {})
        return {
            "fuentes": [{"id": sid, **sources[sid]} for sid in meta.get("source_ids", []) if sid in sources],
            "revision_legal": meta.get("legal_review_status"), "estado_fuentes": meta.get("source_status"),
            # current_through is the latest effective event reviewed into the page, not the day the law stops applying
            "fuentes_revisadas_hasta": meta.get("current_through") or None,
        }

    def wiki_search(self, arguments: dict[str, Any]) -> dict[str, Any]:
        tokens = _tokens(arguments.get("texto"))
        if not tokens:
            raise QueryError("texto es obligatorio")
        limit = arguments.get("limit", 10)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
            raise QueryError("limit debe ser un entero de 1 a 20")
        wiki = self._wiki_load()
        curated = {p.get("path") for p in wiki["knowledge"].get("pages", [])}
        tokens = _wordlist(" ".join(tokens)) or tokens
        phrase = " ".join(tokens)
        terms = list(dict.fromkeys(t for t in tokens if t not in STOPWORDS)) or tokens
        texts = {loc: "\n".join(sec["texto"] for sec in page["sections"]) for loc, page in wiki["pages"].items()}
        vocab = {loc: _words(page["title"]) | _words(texts[loc]) for loc, page in wiki["pages"].items()}
        # rarer words weigh more: "cuarta" tells two RGCE amendments apart, "rgce" and "2026" do not
        weight = {t: math.log((1 + len(vocab)) / (1 + sum(t in w for w in vocab.values()))) + 1 for t in terms}
        rarest = max(terms, key=lambda t: weight[t])
        ranked = []
        for location, page in wiki["pages"].items():
            text = texts[location]
            title_words = _words(page["title"])
            words = vocab[location]
            found = [t for t in terms if t in words]
            # a page must hold at least half of the query's meaningful words, matched as whole words
            if 2 * len(found) < len(terms):
                continue
            exact = f" {phrase} " in f" {' '.join(_wordlist(page['title'] + ' ' + text))} "
            match = "frase_exacta" if exact else "todas_las_palabras" if len(found) == len(terms) else "parcial"
            stem = location.rstrip("/")
            score = (2 * sum(weight[t] for t in found) + sum(weight[t] for t in found if t in title_words)
                     + 2 * sum(weight.values()) * exact + bool({f"docs/{stem}.md", f"docs/{stem}/index.md"} & curated))
            ranked.append((-score, location, page, text, match))
        ranked.sort(key=lambda r: (r[0], r[1]))
        return {"dataset_version": wiki["version"], "total": len(ranked), "paginas": [
            {"pagina": location, "titulo": page["title"], "url": f"{WIKI_SITE}/{location}",
             "coincidencia": match, "fragmento": _snippet(text, tokens, key=rarest), **self._wiki_meta(location)}
            for _, location, page, text, match in ranked[:limit]]}

    def wiki_read(self, arguments: dict[str, Any]) -> dict[str, Any]:
        location = str(arguments.get("pagina", "")).strip().removeprefix(WIKI_SITE).strip("/")
        location = f"{location}/" if location else ""
        wiki = self._wiki_load()
        page = wiki["pages"].get(location)
        if page is None:
            raise QueryError("página no encontrada; usa wiki_buscar para obtener su ruta, p. ej. wiki/aduana/anam/")
        return {"dataset_version": wiki["version"], "pagina": {
            "pagina": location, "titulo": page["title"], "url": f"{WIKI_SITE}/{location}",
            "secciones": page["sections"], "autoridad": "explicación no autoritativa: cita la fuente oficial",
            **self._wiki_meta(location)}}

    # Canasta ------------------------------------------------------------------------------------------------------
    def basket(self, arguments: dict[str, Any]) -> dict[str, Any]:
        digits = "".join(ch for ch in str(arguments.get("fraccion", "")) if ch.isdigit())
        if not isinstance(arguments.get("fraccion"), str) or len(digits) not in (8, 10):
            raise QueryError("fraccion debe tener 8 dígitos (o un NICO de 10), con o sin puntos")
        on = _day(arguments.get("fecha", date.today().isoformat()), "fecha")
        if self._basket is None:
            content = self._fetch(BASKET_URL)
            if content is None:
                raise QueryError("no se encontró la lista de la canasta básica publicada")
            self._basket = json.loads(content)
        basket = self._basket
        code = digits[:8]
        entry = basket["byFraction"].get(code)
        until = basket.get("until") or {}
        applies = (entry is not None and entry.get("status") == "vigente"
                   and not (entry.get("from") and on.isoformat() < entry["from"])
                   and not (entry.get("removedFrom") and on.isoformat() >= entry["removedFrom"])
                   and not (until.get("date") and on.isoformat() > until["date"]))
        return {"dataset_version": basket.get("asOf"), "fraccion": f"{code[:4]}.{code[4:6]}.{code[6:]}",
                "fecha": on.isoformat(), "exenta_por_canasta": applies, "registro": entry,
                "decreto_vigente_hasta": until or None,
                **({"aviso": f"La lista es la vigente al {basket['asOf']}; para una fecha anterior consulta el DOF."}
                   if basket.get("asOf") and on.isoformat() < basket["asOf"] else {})}


def _verified(content: bytes | None) -> tuple[list[dict[str, Any]], int]:
    """Notes whose text matches its SHA-256, and how many were dropped."""
    notes: list[dict[str, Any]] = []
    dropped = 0
    for line in gzip.decompress(content).decode("utf-8").splitlines() if content is not None else []:
        if not line.strip():
            continue
        note = json.loads(line)
        if _sha(note.get("text", "").encode("utf-8")) == note.get("text_sha256"):
            notes.append(note)
        else:
            dropped += 1
    return notes, dropped


def _brief(note: dict[str, Any], snippet: str | None) -> dict[str, Any]:
    brief = {
        "code": note.get("code"), "fecha": note.get("publication_date"), "edicion": note.get("edition"),
        "titulo": note.get("title"), "emisor": note.get("issuer_secondary") or note.get("issuer_primary"),
        "url_oficial": note.get("url"), "texto_sha256": note.get("text_sha256"),
        "fracciones_citadas": note.get("tariff_items", []), "noms_citadas": note.get("noms", []),
        "fechas_dof_citadas": note.get("cited_dof_dates", []),
        "temas": [t.get("value") for t in note.get("tags", []) if t.get("name") == "topic"],
    }
    if note.get("source") == "word":
        brief["texto_de"] = "word"
        brief["url_documento"] = note.get("document_url")
    if snippet is not None:
        brief["fragmento"] = snippet
    return brief


TOOLS = [
    {"name": "dof_buscar", "description": f"Notas del DOF (texto de dof-diff-lab) de una fecha o rango de hasta "
     f"{MAX_DAYS} días, filtradas por texto, fracción citada o tema. Cada nota trae su URL oficial en dof.gob.mx.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["desde"], "properties": {
         "desde": {"type": "string", "description": "AAAA-MM-DD"},
         "hasta": {"type": "string", "description": "AAAA-MM-DD; por omisión, igual a desde"},
         "texto": {"type": "string"}, "fraccion": {"type": "string", "description": "4, 6 u 8 dígitos"},
         "tema": {"type": "string", "enum": list(TOPICS)},
         "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20}}}},
    {"name": "dof_nota", "description": "Texto completo de una nota del DOF, con tablas y, aparte, las sugerencias "
     "de IA de dof-diff-lab marcadas como no oficiales.", "inputSchema": {
         "type": "object", "additionalProperties": False, "required": ["fecha", "code"],
         "properties": {"fecha": {"type": "string", "description": "AAAA-MM-DD"}, "code": {"type": "string"},
                        "buscar": {"type": "string", "description": "Fracción o frase a localizar en todo el texto, "
                                   "aunque quede después del corte de texto (p. ej. 7209.16.01 o TRANSITORIO)"}}}},
    {"name": "canasta", "description": "Si una fracción está exenta de arancel por el decreto de la canasta básica "
     "en una fecha (por omisión, hoy), con la nota del DOF, la línea y la condición (p. ej. «Únicamente sardina»). "
     "lookup da la tasa general de la LIGIE; esta exención va aparte.", "inputSchema": {
         "type": "object", "additionalProperties": False, "required": ["fraccion"], "properties": {
             "fraccion": {"type": "string", "description": "8 dígitos, con o sin puntos, p. ej. 1109.00.01"},
             "fecha": {"type": "string", "description": "AAAA-MM-DD; por omisión, hoy"}}}},
    {"name": "wiki_buscar", "description": "Busca artículos de wiki-comercio-exterior-mx (aduanas, RGCE, tratados, "
     "IMMEX, NOM…) con sus fuentes oficiales.", "inputSchema": {
         "type": "object", "additionalProperties": False, "required": ["texto"], "properties": {
             "texto": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 10}}}},
    {"name": "wiki_leer", "description": "Lee un artículo de la wiki por su ruta (de wiki_buscar), con su ficha de "
     "fuentes y estado de revisión legal.", "inputSchema": {
         "type": "object", "additionalProperties": False, "required": ["pagina"],
         "properties": {"pagina": {"type": "string", "description": "p. ej. wiki/aduana/anam/"}}}},
]

SOURCES = {
    "dof_buscar": ("dof-diff-lab (texto de notas del DOF)", Sources.dof_search),
    "dof_nota": ("dof-diff-lab (texto de notas del DOF)", Sources.dof_note),
    "canasta": ("arancel-mx (canasta básica, de notas del DOF)", Sources.basket),
    "wiki_buscar": ("wiki-comercio-exterior-mx", Sources.wiki_search),
    "wiki_leer": ("wiki-comercio-exterior-mx", Sources.wiki_read),
}


def call(sources: Sources, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    origin, method = SOURCES[name]
    result = method(sources, arguments)
    return {"dataset_version": result.pop("dataset_version"), "source": origin,
            "legal_certification": {"status": "not_certified"}, "notice": NOTICE, "result": result}
