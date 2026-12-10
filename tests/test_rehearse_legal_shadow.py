from __future__ import annotations

from datetime import date
from hashlib import sha256
import json

import pytest

from arancel_mx.parsers.legal_operations import create_operation
from scripts.rehearse_legal_shadow import main, rehearse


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
