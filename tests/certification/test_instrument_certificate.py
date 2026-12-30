from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from pathlib import Path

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
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from arancel_mx.sources.sidof import notes_by_date_url
from arancel_mx.static_api import LEGAL_CERTIFICATION
from scripts.verify_instrument_certificate import main

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "instrument-certification-v1.schema.json").read_text(encoding="utf-8"))
PIPELINE = (ROOT / ".github" / "workflows" / "official-data-pipeline.yml").read_text(encoding="utf-8")
SOURCE_URL = "https://www.diputados.gob.mx/LeyesBiblio/ref/ligie_2022/LIGIE_2022_tarifa16.pdf"
SIDOF_URL = "https://sidof.segob.gob.mx/notas/getNewsletter/01-12-2025/Matutina/123"
NOTE_HTML = (
    b'<a href="/notas/docFuente/1">PDF</a>'
    b'<a href="/notas/getNewsletter/01-12-2025/Matutina/123">Edition</a>'
)
WINDOW = (date(2025, 12, 1), date(2025, 12, 1))
RELEASE_ID = "data-2025.12.01"


def _operation(digest: str, *, source_url: str = SOURCE_URL, evidence: str = "Synthetic fixture") -> dict:
    return create_operation(
        instrument_id="tarifa16",
        note_id=1,
        sha256=digest,
        source_url=source_url,
        page=1,
        article="1",
        evidence=evidence,
        kind="UPDATE_IGI",
        code="72091601",
        scope="fraction",
        before="10",
        after="15",
        published_at="2025-12-01",
        effective_from="2026-01-01",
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
        "cod_nota": 1, "published_on": "2025-12-01", "edition": "MAT", "cod_diario": 123,
        "title": TARIFF_TITLE,
    }]
    if extra_candidate:
        candidates.append({
            "cod_nota": 3, "published_on": "2025-12-01", "edition": "MAT", "cod_diario": 123,
            "title": TARIFF_TITLE,
        })
    return {
        "status": "ok",
        "days_checked": ["2025-12-01"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": candidates,
        "unclassified_untitled_notes": untitled or [],
    }


@pytest.fixture
def prepared(tmp_path: Path):
    document = b"%PDF-synthetic instrument bytes"
    digest = sha256(document).hexdigest()
    (tmp_path / digest).write_bytes(document)
    baseline = tmp_path / "baseline.json"
    baseline.write_bytes(b'{"release":"pinned-baseline"}')
    baseline_sha = sha256_bytes(baseline.read_bytes())
    operation = _operation(digest)
    discovery = _discovery()
    catalog_digest, ledger_path = attach_discovery_completeness(
        tmp_path, discovery, day=WINDOW[0], note=_note(note_id=1, edition_id=123, day=WINDOW[0]),
    )
    review = [{"note_id": 1, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": digest}],
        tariff_scope=["72091601"],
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
    }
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
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601"],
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
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601"],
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
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601"],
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
    partial["tariff_scope"] = ["72091601", "72091602"]
    partial["artifact_id"] = "ic-" + "0" * 64
    with pytest.raises(ValueError, match="artifact_id"):
        validate_instrument_artifact(partial)

    rebuilt = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601", "72091602"],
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

    blocked_review = [{"note_id": 1, "operation_ids": [], "disposition": "blocked", "reason": "unsupported layout"}]
    blocked = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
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
        note_id=1,
        sha256=prepared["digest"],
        source_url=SOURCE_URL,
        page=1,
        article="1",
        evidence="Synthetic fixture",
        kind="UNKNOWN",
        code="72091601",
        scope="fraction",
        before="10",
        after="15",
        published_at="2025-12-01",
        effective_from="2026-01-01",
    ).to_dict()
    review = [{"note_id": 1, "operation_ids": [unknown["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601"],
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


def _signed_operation(digest: str, note_digest: str, *, page: int = 5) -> dict:
    return create_operation(
        instrument_id="tarifa16",
        note_id=5800977,
        sha256=digest,
        source_url=SIGNED_URL,
        page=page,
        article="Unico",
        evidence=f"9803.00.01 | SHA-256 ficha SIDOF={note_digest}",
        kind="UPDATE_IGI",
        code="98030001",
        scope="fraction",
        before="10",
        after="Ex.",
        published_at="2026-10-13",
        effective_from="2026-10-14",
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
        tmp_path, discovery, day=WINDOW[0], note=_note(note_id=1, edition_id=123, day=WINDOW[0]),
    )
    review = [{"note_id": 1, "operation_ids": [operation["operation_id"]]}]
    artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SIDOF_URL],
        source_documents=[
            {"role": "edition_pdf", "url": SIDOF_URL, "sha256": digest},
            {"role": "sidof_note_html", "url": "https://sidof.segob.gob.mx/notas/1", "sha256": note_digest},
        ],
        tariff_scope=["72091601"],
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
    operation = _signed_operation(digest, note_digest)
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
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to=None,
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
        )

    (tmp_path / digest).write_bytes(pdf)
    outside = _signed_operation(digest, note_digest, page=999)
    outside_review = [{"note_id": 5800977, "operation_ids": [outside["operation_id"]]}]
    outside_artifact = build_instrument_certificate(
        instrument_id="tarifa16",
        note_id=5800977,
        edition_id=330185,
        edition_name="Matutina",
        published_at="2026-10-13",
        effective_from="2026-10-14",
        effective_to=None,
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
        )


def test_cli_reports_shadow_success_and_fail_closed_errors(prepared, capsys):
    artifact_path = prepared["tmp_path"] / "artifact.json"
    discovery_path = prepared["tmp_path"] / "discovery.json"
    review_path = prepared["tmp_path"] / "review.json"
    artifact_path.write_text(json.dumps(prepared["artifact"]), encoding="utf-8")
    discovery_path.write_text(json.dumps(prepared["discovery"]), encoding="utf-8")
    review_path.write_text(json.dumps(prepared["review"]), encoding="utf-8")
    args = [
        "--artifact", str(artifact_path),
        "--evidence-dir", str(prepared["tmp_path"]),
        "--baseline", str(prepared["baseline"]),
        "--expected-baseline-release-id", RELEASE_ID,
        "--expected-baseline-sha256", prepared["baseline_sha"],
        "--discovery-report", str(discovery_path),
        "--discovery-window", "2025-12-01", "2025-12-01",
        "--instrument-review", str(review_path),
        "--edition-catalog-sha256", prepared["catalog_digest"],
        "--discovery-ledger", str(prepared["ledger_path"]),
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
    review = [{"note_id": 1, "operation_ids": ["op-" + "a" * 64]}]
    with pytest.raises(ValueError, match="instrument review hash"):
        _verify(prepared, instrument_review=review)


def test_unavailable_index_duplicate_id_and_contradictory_receipt_fail_closed(prepared):
    index_digest = prepared["discovery"]["verified_index_headings"][0]["sha256"]
    (prepared["tmp_path"] / index_digest).unlink()
    with pytest.raises(ValueError, match="incomplete discovery"):
        _verify(prepared)
    html = (
        f"Fecha: {WINDOW[0]:%d/%m/%Y} - Edición Matutina\n"
        f'<a href="nota_detalle.php?codigo=1">nota</a>\n'
    ).encode()
    (prepared["tmp_path"] / index_digest).write_bytes(html)

    note = _note(note_id=1, edition_id=123, day=WINDOW[0])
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
        note_id=1,
        edition_id=123,
        edition_name="Matutina",
        published_at="2025-12-01",
        effective_from="2026-01-01",
        effective_to=None,
        source_urls=[SOURCE_URL],
        source_documents=[{"role": "source_pdf", "url": SOURCE_URL, "sha256": prepared["digest"]}],
        tariff_scope=["72091601"],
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


def test_publication_pipeline_does_not_consume_the_shadow_instrument_verifier():
    assert "instrument_certificate" not in PIPELINE
    assert "verify_instrument_certificate" not in PIPELINE
    assert "legal_certification" not in PIPELINE or "not_certified" in (
        ROOT / "src" / "arancel_mx" / "static_api.py"
    ).read_text(encoding="utf-8")
