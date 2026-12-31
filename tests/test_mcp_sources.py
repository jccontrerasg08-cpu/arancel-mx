"""DOF and wiki tools of ``arancel-mx mcp``: each answer cites its official source and says it is not legal advice."""

from __future__ import annotations

import gzip
import hashlib
import json
from typing import Any

import pytest

from arancel_mx import mcp_server, mcp_sources

DAY = "2026-12-09"
DOF = f"{mcp_sources.DOF_RELEASES}/texto-2026-12/{DAY}"
WIKI = mcp_sources.WIKI_SITE


def _note(code: str, title: str, text: str, *, items: list[str] = (), topic: str = "trade", good: bool = True):
    return {"code": code, "publication_date": DAY, "edition": "matutina", "title": title, "issuer_primary": "PODER",
            "issuer_secondary": "SECRETARIA DE ECONOMIA", "url": f"https://dof.gob.mx/nota_detalle.php?codigo={code}",
            "text": text, "text_sha256": hashlib.sha256((text if good else "otro").encode()).hexdigest(),
            "tariff_items": list(items), "noms": [], "cited_dof_dates": [], "tables": [[["a", "b"]]],
            "tags": [{"name": "topic", "value": topic}]}


NOTES = [
    _note("1", "Resolución de cuotas compensatorias", "RESOLUCIÓN sobre acero.\nFracción 7209.16.01 del arancel.",
          items=["7209.16.01"]),
    _note("2", "Aviso de salud", "Texto sobre vacunas.", topic="health"),
    _note("3", "Nota alterada", "Comercio exterior alterado.", good=False),
]
AI = {"model": "modelo-x", "notas": [{"code": "1", "ai_summary": "Cambia una cuota.",
                                       "ai_changes": [{"tariff_item": "7209.16.01", "before": "10", "after": "0"}]}]}
SEARCH = {"config": {}, "docs": [
    {"location": "wiki/programas/immex/", "title": "IMMEX", "text": "Programa IMMEX y Anexo 24."},
    {"location": "wiki/programas/immex/#anexo-24", "title": "Anexo 24", "text": "Control de inventarios."},
    {"location": "catalog/library/", "title": "Biblioteca", "text": "IMMEX en el catálogo."},
]}
KNOWLEDGE = {"schema_version": 1, "instruments": {}, "sources": {
    "mx_dof_immex": {"authority": "DOF", "title": "Decreto IMMEX", "url": "https://www.dof.gob.mx/immex"}},
    "pages": [{"path": "docs/wiki/programas/immex.md", "source_ids": ["mx_dof_immex", "no_listada"],
               "legal_review_status": "reviewed", "source_status": "partial", "current_through": ""}]}

BASKET = {"asOf": "2027-01-01", "until": {"date": "2027-12-31", "note": "5809121"}, "byFraction": {
    "11090001": {"status": "vigente", "igi": "Ex.", "ige": "Ex.", "qualifier": "", "note": "5809121", "line": 39},
    "16041302": {"status": "vigente", "igi": "Ex.", "qualifier": "Únicamente sardina.", "note": "5676565"},
    "20052001": {"status": "vigente", "igi": "Ex.", "note": "5676565", "removedFrom": "2027-06-01"},
    "83099007": {"status": "por confirmar", "igi": "Ex", "note": "5746532"}}}


def _files(**override: bytes | None) -> dict[str, bytes | None]:
    files = {
        f"{DOF}.jsonl.gz": gzip.compress("\n".join(json.dumps(n) for n in NOTES).encode()),
        f"{DOF}.revision-ia.json": json.dumps(AI).encode(),
        f"{WIKI}/search/search_index.json": json.dumps(SEARCH).encode(),
        f"{WIKI}/assets/data/knowledge-index.json": json.dumps(KNOWLEDGE).encode(),
        mcp_sources.BASKET_URL: json.dumps(BASKET).encode(),
    }
    files.update(override)
    return files


def _call(name: str, arguments: dict[str, Any], files: dict[str, bytes | None] | None = None) -> dict[str, Any]:
    files = _files() if files is None else files
    seen: list[str] = []

    def fetch(url: str) -> bytes | None:
        seen.append(url)
        return files.get(url)

    def no_release():
        raise AssertionError("the DOF and wiki tools never open the tariff release")

    server = mcp_server.Server(no_release, mcp_sources.Sources(fetch))
    answer = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": arguments}})
    assert all(url.startswith((mcp_sources.DOF_RELEASES, WIKI, mcp_sources.BASKET_URL)) for url in seen)
    return answer["result"]


def _ok(result: dict[str, Any]) -> dict[str, Any]:
    assert "isError" not in result, result
    payload = result["structuredContent"]
    assert payload["legal_certification"] == {"status": "not_certified"}
    assert "no asesoría ni certificación jurídica" in payload["notice"] and "DOF" in payload["notice"]
    assert payload["dataset_version"]
    return payload


def test_the_new_tools_are_listed_read_only():
    tools = {t["name"]: t for t in mcp_server.TOOLS}
    for name in ("dof_buscar", "dof_nota", "canasta", "wiki_buscar", "wiki_leer"):
        assert tools[name]["annotations"]["readOnlyHint"] is True


@pytest.mark.parametrize(("arguments", "codes"), [
    ({"desde": DAY}, ["1", "2"]),
    ({"desde": DAY, "texto": "resolucion ACERO"}, ["1"]),
    ({"desde": DAY, "fraccion": "7209.16"}, ["1"]),
    ({"desde": DAY, "fraccion": "72091601"}, ["1"]),
    ({"desde": DAY, "fraccion": "8703"}, []),
    ({"desde": DAY, "tema": "health"}, ["2"]),
])
def test_dof_search_filters_and_drops_notes_whose_text_does_not_match_its_hash(arguments, codes):
    payload = _ok(_call("dof_buscar", arguments))
    notes = payload["result"]["notas"]
    assert [n["code"] for n in notes] == codes
    assert payload["dataset_version"] == [f"texto-2026-12/{DAY}.jsonl.gz"]
    assert all(n["url_oficial"].startswith("https://dof.gob.mx/") and n["fecha"] == DAY for n in notes)


def _word(code: str, text: str, *, items: list[str] = (), good: bool = True, title: str | None = "Decreto",
          **extra: Any) -> dict[str, Any]:
    return {"code": code, "publication_date": DAY, "edition": "matutina", "title": title, **extra,
            "url": f"https://dof.gob.mx/nota_detalle.php?codigo={code}",
            "document_url": f"https://dof.gob.mx/nota_to_doc.php?codnota={code}", "text": text,
            "text_sha256": hashlib.sha256((text if good else "otro").encode()).hexdigest(),
            "tariff_items": list(items), "noms": [], "cited_dof_dates": []}


def _with_word(*notes: dict[str, Any]) -> dict[str, bytes | None]:
    return _files(**{f"{DOF}.word.jsonl.gz": gzip.compress("\n".join(json.dumps(n) for n in notes).encode())})


def test_dof_search_also_finds_notes_whose_text_only_comes_from_their_word_file():
    files = _with_word(_word("8", "DECRETO que modifica la Tarifa. 8703.80.01 Ex."), _word("9", "Alterado", good=False),
                       _word("2", "Texto completo y más largo sobre vacunas y su aplicación."),
                       _word("7", "DECRETO de toda la sección: tarifa.", title=None, kind="seccion"),
                       _word("6", "Sección vieja sin marca: decreto tarifa.", title=None))
    payload = _ok(_call("dof_buscar", {"desde": DAY, "texto": "decreto tarifa"}, files))
    (note,) = payload["result"]["notas"]
    assert note["code"] == "8" and note["texto_de"] == "word"
    assert note["url_documento"].startswith("https://dof.gob.mx/") and note["url_oficial"].startswith("https://dof.gob.mx/")
    assert payload["dataset_version"] == [f"texto-2026-12/{DAY}.jsonl.gz", f"texto-2026-12/{DAY}.word.jsonl.gz"]
    # The longer Word text replaces the page text, keeping the page's title and topic; a bad hash is dropped.
    health = _ok(_call("dof_buscar", {"desde": DAY, "tema": "health"}, files))["result"]["notas"]
    assert [(n["code"], n["titulo"], n["texto_de"]) for n in health] == [("2", "Aviso de salud", "word")]
    # The Word of a whole index section (no title) is never shown as a note.
    assert [n["code"] for n in _ok(_call("dof_buscar", {"desde": DAY}, files))["result"]["notas"]] == ["1", "2", "8"]
    word_note = _ok(_call("dof_nota", {"fecha": DAY, "code": "8"}, files))
    assert word_note["result"]["nota"]["texto"].startswith("DECRETO")
    assert word_note["result"]["archivo_sha256"] == hashlib.sha256(files[f"{DOF}.word.jsonl.gz"]).hexdigest()
    assert word_note["result"]["archivo_sha256"] != hashlib.sha256(files[f"{DOF}.jsonl.gz"]).hexdigest()
    assert word_note["dataset_version"] == [f"texto-2026-12/{DAY}.jsonl.gz", f"texto-2026-12/{DAY}.word.jsonl.gz"]


def test_dof_search_lists_days_without_a_file():
    payload = _ok(_call("dof_buscar", {"desde": "2026-12-08", "hasta": DAY}))
    assert payload["result"]["dias_sin_archivo"] == ["2026-12-08"]


def test_dof_note_returns_text_and_marks_ai_suggestions_as_not_official():
    payload = _ok(_call("dof_nota", {"fecha": DAY, "code": "1"}))
    note = payload["result"]["nota"]
    assert note["texto"].startswith("RESOLUCIÓN") and note["tablas"] == [[["a", "b"]]]
    assert payload["result"]["archivo_sha256"]
    (suggestion,) = note["sugerencias_ia"]
    assert suggestion["oficial"] is False and "no oficial" in suggestion["aviso"]
    assert suggestion["cambios"][0]["after"] == "0"



def test_dof_note_finds_a_tariff_item_and_a_transitory_past_the_text_cut():
    long_text = ("Considerando. " * 2000 + "7209.16.01\nDe espesor superior a 1 mm.\nKg\n35\nEx.\n"
                 + "Relleno. " * 500 + "TRANSITORIOS\nPrimero. El presente Decreto entrará en vigor el primero de enero.")
    big = [_note("9", "Decreto LIGIE", long_text, items=["7209.16.01"])]
    files = _files(**{f"{DOF}.jsonl.gz": gzip.compress("\n".join(json.dumps(n) for n in big).encode())})
    for query, expected in (("72091601", "35"), ("7209.16.01", "35"), ("ENTRARA EN VIGOR", "primero de enero")):
        note = _ok(_call("dof_nota", {"fecha": DAY, "code": "9", "buscar": query}, files))["result"]["nota"]
        assert note["texto_truncado"] is True and note["buscar"]["total"] == 1
        (passage,) = note["buscar"]["fragmentos"]
        assert expected in passage["texto"] and long_text[passage["desde"]:].startswith(passage["texto"])
    assert _call("dof_nota", {"fecha": DAY, "code": "9", "buscar": " "}, files)["isError"] is True

def test_dof_note_survives_a_missing_or_broken_ai_file():
    for broken in (None, b"Not Found"):
        payload = _ok(_call("dof_nota", {"fecha": DAY, "code": "1"}, _files(**{f"{DOF}.revision-ia.json": broken})))
        assert payload["result"]["nota"]["sugerencias_ia"] == []


@pytest.mark.parametrize(("name", "arguments"), [
    ("dof_nota", {"fecha": DAY, "code": "3"}),  # its text does not match its hash
    ("dof_nota", {"fecha": DAY, "code": "99"}),
    ("dof_buscar", {"desde": "2026-12-01", "hasta": "2027-01-15"}),
    ("dof_buscar", {"desde": DAY, "hasta": "2026-12-01"}),
    ("dof_buscar", {"desde": "ayer"}),
    ("dof_buscar", {"desde": DAY, "fraccion": "72"}),
    ("dof_buscar", {"desde": DAY, "tema": "comercio"}),
    ("dof_buscar", {"desde": DAY, "limit": 0}),
    ("wiki_buscar", {"texto": " "}),
    ("wiki_leer", {"pagina": "no/existe/"}),
])
def test_bad_requests_are_tool_errors(name, arguments):
    result = _call(name, arguments)
    assert result["isError"] is True and result["content"][0]["text"].startswith("error: ")


def test_wiki_search_ranks_pages_with_a_source_sheet_and_returns_their_official_sources():
    payload = _ok(_call("wiki_buscar", {"texto": "IMMEX"}))
    first, second = payload["result"]["paginas"]
    assert first["pagina"] == "wiki/programas/immex/" and first["url"] == f"{WIKI}/wiki/programas/immex/"
    assert first["fuentes"] == [{"id": "mx_dof_immex", **KNOWLEDGE["sources"]["mx_dof_immex"]}]
    assert first["revision_legal"] == "reviewed"
    assert second["pagina"] == "catalog/library/" and second["fuentes"] == []
    assert set(payload["dataset_version"]) == {"search_index_sha256", "knowledge_index_sha256"}



RGCE_SEARCH = {"config": {}, "docs": [
    {"location": "wiki/rgce/segunda/", "title": "Segunda Resolución de Modificaciones a las RGCE para 2026",
     "text": "<p>Publicada en el DOF el 22-09-2026 (SIDOF 5799243), id <code>mx_sidof_rgce_2026_mod2</code>.</p>"},
    {"location": "wiki/rgce/cuarta/", "title": "Cuarta Resolución de Modificaciones a las RGCE para 2026",
     "text": "<p>Da a conocer la Segunda Modificación al Anexo 2 &amp; nada más (SIDOF 5806775).</p>"},
    {"location": "wiki/otra/", "title": "Guía de la aduana", "text": "<p>De la a la z, para las y los usuarios.</p>"},
]}


def _rgce_files() -> dict[str, bytes | None]:
    return _files(**{f"{WIKI}/search/search_index.json": json.dumps(RGCE_SEARCH).encode()})


def test_wiki_search_tells_rgce_amendments_apart_by_their_ordinal():
    payload = _ok(_call("wiki_buscar", {"texto": "Cuarta Resolución de Modificaciones RGCE 2026"}, _rgce_files()))
    first, second = payload["result"]["paginas"]
    assert first["pagina"] == "wiki/rgce/cuarta/" and first["coincidencia"] == "todas_las_palabras"
    assert second["pagina"] == "wiki/rgce/segunda/" and second["coincidencia"] == "parcial"


def test_wiki_search_ignores_stopwords_and_marks_an_exact_phrase():
    payload = _ok(_call("wiki_buscar", {"texto": "Segunda Modificación al Anexo 2"}, _rgce_files()))
    pages = payload["result"]["paginas"]
    assert [p["pagina"] for p in pages][0] == "wiki/rgce/cuarta/" and pages[0]["coincidencia"] == "frase_exacta"
    assert "wiki/otra/" not in [p["pagina"] for p in pages]
    assert pages[0]["fragmento"].startswith("Da a conocer la Segunda") and "&amp;" not in pages[0]["fragmento"]
    assert "<p>" not in pages[0]["fragmento"]


def test_wiki_search_finds_sidof_notes_and_source_ids_inside_punctuation_and_code():
    for query, location in (("5806775", "wiki/rgce/cuarta/"), ("mx_sidof_rgce_2026_mod2", "wiki/rgce/segunda/")):
        payload = _ok(_call("wiki_buscar", {"texto": query}, _rgce_files()))
        assert [p["pagina"] for p in payload["result"]["paginas"]] == [location]
        assert payload["result"]["paginas"][0]["coincidencia"] == "frase_exacta"


def test_wiki_sheet_says_how_far_its_sources_were_reviewed_not_until_when_the_law_applies():
    knowledge = json.loads(json.dumps(KNOWLEDGE))
    knowledge["pages"][0]["current_through"] = "2026-01-15"
    files = _files(**{f"{WIKI}/assets/data/knowledge-index.json": json.dumps(knowledge).encode()})
    page = _ok(_call("wiki_leer", {"pagina": "wiki/programas/immex/"}, files))["result"]["pagina"]
    assert page["fuentes_revisadas_hasta"] == "2026-01-15" and "vigente_hasta" not in page

def test_wiki_read_returns_every_section_and_says_it_is_not_authoritative():
    payload = _ok(_call("wiki_leer", {"pagina": f"{WIKI}/wiki/programas/immex"}))
    page = payload["result"]["pagina"]
    assert [s["titulo"] for s in page["secciones"]] == ["IMMEX", "Anexo 24"]
    assert "no autoritativa" in page["autoridad"] and page["fuentes"][0]["url"] == "https://www.dof.gob.mx/immex"


@pytest.mark.parametrize(("fraccion", "fecha", "exenta"), [
    ("1109.00.01", "2027-01-01", True),
    ("1109000100", "2027-03-15", True),   # a NICO answers for its fraction
    ("1604.13.02", "2027-01-01", True),   # exempt only for what its qualifier names
    ("2005.20.01", "2027-06-01", False),  # a published removal applies from its date
    ("8309.90.07", "2027-01-01", False),  # a row still under review is never shown as exempt
    ("0207.11.01", "2027-01-01", False),  # not on the list
    ("1109.00.01", "2028-01-01", False),  # the decree ends on 2027-12-31
])
def test_canasta_says_whether_a_fraction_is_exempt_on_a_date(fraccion, fecha, exenta):
    payload = _ok(_call("canasta", {"fraccion": fraccion, "fecha": fecha}))
    assert payload["result"]["exenta_por_canasta"] is exenta
    assert payload["result"]["decreto_vigente_hasta"]["date"] == "2027-12-31"


def test_canasta_keeps_the_qualifier_and_warns_before_the_list_date():
    result = _ok(_call("canasta", {"fraccion": "16041302", "fecha": "2026-12-01"}))["result"]
    assert result["registro"]["qualifier"] == "Únicamente sardina."
    assert "2027-01-01" in result["aviso"]


def test_canasta_rejects_a_short_code():
    assert _call("canasta", {"fraccion": "1109"})["isError"] is True
