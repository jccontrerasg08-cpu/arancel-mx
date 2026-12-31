import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from scripts import compare_dof_readings as readings


@pytest.fixture(autouse=True)
def _no_release_downloads(monkeypatch):
    """No test reaches GitHub: the index and Word files are absent unless a test passes them."""
    monkeypatch.setattr(readings.compare, "__kwdefaults__", {"fetch_untexted": lambda day: None, "fetch_word": lambda day: None,
                                                            "fetch_ai": lambda day: None})


def _archive(tmp_path: Path, notes: list[tuple[int, str]], day: str = "22-12-2026") -> dict[str, str]:
    payload = {"messageCode": 200, "response": "OK",
               "NotasMatutinas": [{"codNota": code, "codDiario": 1, "fecha": day, "titulo": title} for code, title in notes]}
    content = json.dumps(payload).encode("utf-8")
    digest = hashlib.sha256(content).hexdigest()
    (tmp_path / digest).write_bytes(content)
    return {"date": "2026-12-22", "url": "u", "sha256": digest}


def _record(code: str, title: str, text: str = "texto", day: str = "2026-12-22", digest: str | None = None) -> dict:
    return {"code": code, "publication_date": day, "title": title, "text": text, "edition": "matutina",
            "text_sha256": digest or hashlib.sha256(text.encode("utf-8")).hexdigest()}


def test_matching_differing_and_missing_notes(tmp_path):
    receipt = _archive(tmp_path, [(1, "DECRETO  por el que"), (2, "Acuerdo A"), (3, "Aviso"), (4, "Solo SIDOF")])
    capture = [
        _record("1", "Decreto por el que"),  # spacing and letter case aside: matches
        _record("2", "Acuerdo B"),  # different title
        _record("3", "Aviso", digest="0" * 64),  # text_sha256 is not the hash of its text
        _record("5", "Solo dof-diff-lab"),
    ]
    report = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: capture)
    assert report["matches"] == 1 and report["review"] == 4
    problems = {item["note_id"]: item["problem"] for item in report["days"][0]["review"]}
    assert problems["2"] == "título distinto"
    assert problems["3"].startswith("text_sha256 0000")
    assert problems["4"].startswith("solo en SIDOF") and problems["5"] == "solo en dof-diff-lab"
    assert "nota 2: título distinto" in readings.summary(report)
    assert report["days"][0]["editions"] == {"sidof": {"matutina": 4}, "dof_diff_lab": {"matutina": 4}}


def test_wrong_date_is_flagged_and_missing_capture_does_not_fail(tmp_path):
    receipt = _archive(tmp_path, [(1, "Aviso")])
    report = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: [_record("1", "Aviso", day="2026-12-23")])
    assert report["days"][0]["review"][0]["problem"] == "fecha: SIDOF 2026-12-22, dof-diff-lab 2026-12-23"
    empty = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: None)
    assert empty["days_without_capture"] == ["2026-12-22"] and empty["review"] == 0


def test_a_tampered_archive_is_an_error(tmp_path):
    receipt = _archive(tmp_path, [(1, "Aviso")])
    (tmp_path / receipt["sha256"]).write_bytes(b"{}")
    with pytest.raises(ValueError, match="does not match its SHA-256"):
        readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: [])


def test_main_writes_the_report_and_exits_zero_on_differences(tmp_path, monkeypatch, capsys):
    receipt = _archive(tmp_path, [(1, "Aviso")])
    (tmp_path / "watch.json").write_text(json.dumps({"sidof_day_captures": [receipt]}), encoding="utf-8")
    monkeypatch.setattr(readings, "download_day", lambda day: [_record("1", "Otro")])
    monkeypatch.setattr(readings.compare, "__defaults__", (readings.download_day,))
    out = tmp_path / "readings.json"
    assert readings.main(["--watch", str(tmp_path / "watch.json"), "--evidence-dir", str(tmp_path), "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["review"] == 1
    assert "0 notas coinciden; 1 para revisión humana" in capsys.readouterr().out


def test_runs_with_the_runtime_install_only():
    # The Legal shadow job installs the package without the maintainer extra (no pymupdf).
    source = Path(readings.__file__).read_text(encoding="utf-8")
    assert "from scripts.decree_review_draft" not in source and "import pymupdf" not in source
    assert readings.CAPTURE_URL.endswith("/texto-{month}/{day}.jsonl.gz")


def test_summary_lists_at_most_twenty_notes_per_day(tmp_path):
    receipt = _archive(tmp_path, [(n, "Aviso") for n in range(1, 31)])
    report = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: [])
    text = readings.summary(report)
    assert text.count("    nota ") == 20 and "… y 10 más en el reporte JSON" in text and report["review"] == 30


def test_same_title_under_another_number_is_paired_for_review_not_matched(tmp_path):
    receipt = _archive(tmp_path, [(10, "Acuerdo único"), (11, "Aviso"), (12, "Aviso")])
    capture = [_record("20", "ACUERDO  único"), _record("21", "Aviso"), _record("22", "Aviso")]
    report = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda day: capture)
    problems = {item["note_id"]: item["problem"] for item in report["days"][0]["review"]}
    assert problems["10"] == "mismo título con otro número en dof-diff-lab (20)" and "20" not in problems
    # Repeated titles are not paired: each note stays one-sided.
    assert {problems[c] for c in ("11", "12")} == {"solo en SIDOF (dof-diff-lab no guardó su texto)"}
    assert {problems[c] for c in ("21", "22")} == {"solo en dof-diff-lab"}
    assert report["matches"] == 0 and report["review"] == 5


def test_hash_is_checked_on_every_captured_note_even_one_sided(tmp_path):
    receipt = _archive(tmp_path, [(1, "Aviso")])
    capture = [_record("1", "Aviso"), _record("9", "Solo dof-diff-lab", digest="f" * 64)]
    day = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda d: capture)["days"][0]
    assert day["hash_checked"] == 2 and day["hash_mismatches"] == 1 and day["matches"] == 1
    problems = [(i["note_id"], i["problem"][:15]) for i in day["review"]]
    assert problems == [("9", "solo en dof-dif"), ("9", "text_sha256 fff")]


def test_a_note_in_another_edition_is_flagged(tmp_path):
    receipt = _archive(tmp_path, [(1, "Aviso")])  # SIDOF: matutina
    capture = [dict(_record("1", "Aviso"), edition="vespertina")]
    day = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda d: capture)["days"][0]
    assert day["matches"] == 0
    assert [i["problem"] for i in day["review"]] == ["edición: SIDOF matutina, dof-diff-lab vespertina"]


def test_a_repeated_note_number_in_either_reading_is_flagged(tmp_path):
    receipt = _archive(tmp_path, [(1, "Aviso"), (1, "Aviso"), (2, "Acuerdo")])
    capture = [_record("1", "Aviso"), _record("2", "Acuerdo"), _record("2", "Acuerdo")]
    day = readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda d: capture)["days"][0]
    problems = sorted((i["note_id"], i["problem"]) for i in day["review"])
    assert problems == [("1", "número repetido en SIDOF (2 veces)"), ("2", "número repetido en dof-diff-lab (2 veces)")]
    assert day["sidof_notes"] == 3 and day["dof_diff_lab_notes"] == 3


def _fail_with(errors):
    calls = []

    def urlopen(url, timeout):
        calls.append(url)
        raise errors[min(len(calls), len(errors)) - 1]
    return urlopen, calls


def test_only_a_404_means_no_capture(monkeypatch):
    import urllib.error
    urlopen, calls = _fail_with([urllib.error.HTTPError("u", 404, "Not Found", {}, None)])
    monkeypatch.setattr(readings.urllib.request, "urlopen", urlopen)
    assert readings.download_day(date(2026, 12, 20)) is None and len(calls) == 1


def test_any_other_download_error_retries_once_then_fails_clearly(monkeypatch):
    import urllib.error
    urlopen, calls = _fail_with([urllib.error.URLError("network down"), urllib.error.HTTPError("u", 503, "x", {}, None)])
    monkeypatch.setattr(readings.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(readings.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="no se pudo descargar la captura de dof-diff-lab del 2026-12-20"):
        readings.download_day(date(2026, 12, 20))
    assert len(calls) == 2


def test_main_fails_with_a_clear_message_when_a_capture_cannot_be_downloaded(tmp_path, monkeypatch, capsys):
    receipt = _archive(tmp_path, [(1, "Aviso")])
    (tmp_path / "watch.json").write_text(json.dumps({"sidof_day_captures": [receipt]}), encoding="utf-8")

    def down(day):
        raise RuntimeError(f"no se pudo descargar la captura de dof-diff-lab del {day.isoformat()}")
    monkeypatch.setattr(readings.compare, "__defaults__", (down,))
    out = tmp_path / "readings.json"
    assert readings.main(["--watch", str(tmp_path / "watch.json"), "--evidence-dir", str(tmp_path), "--out", str(out)]) == 1
    assert "error: no se pudo descargar la captura de dof-diff-lab del 2026-12-22" in capsys.readouterr().err
    assert not out.exists()


def _untexted(code: str, title: str, edition: str = "matutina", day: str = "22/12/2026") -> dict:
    return {"code": code, "edition": edition, "title": title, "reason": "sin_html",
            "url": f"https://dof.gob.mx/nota_detalle.php?codigo={code}&fecha={day}",
            "document_url": f"https://dof.gob.mx/nota_to_doc.php?codnota={code}"}


def _day(tmp_path, notes, capture, untexted, word):
    receipt = _archive(tmp_path, notes)
    return readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda d: capture,
                            fetch_untexted=lambda d: untexted, fetch_word=lambda d: word)


def test_the_three_kinds_of_match_are_told_apart(tmp_path):
    word = [_record("2", "Aviso dos", text="texto de Word")]
    report = _day(tmp_path, [(1, "Aviso uno"), (2, "Aviso dos"), (3, "Aviso tres")], [_record("1", "Aviso uno")],
                  [_untexted("2", "Aviso dos"), _untexted("3", "Aviso tres")], word)
    day = report["days"][0]
    assert day["review"] == []
    assert day["matches_by_kind"] == {"con texto": 1, "solo título en página, con Word": 0, "solo título en página": 0,
                                      "sin texto de página, con Word": 1,
                                      "sección del índice, con Word de la sección": 0, "sin texto de página": 1}
    assert day["hash_checked"] == 2 and day["untexted_listed"] == 2 and day["word_texts"] == 1
    assert ("coinciden con texto 1; solo título en página, con Word 0; solo título en página 0; "
            "sin texto de página, con Word 1; sección del índice, con Word de la sección 0; "
            "sin texto de página 1") in readings.summary(report)


def test_the_word_of_a_whole_index_section_is_not_counted_as_a_note_with_word_text(tmp_path):
    # dof-diff-lab marks the Word of a whole DOF index section «kind: seccion», with no title of its own.
    section = {**_record("2", "", text="todas las notas de la sección"), "kind": "seccion"}
    untitled = _record("3", "", text="otra sección")
    report = _day(tmp_path, [(1, "Aviso uno"), (2, "PRESIDENCIA"), (3, "SECRETARIA")], None,
                  [_untexted("1", "Aviso uno"), _untexted("2", "PRESIDENCIA"), _untexted("3", "SECRETARIA")],
                  [_record("1", "Aviso uno", text="texto de Word"), section, untitled])
    day = report["days"][0]
    assert day["review"] == [] and day["hash_checked"] == 3
    assert day["matches_by_kind"]["sin texto de página, con Word"] == 1
    assert day["matches_by_kind"]["sección del índice, con Word de la sección"] == 2
    assert report["matches_by_kind"]["sección del índice, con Word de la sección"] == 2


def test_a_note_without_page_text_is_compared_like_the_others(tmp_path):
    untexted = [_untexted("1", "Nota DOF 1"), _untexted("2", "Aviso dos", edition="vespertina"),
                _untexted("3", "Aviso tres", day="23/12/2026"), {**_untexted("4", "Aviso cuatro"), "url": "sin fecha"}]
    day = _day(tmp_path, [(1, "Aviso uno"), (2, "Aviso dos"), (3, "Aviso tres"), (4, "Aviso cuatro")], [], untexted, None)["days"][0]
    assert day["matches"] == 0
    assert sorted((i["note_id"], i["problem"]) for i in day["review"]) == [
        ("1", "título distinto (dof-diff-lab solo trae «Nota DOF 1»)"),
        ("2", "edición: SIDOF matutina, dof-diff-lab vespertina"),
        ("3", "fecha: SIDOF 2026-12-22, dof-diff-lab 2026-12-23"),
        ("4", "fecha: SIDOF 2026-12-22, dof-diff-lab None"),
    ]


def test_the_word_text_hash_is_checked(tmp_path):
    word = [_record("1", "Aviso uno", text="texto de Word", digest="0" * 64), _record("9", "Huérfana")]
    day = _day(tmp_path, [(1, "Aviso uno")], None, [_untexted("1", "Aviso uno")], word)["days"][0]
    problems = sorted((i["note_id"], i["problem"]) for i in day["review"])
    assert problems[0][0] == "1" and problems[0][1].startswith(f"text_sha256 {'0' * 64} no es el hash de su texto")
    assert problems[1] == ("9", "texto de Word sin nota en el índice sin texto de dof-diff-lab")
    assert day["matches"] == 0 and day["hash_mismatches"] == 1


def test_a_note_in_both_the_capture_and_the_index_is_a_repeated_number(tmp_path):
    day = _day(tmp_path, [(1, "Aviso uno")], [_record("1", "Aviso uno")], [_untexted("1", "Aviso uno")], None)["days"][0]
    assert ("1", "número repetido en dof-diff-lab (2 veces)") in [(i["note_id"], i["problem"]) for i in day["review"]]


def test_an_index_without_a_capture_still_counts_as_a_capture(tmp_path):
    day = _day(tmp_path, [(1, "Aviso uno")], None, [_untexted("1", "Aviso uno")], None)["days"][0]
    assert "capture" not in day and day["matches_by_kind"]["sin texto de página"] == 1


@pytest.mark.parametrize("download", [readings.download_untexted, readings.download_word])
def test_only_a_404_means_the_release_file_does_not_exist(monkeypatch, download):
    import urllib.error
    urlopen, calls = _fail_with([urllib.error.HTTPError("u", 404, "Not Found", {}, None)])
    monkeypatch.setattr(readings.urllib.request, "urlopen", urlopen)
    assert download(date(2026, 12, 23)) is None and len(calls) == 1


@pytest.mark.parametrize(("download", "what"), [(readings.download_untexted, "el índice sin texto"),
                                                 (readings.download_word, "el texto de Word")])
def test_any_other_error_on_the_new_files_retries_once_then_fails(monkeypatch, download, what):
    import urllib.error
    urlopen, calls = _fail_with([urllib.error.URLError("network down"), urllib.error.HTTPError("u", 503, "x", {}, None)])
    monkeypatch.setattr(readings.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(readings.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match=f"no se pudo descargar {what} de dof-diff-lab del 2026-12-23"):
        download(date(2026, 12, 23))
    assert len(calls) == 2 and calls[0].endswith(".sin-texto.json" if what.startswith("el índice") else ".word.jsonl.gz")


def test_a_missing_title_is_empty_on_both_readings_and_a_real_title_still_counts(tmp_path):
    def untitled(code):
        row = _untexted(code, "")
        del row["title"]
        return row
    capture = [{**_record("1", ""), "title": None}, {**_record("4", ""), "title": None}]
    untexted = [{**_untexted("2", ""), "title": None}, untitled("3"), {**_untexted("5", ""), "title": None}]
    day = _day(tmp_path, [(1, ""), (2, ""), (3, ""), (4, "Aviso cuatro"), (5, "Aviso cinco")], capture, untexted, None)["days"][0]
    assert day["matches_by_kind"] == {"con texto": 1, "solo título en página, con Word": 0, "solo título en página": 0,
                                      "sin texto de página, con Word": 0,
                                      "sección del índice, con Word de la sección": 0, "sin texto de página": 2}
    assert sorted((i["note_id"], i["problem"]) for i in day["review"]) == [("4", "título distinto"), ("5", "título distinto")]
    assert readings.normalize_title(None) == readings.normalize_title("") == ""


def test_two_untitled_notes_under_different_numbers_are_not_paired_as_the_same_title(tmp_path):
    day = _day(tmp_path, [(1, "")], [{**_record("2", ""), "title": None}], None, None)["days"][0]
    assert day["renumbered"] == 0
    assert sorted(i["problem"] for i in day["review"]) == ["solo en SIDOF (dof-diff-lab no guardó su texto)", "solo en dof-diff-lab"]


def test_word_texts_without_an_index_are_reported_not_dropped(tmp_path):
    day = _day(tmp_path, [(1, "Aviso uno")], None, None, [_record("1", "Aviso uno", text="texto de Word")])["days"][0]
    assert "capture" not in day and day["word_texts"] == 1
    assert sorted((i["note_id"], i["problem"]) for i in day["review"]) == [
        ("1", "solo en SIDOF (dof-diff-lab no guardó su texto)"),
        ("1", "texto de Word sin nota en el índice sin texto de dof-diff-lab"),
    ]


def test_a_title_only_page_note_also_in_the_index_is_one_note_checked_on_its_word_text(tmp_path):
    page = _record("1", "Aviso uno", text="Aviso uno")
    word = [_record("1", "Aviso uno", text="texto completo de Word")]
    titled = {**_untexted("1", "Aviso uno"), "reason": "solo_titulo"}
    day = _day(tmp_path, [(1, "Aviso uno"), (2, "Aviso dos")], [page, _record("2", "Aviso dos")], [titled], word)["days"][0]
    assert day["review"] == []
    assert day["matches_by_kind"]["solo título en página, con Word"] == 1 and day["matches_by_kind"]["con texto"] == 1
    assert day["dof_diff_lab_notes"] == 2 and day["hash_checked"] == 2
    bad = [{**word[0], "text_sha256": "0" * 64}]
    day = _day(tmp_path, [(1, "Aviso uno")], [page], [titled], bad)["days"][0]
    assert [i["problem"].split(" no es")[0] for i in day["review"]] == [f"text_sha256 {'0' * 64}"]


def test_a_title_only_page_note_without_word_text_is_one_note_checked_on_its_page_text(tmp_path):
    titled = {**_untexted("1", "Aviso uno"), "reason": "solo_titulo"}
    day = _day(tmp_path, [(1, "Aviso uno")], [_record("1", "Aviso uno", text="Aviso uno")], [titled], None)["days"][0]
    assert day["review"] == [] and day["matches_by_kind"]["solo título en página"] == 1 and day["hash_checked"] == 1


def test_any_other_reason_in_both_files_is_still_a_repeated_number(tmp_path):
    day = _day(tmp_path, [(1, "Aviso uno")], [_record("1", "Aviso uno")], [_untexted("1", "Aviso uno")],
               [_record("1", "Aviso uno", text="texto de Word")])["days"][0]
    assert ("1", "número repetido en dof-diff-lab (2 veces)") in [(i["note_id"], i["problem"]) for i in day["review"]]


AI_SAMPLE = {"model": "gemini-x", "aviso": "Sugerencias, no fuente.", "notas": [
    {"code": "3", "title": "Sin cambios", "ai_summary": "Nada arancelario."},
    {"code": "2", "title": "Diferencia", "ai_summary": "Cita fracciones.", "tariff_items_only_in_ai": ["0101.21.01"]},
    {"code": "1", "title": "Decreto", "ai_summary": "Modifica la Tarifa.",
     "ai_changes": [{"tariff_item": "0201.10.01", "before": "20%", "after": "Ex.", "effective": "2027-01-01"}]},
]}


def _with_ai(tmp_path, fetch_ai):
    receipt = _archive(tmp_path, [(1, "Decreto")])
    return readings.compare({"sidof_day_captures": [receipt]}, tmp_path, lambda d: [_record("1", "Decreto")],
                            fetch_ai=fetch_ai)


def test_the_ai_notice_lists_notes_to_read_first_and_counts_nothing(tmp_path):
    report = _with_ai(tmp_path, lambda d: json.dumps(AI_SAMPLE).encode("utf-8"))
    notice = report["ai_notice"][0]
    assert notice["status"] == "modelo gemini-x"
    assert [n["note_id"] for n in notice["notes"]] == ["1", "2"]
    assert notice["notes"][0]["changes"] == [{"tariff_item": "0201.10.01", "before": "20%", "after": "Ex.", "effective": "2027-01-01"}]
    assert report["matches"] == 1 and report["review"] == 0
    text = readings.summary(report)
    assert "Aviso de IA (no es fuente)" in text
    assert "nota 1: 0201.10.01 20% → Ex. (2027-01-01) | Modifica la Tarifa." in text
    assert "nota 2: solo en la IA 0101.21.01 | Cita fracciones." in text
    assert text.index("Aviso de IA") > text.index("2026-12-22: SIDOF")


def test_a_missing_ai_file_leaves_the_notice_empty_and_the_run_goes_on(tmp_path):
    notice = _with_ai(tmp_path, lambda d: None)["ai_notice"][0]
    assert notice == {"date": "2026-12-22", "status": "sin archivo de revisión de IA en dof-diff-lab", "notes": []}


@pytest.mark.parametrize("content", [b"{no es json", b"[]", json.dumps({"notas": [{"title": "sin code"}]}).encode(),
                                     json.dumps({"notas": [{"code": "1", "ai_changes": "20%"}]}).encode(),
                                     json.dumps({"notas": [{"code": "1", "tariff_items_only_in_ai": [{"x": 1}]}]}).encode(),
                                     b"\xff\xfe"])
def test_a_malformed_ai_file_leaves_the_notice_empty_with_its_reason(tmp_path, content):
    report = _with_ai(tmp_path, lambda d: content)
    notice = report["ai_notice"][0]
    assert notice["notes"] == [] and notice["status"].startswith("archivo mal formado, sin usar: ")
    assert report["matches"] == 1


def test_an_unreadable_ai_file_does_not_stop_the_run(tmp_path):
    def down(day):
        raise RuntimeError("no se pudo descargar la revisión de IA de dof-diff-lab")
    notice = _with_ai(tmp_path, down)["ai_notice"][0]
    assert notice["notes"] == [] and notice["status"].startswith("no se pudo leer: ")


def test_the_ai_review_is_its_own_release_file_and_a_404_is_no_file(monkeypatch):
    import urllib.error
    urlopen, calls = _fail_with([urllib.error.HTTPError("u", 404, "Not Found", {}, None)])
    monkeypatch.setattr(readings.urllib.request, "urlopen", urlopen)
    assert readings.download_ai_review(date(2026, 12, 28)) is None
    assert calls == ["https://github.com/jccontrerasg08-cpu/dof-diff-lab/releases/download/texto-2026-12/2026-12-28.revision-ia.json"]
