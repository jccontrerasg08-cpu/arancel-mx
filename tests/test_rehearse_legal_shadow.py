from __future__ import annotations

from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

import duckdb
import pymupdf
import pytest

from arancel_mx.parsers.decrees import explicit_duty_columns, read_explicit_duties
from arancel_mx.parsers.legal_operations import create_operation, parse_rate
from arancel_mx.sources.dof_ledger import DiscoveryLedger
from scripts.rehearse_legal_shadow import main, rehearse
from scripts.watch_dof import watch


def _operation(digest: str, *, effective_from: str = "2026-01-01") -> dict:
    return create_operation(
        instrument_id="synthetic-instrument", note_id=1, sha256=digest,
        source_url="https://example.invalid/synthetic.pdf", page=1,
        article="1", evidence="Synthetic fixture", kind="UPDATE_IGI", code="72091601",
        scope="fraction", before="10", after="15", published_at="2025-12-01",
        effective_from=effective_from,
    ).to_dict()


@pytest.fixture
def prepared_batch(tmp_path):
    document = b"synthetic document bytes"
    digest = sha256(document).hexdigest()
    (tmp_path / digest).write_bytes(document)
    baseline = [
        {"code": "72091601", "field": "igi", "value": "10", "effective_from": "2025-01-01"},
        {"code": "72091601", "field": "ige", "value": "0", "effective_from": "2025-01-01"},
    ]
    operations = [_operation(digest), _operation(digest, effective_from="2027-01-01")]
    return baseline, operations, digest


def test_rehearsal_is_deterministic_and_does_not_certify_publication(tmp_path, prepared_batch):
    baseline, operations, digest = prepared_batch

    def run(rows, ops):
        return rehearse(
            baseline=rows, operations=ops, evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
        )

    result = run(baseline, operations)
    assert result == run(baseline[::-1], operations[::-1])
    assert result["operations_accounted"] == 2
    assert {item["status"] for item in result["operation_outcomes"]} == {"applied", "future"}
    assert {item["sha256"] for item in result["operation_outcomes"]} == {digest}
    assert result["publishable"] is False
    assert result["release_gate_passed"] is False
    assert list(tmp_path.iterdir()) == [tmp_path / digest]


@pytest.mark.parametrize("source_url", [
    "https://sidof.segob.gob.mx/notas/getNewsletter/01-12-2025/Matutina/123",
    "https://sidofqa.segob.gob.mx/dof/sidof/documentos/pdf/123",
])
def test_rehearsal_checks_the_captured_sidof_note(tmp_path, prepared_batch, source_url):
    baseline, operations, _ = prepared_batch
    note_html = b'''
    <a href="/notas/docFuente/1">PDF</a>
    <a href="/notas/getNewsletter/01-12-2025/Matutina/123">Edition</a>
    '''

    def run(content=None, *, include_digest=True):
        operation = operations[0].copy()
        operation.pop("operation_id")
        operation["dependencies"] = tuple(operation["dependencies"])
        operation["source_url"] = source_url
        if include_digest:
            digest = sha256(content if content is not None else note_html).hexdigest()
            operation["evidence"] += f" | SHA-256 ficha SIDOF={digest}"
        op = create_operation(**operation)
        return rehearse(
            baseline=baseline, operations=[op.to_dict()], evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
        )

    with pytest.raises(ValueError, match="missing SIDOF note evidence digest"):
        run(include_digest=False)
    with pytest.raises(ValueError, match="cannot read SIDOF note evidence"):
        run()
    note_file = tmp_path / sha256(note_html).hexdigest()
    note_file.write_bytes(note_html + b"changed")
    with pytest.raises(ValueError, match="SIDOF note HTML does not match"):
        run()
    wrong_note = note_html.replace(b"docFuente/1", b"docFuente/2")
    (tmp_path / sha256(wrong_note).hexdigest()).write_bytes(wrong_note)
    with pytest.raises(ValueError, match="SIDOF note identity differs"):
        run(wrong_note)
    wrong_edition = note_html.replace(b"Matutina/123", b"Matutina/456")
    (tmp_path / sha256(wrong_edition).hexdigest()).write_bytes(wrong_edition)
    with pytest.raises(ValueError, match="SIDOF note edition differs"):
        run(wrong_edition)
    note_file.write_bytes(note_html)
    assert run()["operations_accounted"] == 1


@pytest.mark.parametrize("source_url", [
    "https://sidof.segob.gob.mx/notas/getNewsletter/01-12-2025/Matutina/123",
    "https://sidofqa.segob.gob.mx/dof/sidof/documentos/pdf/123",
])
def test_discovery_requires_the_edition_verified_in_the_sidof_note(tmp_path, prepared_batch, source_url):
    baseline, operations, _ = prepared_batch
    note_html = (
        b'<a href="/notas/docFuente/1">PDF</a>'
        b'<a href="/notas/getNewsletter/01-12-2025/Matutina/123">Edition</a>'
    )
    note_digest = sha256(note_html).hexdigest()
    (tmp_path / note_digest).write_bytes(note_html)
    values = operations[0].copy()
    values.pop("operation_id")
    values["dependencies"] = tuple(values["dependencies"])
    values["source_url"] = source_url
    values["evidence"] += f" | SHA-256 ficha SIDOF={note_digest}"
    operation = create_operation(**values)
    candidate = {"cod_nota": 1, "published_on": "2025-12-01", "edition": "MAT", "cod_diario": 123}

    def check(watcher_candidate):
        report = rehearse(
            baseline=baseline, operations=[operation.to_dict()], evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10), discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
            discovery_report={
                "status": "ok", "days_checked": ["2025-12-01"], "failures": [],
                "backfill_remaining": False, "candidates": [watcher_candidate], "unclassified_untitled_notes": [],
            },
            instrument_review=[{"note_id": 1, "operation_ids": [operation.operation_id]}],
        )
        return report["discovery_coverage"]

    for mismatch in ({"cod_diario": 456}, {"edition": "VES"}, {"cod_diario": "123"}, {"edition": None}):
        result = check({**candidate, **mismatch})
        assert not result["matches"]
        receipt, = result["sidof_edition_checks"]
        assert not receipt["matches"]
        assert receipt["note_id"] == 1
        assert receipt["source"] == {"edition_id": 123, "edition_name": "Matutina"}

    result = check(candidate)
    assert result["matches"]
    receipt, = result["sidof_edition_checks"]
    assert receipt["matches"]
    assert receipt["source"] == receipt["discovery"]


def _nico_snapshot(path, *, day, duty, children, export_duty="0", child_export_duty="0"):
    with duckdb.connect(str(path)) as db:
        db.execute("CREATE TABLE dataset_release (dataset_version VARCHAR, effective_as_of DATE, validation_status VARCHAR)")
        db.execute("INSERT INTO dataset_release VALUES (?, ?, 'passed')", (day, day))
        db.execute("""
            CREATE TABLE canonical_record (
                code VARCHAR, fraccion8 VARCHAR, level VARCHAR, values_from_level VARCHAR,
                igi_text VARCHAR, ige_text VARCHAR, is_current BOOLEAN
            )
        """)
        db.execute("INSERT INTO canonical_record VALUES ('72091601', '72091601', 'fraccion8', 'fraccion8', ?, ?, true)", [duty, export_duty])
        for code, child_duty in children:
            db.execute("INSERT INTO canonical_record VALUES (?, '72091601', 'nico10', 'fraccion8', ?, ?, true)", [code, child_duty, child_export_duty])
    return path, sha256(path.read_bytes()).hexdigest()


def test_nico_rehearsal_compares_only_explicit_inheritance_and_reports_membership_changes(
    tmp_path, prepared_batch,
):
    baseline, operations, _ = prepared_batch
    before = _nico_snapshot(
        tmp_path / "before.duckdb", day="2025-12-31", duty="10",
        children=[("7209160100", "10"), ("7209160101", "10")],
    )
    correct = _nico_snapshot(
        tmp_path / "correct.duckdb", day="2026-12-10", duty="15",
        children=[("7209160100", "15"), ("7209160101", "15")],
    )
    different = _nico_snapshot(
        tmp_path / "different.duckdb", day="2026-12-10", duty="15",
        children=[("7209160100", "15.0"), ("7209160102", "15")],
    )
    wrong_parent = _nico_snapshot(
        tmp_path / "wrong-parent.duckdb", day="2026-12-10", duty="10",
        children=[("7209160100", "15"), ("7209160101", "15")],
    )

    def run(reference):
        return rehearse(
            baseline=baseline, operations=operations, evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10), nico_snapshots=(before, reference),
        )

    result = run(correct)
    assert result == run(correct)
    assert not result["publishable"] and not result["release_gate_passed"]
    assert result["nico_reconciliation"]["matches"]
    assert result["nico_reconciliation"]["matched_fields"] == 4
    failed = run(different)["nico_reconciliation"]
    assert not failed["matches"]
    assert [
        (row["code"], row["field"], row["expected_present"], row["observed_present"])
        for row in failed["differences"]
    ] == [
        ("7209160100", "igi", True, True),
        ("7209160101", "ige", True, False), ("7209160101", "igi", True, False),
        ("7209160102", "ige", False, True), ("7209160102", "igi", False, True),
    ]
    mismatch = run(wrong_parent)["nico_reconciliation"]
    assert not mismatch["matches"] and mismatch["matched_fields"] == 4
    assert mismatch["parent_differences"][0]["observed"] == "10"
    for path, digest in (before, correct, different, wrong_parent):
        assert sha256(path.read_bytes()).hexdigest() == digest
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        run((correct[0], "0" * 64))


def test_nico_rehearsal_rejects_unexplained_changes_to_the_other_duty(tmp_path, prepared_batch):
    baseline, operations, _ = prepared_batch
    before = _nico_snapshot(
        tmp_path / "before.duckdb", day="2025-12-31", duty="10",
        children=[("7209160100", "10")],
    )
    reference = _nico_snapshot(
        tmp_path / "reference.duckdb", day="2026-12-10", duty="15",
        children=[("7209160100", "15")], export_duty="5", child_export_duty="5",
    )

    comparison = rehearse(
        baseline=baseline, operations=operations, evidence_dir=tmp_path,
        effective_as_of=date(2026, 12, 10), nico_snapshots=(before, reference),
    )["nico_reconciliation"]

    assert not comparison["matches"]
    assert [(row["field"], row["expected"], row["observed"]) for row in comparison["parent_differences"]] == [
        ("ige", "0", "5"),
    ]
    assert [(row["code"], row["field"], row["expected"], row["observed"]) for row in comparison["differences"]] == [
        ("7209160100", "ige", "0", "5"),
    ]


@pytest.mark.parametrize(("export_intervals", "error"), [
    ([], "No unique replayed duty at 2025-12-31 for 72091601.ige"),
    ([("2025-01-01", None, "5")], "NICO baseline duty differs from replay for 72091601.ige"),
    ([("2025-01-01", "2026-01-02", "0"), ("2026-01-02", None, "5")],
     "NICO replay changed duty or coverage without an operation: 72091601.ige"),
    ([("2025-01-01", "2026-01-02", "0"), ("2026-01-02", "2026-01-03", "5"), ("2026-01-03", None, "0")],
     "NICO replay changed duty or coverage without an operation: 72091601.ige"),
    ([("2025-01-01", "2026-01-02", "0"), ("2026-01-03", None, "0")],
     "NICO replay changed duty or coverage without an operation: 72091601.ige"),
])
def test_nico_rehearsal_checks_unchanged_replayed_duties_against_snapshots(
    tmp_path, prepared_batch, export_intervals, error,
):
    baseline, operations, _ = prepared_batch
    deployed_baseline = _nico_snapshot(
        tmp_path / "before.duckdb", day="2025-12-31", duty="10",
        children=[("7209160100", "10")],
    )
    deployed_reference = _nico_snapshot(
        tmp_path / "reference.duckdb", day="2026-12-10", duty="15",
        children=[("7209160100", "15")],
    )
    import_duty = baseline[0]
    export_duties = [
        {"code": "72091601", "field": "ige", "value": value, "effective_from": start, "effective_to": end}
        for start, end, value in export_intervals
    ]
    reference = [
        {**import_duty, "effective_to": "2026-01-01"},
        {**import_duty, "value": "15", "effective_from": "2026-01-01", "effective_to": None},
        *export_duties,
    ]

    with pytest.raises(ValueError, match=error):
        rehearse(
            baseline=[import_duty, *export_duties], operations=operations[:1], reference=reference,
            evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
            nico_snapshots=(deployed_baseline, deployed_reference),
        )


def test_rehearsal_with_tarifa16_official_evidence(tmp_path):
    tests_dir = Path(__file__).resolve().parent
    fixtures = tests_dir / "fixtures"
    registry_file = tests_dir.parent / "src/arancel_mx/sources/legal_instruments.json"
    registry = json.loads(registry_file.read_text(encoding="utf-8"))
    instruments = {item["id"]: item for item in registry["instruments"]}
    instrument = instruments["tarifa16"]
    published_at = date.fromisoformat(instrument["dof_date"])
    effective_from = date.fromisoformat(instrument["entry_into_force"])
    # The registry includes its last valid day; shadow replay uses an exclusive end.
    effective_to = date.fromisoformat(instrument["validity_end"]) + timedelta(days=1)

    sidof = fixtures / "sidof/notas-13-10-2026.json"
    notes = json.loads(sidof.read_text(encoding="utf-8"))
    ledger = DiscoveryLedger(tmp_path / "discovery.jsonl")
    discovery = watch(lambda day: notes, today=published_at, days=1, client=None, ledger=ledger)
    assert [candidate["cod_nota"] for candidate in discovery["candidates"]] == [5800977]
    assert discovery["issues_created_for"] == []
    # The known instrument can be replayed in shadow while the unrelated note is unresolved.
    assert discovery["unclassified_untitled_notes"] == [5800976]
    assert discovery["status"] == "degraded"
    assert ledger.confirmed_checkpoint() is None

    pdf = fixtures / "pdf/decrees/LIGIE_2022_tarifa16_13oct26.pdf"
    digest = instrument["sha256"]
    (tmp_path / digest).write_bytes(pdf.read_bytes())
    with pymupdf.open(pdf) as document:
        table, = document[1].find_tables().tables
        heading, subheading, row = table.extract()
    header = [sub or title for title, sub in zip(heading, subheading, strict=True)]
    unit, igi, ige = read_explicit_duties(row, explicit_duty_columns(header))
    assert (row[0], unit, igi, ige) == ("9803.00.01", "Kg", "Ex.", "Ex.")

    code = row[0].replace(".", "")
    original = instruments["orig"]
    before, = [igi for fraction, igi, _ in original["rows"] if fraction == code]
    assert before == "10"
    baseline = [{"code": code, "field": "igi", "value": before, "effective_from": original["entry_into_force"]}]
    operation = create_operation(
        instrument_id=instrument["id"], note_id=discovery["candidates"][0]["cod_nota"],
        sha256=digest, source_url=instrument["source_url"], page=2, article="Único",
        evidence=f"{row[0]} | {unit} | {igi} | {ige}", kind="UPDATE_IGI", code=code,
        scope="fraction", before=before, after=parse_rate(igi), published_at=published_at.isoformat(),
        effective_from=effective_from.isoformat(), effective_to=effective_to.isoformat(),
    ).to_dict()

    for day, status in [(published_at, "future"), (effective_from, "applied")]:
        reference = (
            [
                {**baseline[0], "effective_to": effective_from.isoformat()},
                {
                    "code": code, "field": "igi", "value": igi,
                    "effective_from": effective_from.isoformat(), "effective_to": effective_to.isoformat(),
                },
            ]
            if status == "applied"
            else [{**baseline[0], "effective_to": None}]
        )
        result = rehearse(
            baseline=baseline, operations=[operation], evidence_dir=tmp_path, effective_as_of=day,
            reference=reference,
        )
        assert result["operation_outcomes"] == [
            {"operation_id": operation["operation_id"], "sha256": digest, "status": status},
        ]
        assert result["publishable"] is False
        assert result["release_gate_passed"] is False
        comparison = result["field_reconciliation"]
        assert comparison["matches"] and comparison["matched_rows"] == len(reference)
        assert comparison["expected_sha256"] == comparison["observed_sha256"]
        assert result == rehearse(
            baseline=baseline, operations=[operation], evidence_dir=tmp_path, effective_as_of=day,
            reference=reference[::-1],
        )


@pytest.mark.parametrize("corruption", ["missing", "incorrect", "operation-id"])
def test_rehearsal_refuses_unverified_evidence_or_identity(tmp_path, prepared_batch, corruption):
    baseline, operations, digest = prepared_batch
    if corruption == "missing":
        (tmp_path / digest).unlink()
        message = "cannot read evidence"
    elif corruption == "incorrect":
        (tmp_path / digest).write_bytes(b"unexpected bytes")
        message = "evidence SHA-256 mismatch"
    else:
        operations[0]["after"] = "99"
        message = "operation ID does not match"
    with pytest.raises(ValueError, match=message):
        rehearse(
            baseline=baseline, operations=operations, evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
        )


def test_rehearsal_rejects_an_ambiguous_baseline(tmp_path, prepared_batch):
    baseline, operations, _ = prepared_batch
    baseline.append({**baseline[0], "effective_from": "2025-04-01"})
    with pytest.raises(ValueError, match="overlapping baseline intervals"):
        rehearse(
            baseline=baseline, operations=operations, evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
        )


def test_cli_outputs_a_report_only_when_replay_completes(tmp_path, prepared_batch, capsys):
    baseline, operations, _ = prepared_batch
    baseline_path = tmp_path / "baseline.json"
    operations_path = tmp_path / "operations.json"
    baseline_path.write_text(json.dumps(baseline))
    operations_path.write_text(json.dumps(operations))
    args = [
        "--baseline", str(baseline_path), "--operations", str(operations_path),
        "--evidence-dir", str(tmp_path), "--as-of", "2026-12-10",
    ]

    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["publishable"] is False

    baseline[0]["value"] = "wrong precondition"
    baseline_path.write_text(json.dumps(baseline))
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "precondition failed" in captured.err


@pytest.mark.parametrize("reference_value", ["15.0", None])
def test_cli_reports_mismatched_or_empty_reference_and_fails(tmp_path, prepared_batch, capsys, reference_value):
    baseline, operations, _ = prepared_batch
    reference = [] if reference_value is None else [
        {**baseline[0], "effective_to": "2026-01-01"},
        {**baseline[1], "effective_to": None},
        {**baseline[0], "value": reference_value, "effective_from": "2026-01-01", "effective_to": None},
    ]
    inputs = {"baseline": baseline, "operations": operations, "reference": reference}
    args = ["--evidence-dir", str(tmp_path), "--as-of", "2026-12-10"]
    for name, value in inputs.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        args.extend([f"--{name}", str(path)])

    assert main(args) == 1
    report = json.loads(capsys.readouterr().out)
    comparison = report["field_reconciliation"]
    assert not comparison["matches"]
    assert comparison["observed_rows"] == 3
    assert comparison["expected_sha256"] != comparison["observed_sha256"]
    assert not report["release_gate_passed"]
    if reference_value is None:
        assert comparison["coverage"] is None
        assert {item["kind"] for item in comparison["discrepancies"]} == {"unexpected_observed_field"}
    else:
        discrepancy, = comparison["discrepancies"]
        assert (discrepancy["kind"], discrepancy["expected"], discrepancy["observed"]) == (
            "field_value_mismatch", "15.0", "15",
        )


def test_discovery_has_a_separate_fail_closed_shadow_result(tmp_path, prepared_batch, capsys):
    baseline, operations, _ = prepared_batch
    discovery = {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
    }
    args = ["--evidence-dir", str(tmp_path), "--as-of", "2026-12-10"]
    review = [{"note_id": 1, "operation_ids": [operation["operation_id"] for operation in operations]}]
    for name, value in {
        "baseline": baseline, "operations": operations, "instrument-review": review, "discovery-report": discovery,
    }.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        args.extend([f"--{name}", str(path)])
    assert main(args) == 1
    unbounded = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert not unbounded["matches"]
    assert unbounded["window"]["expected"] is None

    args.extend(["--discovery-window", "2025-12-01", "2025-12-01"])
    assert main(args) == 0
    ok = json.loads(capsys.readouterr().out)
    assert ok["discovery_coverage"]["matches"]
    assert not ok["release_gate_passed"]

    discovery["unclassified_untitled_notes"] = [2]
    discovery["candidates"].append({"cod_nota": 3, "published_on": "2025-12-01"})
    path.write_text(json.dumps(discovery), encoding="utf-8")
    assert main(args) == 1
    report = json.loads(capsys.readouterr().out)
    coverage = report["discovery_coverage"]
    assert not coverage["matches"]
    assert coverage["unclassified_untitled_notes"] == [2]
    assert coverage["candidate_notes_without_operations"] == [3]
    assert not report["publishable"]


def test_discovery_window_reports_missing_ranges_unexpected_and_duplicate_days(tmp_path, prepared_batch):
    baseline, operations, _ = prepared_batch
    discovery = {
        "status": "ok", "days_checked": ["2025-12-07", "2025-12-04", "2025-12-04", "2025-12-01"],
        "failures": [], "backfill_remaining": False, "unclassified_untitled_notes": [],
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}],
    }
    coverage = rehearse(
        baseline=baseline, operations=operations, evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
        discovery_report=discovery, discovery_window=(date(2025, 12, 1), date(2025, 12, 6)),
        instrument_review=[{"note_id": 1, "operation_ids": [op["operation_id"] for op in operations]}],
    )["discovery_coverage"]

    assert not coverage["matches"]
    assert coverage["window"] == {
        "matches": False,
        "expected": {"start": "2025-12-01", "end": "2025-12-06"},
        "missing_ranges": [{"start": "2025-12-02", "end": "2025-12-03"}, {"start": "2025-12-05", "end": "2025-12-06"}],
        "unexpected_days": ["2025-12-07"],
        "duplicate_days": ["2025-12-04"],
    }


def _heading_receipt(tmp_path, heading_id, *, label="Fecha: 01/12/2025 - Edición Matutina", suffix=""):
    html = (
        f"<span>{label}</span>"
        f'<td class="subtitle_azul"><a href="/nota_to_doc.php?codnota={heading_id}">DOC</a></td>'
        f"{suffix}"
    ).encode("utf-8")
    digest = sha256(html).hexdigest()
    (tmp_path / digest).write_bytes(html)
    return {
        "date": "2025-12-01", "edition": "MAT", "ids": [heading_id],
        "url": "https://dof.gob.mx/index.php?year=2025&month=12&day=01&edicion=MAT",
        "sha256": digest, "charset": "UTF-8",
    }


def _discovery_with_heading(receipt):
    return {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
        "verified_index_headings": [receipt],
    }


@pytest.mark.parametrize("conflict", [False, True])
def test_discovery_fingerprint_binds_heading_receipts(tmp_path, prepared_batch, conflict):
    baseline, operations, _ = prepared_batch
    heading = 1 if conflict else 2
    evidence = _heading_receipt(tmp_path, heading)

    def run(receipt):
        return rehearse(
            baseline=baseline, operations=operations, evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
            discovery_report=_discovery_with_heading(receipt),
            discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
            instrument_review=[{"note_id": 1, "operation_ids": [op["operation_id"] for op in operations]}],
        )

    first = run(evidence)
    coverage = first["discovery_coverage"]
    assert coverage["matches"] is not conflict
    assert coverage["verified_index_headings"] == [{**evidence, "visible_note_ids": []}]
    assert coverage["heading_evidence_failures"] == []
    assert coverage["conflicting_heading_note_ids"] == ([1] if conflict else [])
    assert first["publishable"] is False

    updated = _heading_receipt(tmp_path, heading, suffix="<!-- Second capture -->")
    assert first["fingerprint"] != run(updated)["fingerprint"]
    with pytest.raises(ValueError, match="receipt URL differs"):
        run({**evidence, "url": evidence["url"].replace("day=01", "day=02")})


@pytest.mark.parametrize("failure", [
    "missing_index", "index_sha256_mismatch", "invalid_index_identity_or_encoding", "unconfirmed_heading_ids",
])
def test_discovery_rejects_heading_receipt_if_the_index_does_not_support_it(tmp_path, prepared_batch, failure):
    baseline, operations, _ = prepared_batch
    label = "Fecha: 02/12/2025 - Edición Matutina" if failure == "invalid_index_identity_or_encoding" else (
        "Fecha: 01/12/2025 - Edición Matutina"
    )
    evidence = _heading_receipt(tmp_path, 2, label=label)
    path = tmp_path / evidence["sha256"]
    if failure == "missing_index":
        path.unlink()
    elif failure == "index_sha256_mismatch":
        path.write_bytes(b"changed after capture")
    elif failure == "unconfirmed_heading_ids":
        evidence["ids"] = [8]
    coverage = rehearse(
        baseline=baseline, operations=operations, evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
        discovery_report=_discovery_with_heading(evidence),
        discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
    )["discovery_coverage"]

    assert not coverage["matches"]
    assert coverage["verified_index_headings"] == []
    assert coverage["heading_evidence_failures"] == [{**evidence, "reason": failure}]


def test_presence_of_one_operation_does_not_establish_instrument_coverage(tmp_path, prepared_batch):
    baseline, operations, _ = prepared_batch
    discovery = {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
    }

    result = rehearse(
        baseline=baseline, operations=operations[:1], evidence_dir=tmp_path,
        effective_as_of=date(2026, 12, 10), discovery_report=discovery,
        discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
    )

    assert not result["discovery_coverage"]["matches"]
    assert result["discovery_coverage"]["candidate_notes_without_review"] == [1]


def test_discovery_accounts_for_explicitly_reviewed_no_change_instrument(tmp_path, prepared_batch):
    baseline, _, _ = prepared_batch
    discovery = {
        "status": "ok",
        "days_checked": ["2025-12-01"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}],
        "unclassified_untitled_notes": [],
    }

    result = rehearse(
        baseline=baseline,
        operations=[],
        evidence_dir=tmp_path,
        effective_as_of=date(2026, 12, 10),
        discovery_report=discovery,
        discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
        instrument_review=[{"note_id": 1, "operation_ids": [], "disposition": "no_change"}],
    )

    coverage = result["discovery_coverage"]
    assert coverage["matches"]
    assert coverage["candidate_notes_without_operations"] == []
    assert coverage["candidate_notes_reviewed_no_change"] == [1]
    assert coverage["candidate_notes_without_review"] == []
    assert coverage["instrument_operation_differences"] == []
    assert result["publishable"] is False


def test_discovery_accounts_for_explicitly_blocked_instrument_without_completing_coverage(
    tmp_path, prepared_batch,
):
    baseline, _, _ = prepared_batch
    discovery = {
        "status": "ok",
        "days_checked": ["2025-12-01"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}],
        "unclassified_untitled_notes": [],
    }
    reason = "unsupported transitory provision requires independent review"

    result = rehearse(
        baseline=baseline,
        operations=[],
        evidence_dir=tmp_path,
        effective_as_of=date(2026, 12, 10),
        discovery_report=discovery,
        discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
        instrument_review=[{
            "note_id": 1,
            "operation_ids": [],
            "disposition": "blocked",
            "reason": reason,
        }],
    )

    coverage = result["discovery_coverage"]
    assert coverage["matches"] is False
    assert coverage["candidate_notes_without_operations"] == []
    assert coverage["candidate_notes_blocked"] == [{"note_id": 1, "reason": reason}]
    assert coverage["candidate_notes_without_review"] == []
    assert coverage["reviewed_instrument_operations"] == [{
        "note_id": 1,
        "operation_ids": [],
        "disposition": "blocked",
        "reason": reason,
    }]
    assert result["publishable"] is False
    assert result["release_gate_passed"] is False


@pytest.mark.parametrize(
    "review, message",
    [
        (
            {"note_id": 1, "operation_ids": [], "disposition": "blocked"},
            "requires a non-empty canonical reason",
        ),
        (
            {"note_id": 1, "operation_ids": ["op-" + "a" * 64], "disposition": "blocked", "reason": "ambiguous"},
            "invalid reviewed operation IDs",
        ),
        (
            {"note_id": 1, "operation_ids": [], "disposition": "no_change", "reason": "not applicable"},
            "only valid for blocked disposition",
        ),
    ],
)
def test_discovery_rejects_invalid_blocked_instrument_review(tmp_path, prepared_batch, review, message):
    baseline, _, _ = prepared_batch
    discovery = {
        "status": "ok",
        "days_checked": ["2025-12-01"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}],
        "unclassified_untitled_notes": [],
    }

    with pytest.raises(ValueError, match=message):
        rehearse(
            baseline=baseline,
            operations=[],
            evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
            discovery_report=discovery,
            discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
            instrument_review=[review],
        )


def test_discovery_does_not_accept_empty_operations_without_no_change_disposition(tmp_path, prepared_batch):
    baseline, _, _ = prepared_batch
    discovery = {
        "status": "ok",
        "days_checked": ["2025-12-01"],
        "failures": [],
        "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}],
        "unclassified_untitled_notes": [],
    }

    with pytest.raises(ValueError, match="invalid reviewed operation IDs"):
        rehearse(
            baseline=baseline,
            operations=[],
            evidence_dir=tmp_path,
            effective_as_of=date(2026, 12, 10),
            discovery_report=discovery,
            discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
            instrument_review=[{"note_id": 1, "operation_ids": []}],
        )


def test_no_change_review_does_not_hide_operations_found_for_that_note(tmp_path, prepared_batch):
    baseline, operations, _ = prepared_batch
    discovery = {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
    }

    coverage = rehearse(
        baseline=baseline, operations=operations, evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
        discovery_report=discovery, discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
        instrument_review=[{"note_id": 1, "operation_ids": [], "disposition": "no_change"}],
    )["discovery_coverage"]

    assert coverage["matches"] is False
    assert coverage["instrument_operation_differences"] == [{
        "note_id": 1,
        "missing_operation_ids": [],
        "unexpected_operation_ids": sorted(op["operation_id"] for op in operations),
    }]


@pytest.mark.parametrize("case", ["exact", "missing", "extra", "unexpected_review"])
def test_discovery_compares_the_complete_reviewed_set(tmp_path, prepared_batch, case):
    baseline, operations, digest = prepared_batch
    operation_ids = [op["operation_id"] for op in operations]
    expected = [{"note_id": 1, "operation_ids": operation_ids}]
    discovery = {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
    }
    missing = []
    extra = []
    if case == "missing":
        missing.append(operations.pop()["operation_id"])
    elif case == "extra":
        operations.append(_operation(digest, effective_from="2028-01-01"))
        extra.append(operations[-1]["operation_id"])
    elif case == "unexpected_review":
        expected.append({"note_id": 2, "operation_ids": ["op-" + "a" * 64]})
    coverage = rehearse(
        baseline=baseline, operations=operations, evidence_dir=tmp_path, effective_as_of=date(2026, 12, 10),
        discovery_report=discovery, instrument_review=expected,
        discovery_window=(date(2025, 12, 1), date(2025, 12, 1)),
    )["discovery_coverage"]

    assert coverage["matches"] is (case == "exact")
    assert coverage["candidate_notes_without_review"] == []
    assert coverage["reviewed_notes_outside_discovery"] == ([2] if case == "unexpected_review" else [])
    assert coverage["instrument_operation_differences"] == (
        [{"note_id": 1, "missing_operation_ids": missing, "unexpected_operation_ids": extra}]
        if missing or extra else []
    )


def test_pending_review_ok_fails_only_on_discovery_gaps(tmp_path, prepared_batch, capsys):
    baseline, _, _ = prepared_batch
    discovery = {
        "status": "ok", "days_checked": ["2025-12-01"], "failures": [], "backfill_remaining": False,
        "candidates": [{"cod_nota": 1, "published_on": "2025-12-01"}], "unclassified_untitled_notes": [],
    }
    args = ["--evidence-dir", str(tmp_path), "--as-of", "2026-12-10", "--discovery-window", "2025-12-01", "2025-12-01"]
    for name, value in {"baseline": baseline, "operations": [], "discovery-report": discovery}.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        args.extend([f"--{name}", str(path)])

    # A candidate without review: the coverage does not match and the default run fails.
    assert main(args) == 1
    coverage = json.loads(capsys.readouterr().out)["discovery_coverage"]
    assert not coverage["matches"] and coverage["discovery_complete"]
    assert coverage["candidate_notes_without_review"] == [1]

    # With --pending-review-ok the same report passes, still unpublishable and still listing the candidate.
    assert main([*args, "--pending-review-ok"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert not report["discovery_coverage"]["matches"]
    assert report["discovery_coverage"]["candidate_notes_without_review"] == [1]
    assert not report["publishable"] and not report["release_gate_passed"]

    # An untitled note is a discovery gap: it fails even with --pending-review-ok.
    discovery["unclassified_untitled_notes"] = [2]
    path.write_text(json.dumps(discovery), encoding="utf-8")
    assert main([*args, "--pending-review-ok"]) == 1
    assert not json.loads(capsys.readouterr().out)["discovery_coverage"]["discovery_complete"]
