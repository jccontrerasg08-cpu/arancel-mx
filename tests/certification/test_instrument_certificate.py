from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import duckdb
import pytest

from arancel_mx.certification.instrument_certificate import (
    ARTIFACT_FIELDS,
    PARSER_VERSION,
    build_instrument_certificate,
    sha256_bytes,
    validate_instrument_artifact,
    verify_instrument_certificate,
)
from arancel_mx.parsers.legal_operations import create_operation
from arancel_mx.parsers.legal_tariff_operations import extract_tariff_operations
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from arancel_mx.sources.sidof import notes_by_date_url
from arancel_mx.static_api import LEGAL_CERTIFICATION
from scripts.verify_instrument_certificate import main

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "instrument-certification-v1.schema.json").read_text(encoding="utf-8"))
PIPELINE = (ROOT / ".github" / "workflows" / "official-data-pipeline.yml").read_text(encoding="utf-8")
TARIFA16 = ROOT / "tests" / "fixtures" / "pdf" / "decrees" / "LIGIE_2022_tarifa16_13oct26.pdf"
SOURCE_URL = "https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16_13oct26.pdf"
SIDOF_URL = "https://sidof.segob.gob.mx/notas/getNewsletter/13-10-2026/Matutina/330185"
NOTE_HTML = (
    b'<a href="/notas/docFuente/5800977">PDF</a>'
    b'<a href="/notas/getNewsletter/13-10-2026/Matutina/330185">Edition</a>'
)
WINDOW = (date(2026, 10, 13), date(2026, 10, 13))
RELEASE_ID = "data-2026.10.12"
NOTE_ID = 5800977
PUBLISHED = "2026-10-13"
EFFECTIVE = "2026-10-14"
EFFECTIVE_TO = "2031-10-15"
ARTICLE = "Artículo Único"
SCOPE = "fraction"
CODE = "98030001"


def _write_json(path: Path, payload: object) -> str:
    path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return sha256(path.read_bytes()).hexdigest()


def _legal_baseline() -> list[dict]:
    return [
        {"code": CODE, "field": "igi", "value": "10", "effective_from": "2022-12-12", "effective_to": None},
        {"code": CODE, "field": "ige", "value": "Ex.", "effective_from": "2022-12-12", "effective_to": None},
    ]


def _reference() -> list[dict]:
    return [
        {"code": CODE, "field": "igi", "value": "10", "effective_from": "2022-12-12", "effective_to": EFFECTIVE},
        {"code": CODE, "field": "igi", "value": "Ex.", "effective_from": EFFECTIVE, "effective_to": EFFECTIVE_TO},
        {"code": CODE, "field": "ige", "value": "Ex.", "effective_from": "2022-12-12", "effective_to": None},
    ]


def _operation(digest: str, *, source_url: str = SOURCE_URL, evidence: str = "Synthetic fixture") -> dict:
    extracted = extract_tariff_operations(
        TARIFA16,
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        source_url=SOURCE_URL,
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        article=ARTICLE,
        scope=SCOPE,
        baseline={CODE: {"igi": "10", "ige": "Ex."}},
    )
    operation = extracted.operations[0].to_dict()
    if source_url == SOURCE_URL and digest == operation["sha256"] and evidence == "Synthetic fixture":
        return operation
    return create_operation(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        sha256=digest,
        source_url=source_url,
        page=operation["page"],
        article=ARTICLE,
        evidence=evidence,
        kind="UPDATE_IGI",
        code=CODE,
        scope=SCOPE,
        before="10",
        after="Ex.",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
    ).to_dict()


_MONTHS = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()
TARIFF_TITLE = "Decreto por el que se modifica la Tarifa de la Ley de los Impuestos Generales de Importación"


def _catalog_day(day: date) -> str:
    return f"{day:%d}-{_MONTHS[day.month - 1]}-{day.year}"


def _note(*, note_id: int, edition_id: int, day: date, title: str = TARIFF_TITLE) -> dict:
    return {
        "cod_nota": note_id,
        "cod_diario": edition_id,
        "published_on": day.isoformat(),
        "edition": "MAT",
        "section": "1",
        "title": title,
        "organism": "SE",
        "page": 1,
        "has_doc": True,
        "has_pdf": True,
    }


def attach_discovery_completeness(
    tmp_path: Path,
    discovery: dict,
    *,
    day: date,
    note: dict,
) -> tuple[str, Path]:
    """Archive a strictly interior catalog, ledger, index, and SIDOF capture."""
    before = date.fromordinal(day.toordinal() - 1)
    after = date.fromordinal(day.toordinal() + 1)
    catalog = {
        "total_object": 3,
        "list": [
            {"cod_diario": str(note["cod_diario"] + 2), "fecha": _catalog_day(after), "edicion": "MAT"},
            {"cod_diario": str(note["cod_diario"]), "fecha": _catalog_day(day), "edicion": "MAT"},
            {"cod_diario": str(note["cod_diario"] + 1), "fecha": _catalog_day(before), "edicion": "MAT"},
        ],
    }
    catalog_bytes = json.dumps(catalog).encode()
    catalog_digest = sha256(catalog_bytes).hexdigest()
    (tmp_path / catalog_digest).write_bytes(catalog_bytes)
    ledger_path = tmp_path / "dof-ledger.jsonl"
    DiscoveryLedger(ledger_path).append(
        day=day, status="complete", editions=["MAT"], notes=[note],
    )
    html = (
        f"Fecha: {day:%d/%m/%Y} - Edición Matutina\n"
        f'<a href="nota_detalle.php?codigo={note["cod_nota"]}">nota</a>\n'
    ).encode()
    index_digest = sha256(html).hexdigest()
    (tmp_path / index_digest).write_bytes(html)
    payload = {
        "messageCode": 200,
        "response": "OK",
        "NotasMatutinas": [{
            "codNota": note["cod_nota"],
            "codDiario": note["cod_diario"],
            "fecha": day.strftime("%d-%m-%Y"),
            "codSeccion": note["section"],
            "titulo": note["title"],
            "codOrgaDos": note["organism"],
            "pagina": note["page"],
            "existeDoc": "S",
            "existePdf": "S",
        }],
    }
    capture = json.dumps(payload, ensure_ascii=False).encode()
    capture_digest = sha256(capture).hexdigest()
    (tmp_path / capture_digest).write_bytes(capture)
    discovery["edition_catalog"] = {
        "url": "https://diariooficial.gob.mx/BB_menuPrincipal.php",
        "sha256": catalog_digest,
    }
    discovery["verified_index_headings"] = [{
        "date": day.isoformat(),
        "edition": "MAT",
        "ids": [],
        "url": f"https://dof.gob.mx/index.php?year={day.year}&month={day:%m}&day={day:%d}&edicion=MAT",
        "sha256": index_digest,
    }]
    discovery["sidof_day_captures"] = [{
        "date": day.isoformat(),
        "url": notes_by_date_url(day),
        "sha256": capture_digest,
    }]
    return catalog_digest, ledger_path


def _discovery(*, untitled: list[int] | None = None, extra_candidate: bool = False) -> dict:
    candidates = [{
        "cod_nota": NOTE_ID, "published_on": PUBLISHED, "edition": "MAT", "cod_diario": 123,
        "title": TARIFF_TITLE,
    }]
    if extra_candidate:
        candidates.append({
            "cod_nota": 3, "published_on": PUBLISHED, "edition": "MAT", "cod_diario": 123,
            "title": TARIFF_TITLE,
        })
    return {
        "status": "ok",
        "days_checked": [PUBLISHED],
        "failures": [],
        "backfill_remaining": False,
        "candidates": candidates,
        "unclassified_untitled_notes": untitled or [],
    }


@pytest.fixture
def prepared(tmp_path: Path):
    document = TARIFA16.read_bytes()
    digest = sha256(document).hexdigest()
    (tmp_path / digest).write_bytes(document)
    baseline = tmp_path / "baseline.json"
    baseline.write_bytes(b'{"release":"pinned-baseline"}')
    baseline_sha = sha256_bytes(baseline.read_bytes())
    legal_baseline = tmp_path / "legal-baseline.json"
    legal_baseline_sha = _write_json(legal_baseline, _legal_baseline())
    reference = tmp_path / "reference.json"
    reference_sha = _write_json(reference, _reference())
    operation = _operation(digest)
    discovery = _discovery()
    catalog_digest, ledger_path = attach_discovery_completeness(
        tmp_path, discovery, day=WINDOW[0], note=_note(note_id=NOTE_ID, edition_id=123, day=WINDOW[0]),
    )
    review = [{"note_id": NOTE_ID, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": digest}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=baseline_sha,
        operations=[operation],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=discovery,
        instrument_review=review,
    )
    return {
        "tmp_path": tmp_path,
        "digest": digest,
        "baseline": baseline,
        "baseline_sha": baseline_sha,
        "operation": operation,
        "discovery": discovery,
        "review": review,
        "artifact": artifact,
        "catalog_digest": catalog_digest,
        "ledger_path": ledger_path,
        "legal_baseline": legal_baseline,
        "legal_baseline_sha": legal_baseline_sha,
        "reference": reference,
        "reference_sha": reference_sha,
    }


def _verify(prepared, **overrides):
    values = {
        "artifact": prepared["artifact"],
        "evidence_dir": prepared["tmp_path"],
        "baseline_path": prepared["baseline"],
        "expected_baseline_release_id": RELEASE_ID,
        "expected_baseline_sha256": prepared["baseline_sha"],
        "discovery_report": prepared["discovery"],
        "discovery_window": WINDOW,
        "instrument_review": prepared["review"],
        "edition_catalog_sha256": prepared["catalog_digest"],
        "discovery_ledger": prepared["ledger_path"],
        "legal_baseline_path": prepared["legal_baseline"],
        "expected_legal_baseline_sha256": prepared["legal_baseline_sha"],
        "reference_path": prepared["reference"],
        "expected_reference_sha256": prepared["reference_sha"],
        "effective_as_of": date.fromisoformat(EFFECTIVE),
        "article": ARTICLE,
        "scope": SCOPE,
        "transitory_effective_from": EFFECTIVE,
        "transitory_effective_to": EFFECTIVE_TO,
    }
    if "nico_baseline" not in overrides and "nico_reference" not in overrides:
        values.update(_nico_inputs(prepared["tmp_path"]))
    values.update(overrides)
    artifact = values.pop("artifact")
    return verify_instrument_certificate(artifact, **values)


def test_schema_required_fields_match_the_canonical_artifact():
    assert SCHEMA["required"] == list(ARTIFACT_FIELDS)
    assert SCHEMA["additionalProperties"] is False
    assert "publishable" not in SCHEMA["properties"]


def test_builder_and_verifier_are_deterministic_and_never_publishable(prepared):
    first = prepared["artifact"]
    second = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[prepared["operation"]],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=prepared["review"],
    )
    assert first == second
    assert first["parser_version"] == PARSER_VERSION
    assert first["signature_authenticity"]["status"] == "not_applicable"
    assert "HTTPS" in first["signature_authenticity"]["reason"]
    report = _verify(prepared)
    assert report["shadow_checks_passed"] is True
    assert report["publishable"] is False
    assert report["release_gate_passed"] is False
    assert report["signature_authenticity"]["status"] != "verified"
    assert LEGAL_CERTIFICATION["status"] == "not_certified"


def test_verifier_does_not_trust_a_builder_publishable_boolean(prepared):
    tampered = dict(prepared["artifact"])
    tampered["publishable"] = True
    with pytest.raises(ValueError, match="publication boolean"):
        _verify(prepared, artifact=tampered)


def test_missing_evidence_fails_closed(prepared):
    (prepared["tmp_path"] / prepared["digest"]).unlink()
    with pytest.raises(ValueError, match="missing evidence"):
        _verify(prepared)


def test_tampered_source_fails_closed(prepared):
    (prepared["tmp_path"] / prepared["digest"]).write_bytes(b"substituted official bytes")
    with pytest.raises(ValueError, match="tampered source"):
        _verify(prepared)


def test_stale_baseline_fails_closed(prepared):
    with pytest.raises(ValueError, match="stale baseline"):
        _verify(prepared, expected_baseline_release_id="data-2025.12.02")
    other = prepared["tmp_path"] / "other-baseline.json"
    other.write_bytes(b'{"release":"different"}')
    with pytest.raises(ValueError, match="baseline SHA-256"):
        _verify(prepared, baseline_path=other)


def test_incomplete_discovery_and_unresolved_candidate_fail_closed(prepared):
    untitled = _discovery(untitled=[2])
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[prepared["operation"]],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=untitled,
        instrument_review=prepared["review"],
    )
    with pytest.raises(ValueError, match="incomplete discovery"):
        _verify(prepared, artifact=artifact, discovery_report=untitled)

    unresolved = _discovery(extra_candidate=True)
    unresolved_artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[prepared["operation"]],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=unresolved,
        instrument_review=prepared["review"],
    )
    with pytest.raises(ValueError, match="unresolved candidate"):
        _verify(prepared, artifact=unresolved_artifact, discovery_report=unresolved)


def test_partial_or_blocked_instruments_fail_closed(prepared):
    partial = dict(prepared["artifact"])
    partial["tariff_scope"] = [CODE, "99000001"]
    partial["artifact_id"] = "ic-" + "0" * 64
    with pytest.raises(ValueError, match="artifact_id"):
        validate_instrument_artifact(partial)

    rebuilt = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE, "99000001"],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[prepared["operation"]],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=prepared["review"],
    )
    with pytest.raises(ValueError, match="partial instrument"):
        _verify(prepared, artifact=rebuilt)

    blocked_review = [{"note_id": NOTE_ID, "operation_ids": [], "disposition": "blocked", "reason": "unsupported layout"}]
    blocked = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[],
        disposition="blocked",
        blocked_reason="unsupported layout",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=blocked_review,
    )
    with pytest.raises(ValueError, match="blocked instrument"):
        _verify(prepared, artifact=blocked, instrument_review=blocked_review)


def test_unknown_operation_and_claimed_signature_fail_closed(prepared):
    unknown = create_operation(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        sha256=prepared["digest"],
        source_url=SOURCE_URL,
        page=2,
        article=ARTICLE,
        evidence="Synthetic fixture",
        kind="UNKNOWN",
        code=CODE,
        scope=SCOPE,
        before="10",
        after="Ex.",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
    ).to_dict()
    review = [{"note_id": NOTE_ID, "operation_ids": [unknown["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[unknown],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=review,
    )
    with pytest.raises(ValueError, match="UNKNOWN operations"):
        _verify(prepared, artifact=artifact, instrument_review=review)

    claimed = dict(prepared["artifact"])
    claimed["signature_authenticity"] = {
        "status": "verified",
        "reason": "HTTPS hostname and SHA-256 matched",
    }
    with pytest.raises(ValueError, match="signature authenticity"):
        validate_instrument_artifact(claimed)


SIGNED_EDITION = ROOT / "tests" / "fixtures" / "pdf" / "sidof" / "330185.pdf"
SIGNED_URL = "https://sidof.segob.gob.mx/notas/getNewsletter/13-10-2026/Matutina/330185"
SIGNED_NOTE_HTML = (
    b'<a href="/notas/docFuente/5800977">PDF</a>'
    b'<a href="/notas/getNewsletter/13-10-2026/Matutina/330185">Edition</a>'
)
SIGNED_WINDOW = (date(2026, 10, 13), date(2026, 10, 13))


def _nico_snapshot(path: Path, *, day: str, igi: str, ige: str = "Ex.") -> tuple[Path, str]:
    path.unlink(missing_ok=True)
    with duckdb.connect(str(path)) as db:
        db.execute(
            "CREATE TABLE dataset_release (dataset_version VARCHAR, effective_as_of DATE, validation_status VARCHAR)"
        )
        db.execute("INSERT INTO dataset_release VALUES (?, ?, 'passed')", (day, day))
        db.execute("""
            CREATE TABLE canonical_record (
                code VARCHAR, fraccion8 VARCHAR, level VARCHAR, values_from_level VARCHAR,
                igi_text VARCHAR, ige_text VARCHAR, is_current BOOLEAN
            )
        """)
        db.execute(
            "INSERT INTO canonical_record VALUES (?, ?, 'fraccion8', 'fraccion8', ?, ?, true)",
            [CODE, CODE, igi, ige],
        )
        db.execute(
            "INSERT INTO canonical_record VALUES (?, ?, 'nico10', 'fraccion8', ?, ?, true)",
            ["9803000100", CODE, igi, ige],
        )
    return path, sha256(path.read_bytes()).hexdigest()


def _nico_inputs(tmp_path: Path) -> dict:
    baseline = _nico_snapshot(tmp_path / "nico-baseline.duckdb", day="2026-10-13", igi="10")
    reference = _nico_snapshot(tmp_path / "nico-reference.duckdb", day=EFFECTIVE, igi="Ex.")
    return {"nico_baseline": baseline, "nico_reference": reference}


def _replay_inputs(tmp_path: Path) -> dict:
    legal_baseline = tmp_path / "legal-baseline.json"
    reference = tmp_path / "reference.json"
    return {
        "legal_baseline_path": legal_baseline,
        "expected_legal_baseline_sha256": _write_json(legal_baseline, _legal_baseline()),
        "reference_path": reference,
        "expected_reference_sha256": _write_json(reference, _reference()),
        "effective_as_of": date.fromisoformat(EFFECTIVE),
        "article": ARTICLE,
        "scope": SCOPE,
        **_nico_inputs(tmp_path),
        "transitory_effective_from": EFFECTIVE,
        "transitory_effective_to": EFFECTIVE_TO,
    }


def _signed_operation(pdf_path: Path, note_path: Path, digest: str, note_digest: str, *, page: int | None = None) -> dict:
    extracted = extract_tariff_operations(
        pdf_path,
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        source_url=SIGNED_URL,
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        article=ARTICLE,
        scope=SCOPE,
        baseline={CODE: {"igi": "10", "ige": "Ex."}},
        edition_pages=(4, 5),
        expected_source_sha256=digest,
        note_html_path=note_path,
        expected_note_sha256=note_digest,
    )
    operation = extracted.operations[0].to_dict()
    if page is None:
        return operation
    return create_operation(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        sha256=digest,
        source_url=SIGNED_URL,
        page=page,
        article=ARTICLE,
        evidence=operation["evidence"],
        kind="UPDATE_IGI",
        code=CODE,
        scope=SCOPE,
        before="10",
        after="Ex.",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
    ).to_dict()


def _signed_discovery() -> dict:
    return {
        "status": "ok",
        "days_checked": ["2026-10-13"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": [{
            "cod_nota": 5800977, "published_on": "2026-10-13", "edition": "MAT", "cod_diario": 330185,
            "title": TARIFF_TITLE,
        }],
        "unclassified_untitled_notes": [],
    }


def test_unsigned_sidof_pdf_fails_closed(tmp_path: Path):
    pdf = b"%PDF-sidof edition"
    digest = sha256(pdf).hexdigest()
    (tmp_path / digest).write_bytes(pdf)
    note_digest = sha256(NOTE_HTML).hexdigest()
    (tmp_path / note_digest).write_bytes(NOTE_HTML)
    baseline = tmp_path / "baseline.json"
    baseline.write_bytes(b"baseline")
    baseline_sha = sha256_bytes(baseline.read_bytes())
    operation = _operation(
        digest,
        source_url=SIDOF_URL,
        evidence=f"Synthetic fixture | SHA-256 ficha SIDOF={note_digest}",
    )
    discovery = _discovery()
    catalog_digest, ledger_path = attach_discovery_completeness(
        tmp_path, discovery, day=WINDOW[0],         note=_note(note_id=NOTE_ID, edition_id=330185, day=WINDOW[0]),
    )
    review = [{"note_id": NOTE_ID, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=330185,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SIDOF_URL],
        source_documents=[
            {"role": "edition_pdf", "url": SIDOF_URL, "sha256": digest},
            {"role": "sidof_note_html", "url": "https://sidof.segob.gob.mx/notas/5800977", "sha256": note_digest},
        ],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=baseline_sha,
        operations=[operation],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=discovery,
        instrument_review=review,
    )
    assert artifact["signature_authenticity"]["status"] == "unverified"
    with pytest.raises(ValueError, match="signature|PDF"):
        verify_instrument_certificate(
            artifact,
            evidence_dir=tmp_path,
            baseline_path=baseline,
            expected_baseline_release_id=RELEASE_ID,
            expected_baseline_sha256=baseline_sha,
            discovery_report=discovery,
            discovery_window=WINDOW,
            instrument_review=review,
            edition_catalog_sha256=catalog_digest,
            discovery_ledger=ledger_path,
            edition_pages=(4, 5),
            **_replay_inputs(tmp_path),
        )


def test_official_signed_edition_integrity_does_not_claim_authenticity(tmp_path: Path):
    pdf = SIGNED_EDITION.read_bytes()
    digest = sha256(pdf).hexdigest()
    assert digest == "0e41ca4a9a0aeb4c3dab4f8302537f8940b51f99c61311444b3f1f9456ed0bd2"
    (tmp_path / digest).write_bytes(pdf)
    note_digest = sha256(SIGNED_NOTE_HTML).hexdigest()
    (tmp_path / note_digest).write_bytes(SIGNED_NOTE_HTML)
    baseline = tmp_path / "baseline.json"
    baseline.write_bytes(b"baseline")
    baseline_sha = sha256_bytes(baseline.read_bytes())
    operation = _signed_operation(tmp_path / digest, tmp_path / note_digest, digest, note_digest)
    discovery = _signed_discovery()
    catalog_digest, ledger_path = attach_discovery_completeness(
        tmp_path,
        discovery,
        day=SIGNED_WINDOW[0],
        note=_note(note_id=5800977, edition_id=330185, day=SIGNED_WINDOW[0]),
    )
    review = [{"note_id": 5800977, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=5800977,
        edition_id=330185,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SIGNED_URL],
        source_documents=[
            {"role": "edition_pdf", "url": SIGNED_URL, "sha256": digest},
            {"role": "sidof_note_html", "url": "https://sidof.segob.gob.mx/notas/5800977", "sha256": note_digest},
        ],
        tariff_scope=["98030001"],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=baseline_sha,
        operations=[operation],
        disposition="operations",
        discovery_window=SIGNED_WINDOW,
        discovery_report=discovery,
        instrument_review=review,
    )
    report = verify_instrument_certificate(
        artifact,
        evidence_dir=tmp_path,
        baseline_path=baseline,
        expected_baseline_release_id=RELEASE_ID,
        expected_baseline_sha256=baseline_sha,
        discovery_report=discovery,
        discovery_window=SIGNED_WINDOW,
        instrument_review=review,
        edition_catalog_sha256=catalog_digest,
        discovery_ledger=ledger_path,
        edition_pages=(4, 5),
        **_replay_inputs(tmp_path),
    )
    integrity = report["signature_integrity"]
    assert integrity["digest_valid"] is True
    assert integrity["chain_valid"] is True
    assert integrity["whole_document"] is True
    assert integrity["authenticity"] == "unverified"
    assert integrity["signer_authorization"] == "unverified"
    assert integrity["revocation_status"] == "unknown"
    assert integrity["independent_signing_time"] == "unknown"
    assert report["signature_authenticity"]["status"] == "unverified"
    assert report["publishable"] is False

    tampered = bytearray(pdf)
    tampered[10] ^= 0x01
    (tmp_path / digest).write_bytes(tampered)
    with pytest.raises(ValueError, match="tampered source"):
        verify_instrument_certificate(
            artifact,
            evidence_dir=tmp_path,
            baseline_path=baseline,
            expected_baseline_release_id=RELEASE_ID,
            expected_baseline_sha256=baseline_sha,
            discovery_report=discovery,
            discovery_window=SIGNED_WINDOW,
            instrument_review=review,
            edition_catalog_sha256=catalog_digest,
            discovery_ledger=ledger_path,
            edition_pages=(4, 5),
            **_replay_inputs(tmp_path),
        )

    (tmp_path / digest).write_bytes(pdf)
    outside = _signed_operation(tmp_path / digest, tmp_path / note_digest, digest, note_digest, page=999)
    outside_review = [{"note_id": 5800977, "operation_ids": [outside["operation_id"]]}]
    outside_artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=5800977,
        edition_id=330185,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SIGNED_URL],
        source_documents=[
            {"role": "edition_pdf", "url": SIGNED_URL, "sha256": digest},
            {"role": "sidof_note_html", "url": "https://sidof.segob.gob.mx/notas/5800977", "sha256": note_digest},
        ],
        tariff_scope=["98030001"],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=baseline_sha,
        operations=[outside],
        disposition="operations",
        discovery_window=SIGNED_WINDOW,
        discovery_report=discovery,
        instrument_review=outside_review,
    )
    with pytest.raises(ValueError, match="outside the signed edition"):
        verify_instrument_certificate(
            outside_artifact,
            evidence_dir=tmp_path,
            baseline_path=baseline,
            expected_baseline_release_id=RELEASE_ID,
            expected_baseline_sha256=baseline_sha,
            discovery_report=discovery,
            discovery_window=SIGNED_WINDOW,
            instrument_review=outside_review,
            edition_catalog_sha256=catalog_digest,
            discovery_ledger=ledger_path,
            edition_pages=(4, 5),
            **_replay_inputs(tmp_path),
        )


def test_cli_reports_shadow_success_and_fail_closed_errors(prepared, capsys):
    artifact_path = prepared["tmp_path"] / "artifact.json"
    discovery_path = prepared["tmp_path"] / "discovery.json"
    review_path = prepared["tmp_path"] / "review.json"
    artifact_path.write_text(json.dumps(prepared["artifact"]), encoding="utf-8")
    discovery_path.write_text(json.dumps(prepared["discovery"]), encoding="utf-8")
    review_path.write_text(json.dumps(prepared["review"]), encoding="utf-8")
    nico = _nico_inputs(prepared["tmp_path"])
    args = [
        "--artifact", str(artifact_path),
        "--evidence-dir", str(prepared["tmp_path"]),
        "--baseline", str(prepared["baseline"]),
        "--expected-baseline-release-id", RELEASE_ID,
        "--expected-baseline-sha256", prepared["baseline_sha"],
        "--discovery-report", str(discovery_path),
        "--discovery-window", PUBLISHED, PUBLISHED,
        "--instrument-review", str(review_path),
        "--edition-catalog-sha256", prepared["catalog_digest"],
        "--discovery-ledger", str(prepared["ledger_path"]),
        "--legal-baseline", str(prepared["legal_baseline"]),
        "--expected-legal-baseline-sha256", prepared["legal_baseline_sha"],
        "--reference", str(prepared["reference"]),
        "--expected-reference-sha256", prepared["reference_sha"],
        "--as-of", EFFECTIVE,
        "--article", ARTICLE,
        "--scope", SCOPE,
        "--nico-baseline", str(nico["nico_baseline"][0]), nico["nico_baseline"][1],
        "--nico-reference", str(nico["nico_reference"][0]), nico["nico_reference"][1],
        "--transitory-effective-from", EFFECTIVE,
        "--transitory-effective-to", EFFECTIVE_TO,
    ]
    assert main(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["publishable"] is False
    (prepared["tmp_path"] / prepared["digest"]).write_bytes(b"tampered")
    assert main(args) == 1
    assert "tampered source" in capsys.readouterr().err


@pytest.mark.parametrize("mutation,message", [
    ({"mode": "publish"}, "shadow mode"),
    ({"parser_version": "other"}, "parser_version"),
    ({"schema_version": "other"}, "schema_version"),
    ({"edition_name": "Nocturna"}, "edition_name"),
    ({"source_urls": ["http://www.diputados.gob.mx/doc.pdf"]}, "official HTTPS"),
    ({"note_id": 0}, "positive integer"),
])
def test_schema_rejects_noncanonical_or_unofficial_artifacts(prepared, mutation, message):
    artifact = dict(prepared["artifact"])
    artifact.update(mutation)
    with pytest.raises(ValueError, match=message):
        validate_instrument_artifact(artifact)


def test_verifier_rejects_tampered_discovery_or_review_hashes(prepared):
    discovery = dict(prepared["discovery"])
    discovery["status"] = "degraded"
    with pytest.raises(ValueError, match="discovery report hash"):
        _verify(prepared, discovery_report=discovery)
    review = [{"note_id": NOTE_ID, "operation_ids": ["op-" + "a" * 64]}]
    with pytest.raises(ValueError, match="instrument review hash"):
        _verify(prepared, instrument_review=review)


def test_unavailable_index_duplicate_id_and_contradictory_receipt_fail_closed(prepared):
    index_digest = prepared["discovery"]["verified_index_headings"][0]["sha256"]
    (prepared["tmp_path"] / index_digest).unlink()
    with pytest.raises(ValueError, match="incomplete discovery"):
        _verify(prepared)
    html = (
        f"Fecha: {WINDOW[0]:%d/%m/%Y} - Edición Matutina\n"
        f'<a href="nota_detalle.php?codigo={NOTE_ID}">nota</a>\n'
    ).encode()
    (prepared["tmp_path"] / index_digest).write_bytes(html)

    note = _note(note_id=NOTE_ID, edition_id=123, day=WINDOW[0])
    DiscoveryLedger(prepared["ledger_path"]).append(
        day=WINDOW[0], status="complete", editions=["MAT"], notes=[note, note],
    )
    with pytest.raises(ValueError, match="duplicate note ID"):
        _verify(prepared)

    DiscoveryLedger(prepared["ledger_path"]).append(
        day=WINDOW[0],
        status="complete",
        editions=["MAT"],
        notes=[{**note, "title": "Acuerdo arancelario distinto"}],
    )
    with pytest.raises(ValueError, match="incomplete discovery"):
        _verify(prepared)


def test_missing_sidof_capture_fails_closed(prepared):
    discovery = dict(prepared["discovery"])
    discovery["sidof_day_captures"] = []
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[prepared["operation"]],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=discovery,
        instrument_review=prepared["review"],
    )
    with pytest.raises(ValueError, match="incomplete discovery"):
        _verify(prepared, artifact=artifact, discovery_report=discovery)


def test_blocked_extraction_and_reference_mismatch_reject_the_whole_instrument(prepared):
    bad_reference = prepared["tmp_path"] / "bad-reference.json"
    bad_sha = _write_json(bad_reference, [
        {**row, "value": "15"} if row["field"] == "igi" and row["effective_from"] == EFFECTIVE else row
        for row in _reference()
    ])
    with pytest.raises(ValueError, match="reconciliation failed"):
        _verify(prepared, reference_path=bad_reference, expected_reference_sha256=bad_sha)

    wrong_baseline = prepared["tmp_path"] / "wrong-legal-baseline.json"
    wrong_sha = _write_json(wrong_baseline, [
        {**row, "value": "5"} if row["field"] == "igi" else row
        for row in _legal_baseline()
    ])
    with pytest.raises(ValueError, match="blocked instrument|precondition failed|partial instrument"):
        _verify(prepared, legal_baseline_path=wrong_baseline, expected_legal_baseline_sha256=wrong_sha)


@pytest.mark.parametrize("kind", [
    "CREATE_FRACTION", "DELETE_FRACTION", "CREATE_NICO", "DELETE_NICO", "UPDATE_NICO",
    "TEMPORARY_RATE", "SCHEDULED_RATE", "REPEAL", "CORRIGENDUM",
])
def test_unsupported_legal_effect_blocks_the_whole_instrument(prepared, kind):
    operation = create_operation(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        sha256=prepared["digest"],
        source_url=SOURCE_URL,
        page=2,
        article=ARTICLE,
        evidence="unsupported effect",
        kind=kind,
        code=CODE,
        scope=SCOPE,
        before="10",
        after="Ex.",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
    ).to_dict()
    review = [{"note_id": NOTE_ID, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE],
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[operation],
        disposition="operations",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=review,
    )
    with pytest.raises(ValueError, match=f"unsupported legal effect: {kind}"):
        _verify(prepared, artifact=artifact, instrument_review=review)


def test_nico_parent_mismatch_and_date_boundary_fail_closed(prepared):
    with pytest.raises(ValueError, match="as-of precedes"):
        _verify(prepared, effective_as_of=date.fromisoformat(PUBLISHED))
    nico = _nico_inputs(prepared["tmp_path"])
    bad = _nico_snapshot(prepared["tmp_path"] / "nico-mismatch.duckdb", day=EFFECTIVE, igi="10")
    with pytest.raises(ValueError, match="NICO inheritance"):
        _verify(prepared, nico_baseline=nico["nico_baseline"], nico_reference=bad)


def test_uninterpreted_or_mismatched_transitory_blocks_the_instrument(prepared):
    with pytest.raises(ValueError, match="uninterpreted transitory"):
        _verify(prepared, transitory_effective_from=None, transitory_effective_to=None)
    with pytest.raises(ValueError, match="transitory disposition dates"):
        _verify(prepared, transitory_effective_from="2026-10-15")
    empty = prepared["tmp_path"] / "empty-reference.json"
    empty_sha = _write_json(empty, [])
    with pytest.raises(ValueError, match="non-empty"):
        _verify(prepared, reference_path=empty, expected_reference_sha256=empty_sha)


def test_missing_reference_nico_and_ledger_fail_closed(prepared):
    reference_bytes = prepared["reference"].read_bytes()
    prepared["reference"].unlink()
    with pytest.raises(ValueError, match="missing reference"):
        _verify(prepared)
    prepared["reference"].write_bytes(reference_bytes)

    nico = _nico_inputs(prepared["tmp_path"])
    nico["nico_reference"][0].unlink()
    with pytest.raises(ValueError, match="NICO snapshot missing"):
        _verify(prepared, nico_baseline=nico["nico_baseline"], nico_reference=nico["nico_reference"])

    prepared["ledger_path"].unlink()
    with pytest.raises(ValueError, match="missing discovery ledger"):
        _verify(prepared)


def test_tampered_discovery_ledger_fails_closed(prepared):
    raw = prepared["ledger_path"].read_bytes()
    prepared["ledger_path"].write_bytes(raw.replace(b'"complete"', b'"failed"', 1))
    with pytest.raises(ValueError, match="event hash mismatch"):
        _verify(prepared)


def test_failed_shadow_verification_can_be_retried_with_restored_evidence(prepared):
    nico = _nico_inputs(prepared["tmp_path"])
    source = prepared["tmp_path"] / prepared["digest"]
    pinned = {
        "source": source.read_bytes(),
        "baseline": prepared["baseline"].read_bytes(),
        "legal_baseline": prepared["legal_baseline"].read_bytes(),
        "reference": prepared["reference"].read_bytes(),
        "ledger": prepared["ledger_path"].read_bytes(),
        "nico_baseline": nico["nico_baseline"][0].read_bytes(),
        "nico_reference": nico["nico_reference"][0].read_bytes(),
    }
    first = _verify(prepared, **nico)
    source.write_bytes(b"substituted official bytes")
    with pytest.raises(ValueError, match="tampered source"):
        _verify(prepared, **nico)
    source.write_bytes(pinned["source"])
    second = _verify(prepared, **nico)
    assert first == second
    assert second["publishable"] is False
    assert second["release_gate_passed"] is False
    assert source.read_bytes() == pinned["source"]
    assert prepared["baseline"].read_bytes() == pinned["baseline"]
    assert prepared["legal_baseline"].read_bytes() == pinned["legal_baseline"]
    assert prepared["reference"].read_bytes() == pinned["reference"]
    assert prepared["ledger_path"].read_bytes() == pinned["ledger"]
    assert nico["nico_baseline"][0].read_bytes() == pinned["nico_baseline"]
    assert nico["nico_reference"][0].read_bytes() == pinned["nico_reference"]


def _no_change_inputs(prepared):
    legal = [
        {"code": CODE, "field": "igi", "value": "Ex.", "effective_from": "2022-12-12", "effective_to": None},
        {"code": CODE, "field": "ige", "value": "Ex.", "effective_from": "2022-12-12", "effective_to": None},
    ]
    legal_sha = _write_json(prepared["legal_baseline"], legal)
    reference_sha = _write_json(prepared["reference"], legal)
    review = [{"note_id": NOTE_ID, "operation_ids": [], "disposition": "no_change"}]
    nico = {
        "nico_baseline": _nico_snapshot(
            prepared["tmp_path"] / "nico-baseline.duckdb", day="2026-10-13", igi="Ex.",
        ),
        "nico_reference": _nico_snapshot(
            prepared["tmp_path"] / "nico-reference.duckdb", day=EFFECTIVE, igi="Ex.",
        ),
    }
    return legal_sha, reference_sha, review, nico


def _no_change_artifact(prepared, review, *, tariff_scope=None):
    return build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=NOTE_ID,
        edition_id=123,
        edition_name="Matutina",
        published_at=PUBLISHED,
        effective_from=EFFECTIVE,
        effective_to=EFFECTIVE_TO,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=[CODE] if tariff_scope is None else tariff_scope,
        baseline_release_id=RELEASE_ID,
        baseline_sha256=prepared["baseline_sha"],
        operations=[],
        disposition="no_change",
        discovery_window=WINDOW,
        discovery_report=prepared["discovery"],
        instrument_review=review,
    )


def test_reviewed_no_change_reconciles_unchanged_nico_inheritance(prepared):
    legal_sha, reference_sha, review, nico = _no_change_inputs(prepared)
    artifact = _no_change_artifact(prepared, review)
    report = _verify(
        prepared,
        artifact=artifact,
        instrument_review=review,
        expected_legal_baseline_sha256=legal_sha,
        expected_reference_sha256=reference_sha,
        **nico,
    )
    assert report["shadow_checks_passed"] is True
    assert report["publishable"] is False
    assert report["shadow_replay"]["extracted_operation_ids"] == []
    assert report["shadow_replay"]["nico_reconciliation"]["matches"] is True


def test_no_change_rejects_empty_or_uncovered_tariff_scope(prepared):
    legal_sha, reference_sha, review, nico = _no_change_inputs(prepared)
    with pytest.raises(ValueError, match="tariff_scope must be a non-empty list"):
        _no_change_artifact(prepared, review, tariff_scope=[])

    artifact = _no_change_artifact(prepared, review, tariff_scope=[CODE, "99000001"])
    with pytest.raises(ValueError, match="tariff scope is not covered"):
        _verify(
            prepared,
            artifact=artifact,
            instrument_review=review,
            expected_legal_baseline_sha256=legal_sha,
            expected_reference_sha256=reference_sha,
            **nico,
        )

    bad = _nico_snapshot(prepared["tmp_path"] / "nico-mismatch.duckdb", day=EFFECTIVE, igi="10")
    artifact = _no_change_artifact(prepared, review)
    with pytest.raises(ValueError, match="NICO inheritance"):
        _verify(
            prepared,
            artifact=artifact,
            instrument_review=review,
            expected_legal_baseline_sha256=legal_sha,
            expected_reference_sha256=reference_sha,
            nico_baseline=nico["nico_baseline"],
            nico_reference=bad,
        )


def test_publication_pipeline_does_not_consume_the_shadow_instrument_verifier():
    assert "instrument_certificate" not in PIPELINE
    assert "verify_instrument_certificate" not in PIPELINE
    assert "legal_certification" not in PIPELINE or "not_certified" in (
        ROOT / "src" / "arancel_mx" / "static_api.py"
    ).read_text(encoding="utf-8")
