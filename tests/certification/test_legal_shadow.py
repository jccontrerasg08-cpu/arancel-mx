from __future__ import annotations

import pytest

from arancel_mx.certification.legal_shadow import deterministic_fingerprint, verify_shadow_accounting

SHA = "a" * 64
EXPECTED = [{"operation_id": "op-1", "sha256": SHA}, {"operation_id": "op-2", "sha256": "b" * 64}]


def test_shadow_report_accounts_for_each_operation_without_publication_authority():
    report = verify_shadow_accounting(
        EXPECTED,
        [
            {"operation_id": "op-1", "sha256": SHA, "status": "applied"},
            {"operation_id": "op-2", "sha256": "b" * 64, "status": "future"},
        ],
        fingerprint=deterministic_fingerprint({"parser": "v1", "schema": "2", "sources": ["b", "a"]}),
    )
    assert report["complete"] is True
    assert report["coverage"] == 1.0
    assert report["release_gate_passed"] is False
    assert report["publishable"] is False


def test_shadow_report_preserves_blocked_operations_as_accounted_not_applied():
    report = verify_shadow_accounting(
        EXPECTED,
        [
            {"operation_id": "op-1", "sha256": SHA, "status": "blocked"},
            {"operation_id": "op-2", "sha256": "b" * 64, "status": "out_of_scope"},
        ],
        fingerprint=SHA,
    )
    assert report["complete"] is True
    assert report["blocked_operation_ids"] == ["op-1"]
    assert report["outcomes"]["blocked"] == 1


@pytest.mark.parametrize("outcomes,message", [
    ([{"operation_id": "op-1", "sha256": SHA, "status": "applied"}], "unaccounted"),
    ([
        {"operation_id": "op-1", "sha256": SHA, "status": "applied"},
        {"operation_id": "op-1", "sha256": SHA, "status": "future"},
        {"operation_id": "op-2", "sha256": "b" * 64, "status": "future"},
    ], "duplicate outcome"),
    ([
        {"operation_id": "op-1", "sha256": "c" * 64, "status": "applied"},
        {"operation_id": "op-2", "sha256": "b" * 64, "status": "future"},
    ], "evidence hash mismatch"),
    ([
        {"operation_id": "op-1", "sha256": SHA, "status": "applied"},
        {"operation_id": "op-2", "sha256": "b" * 64, "status": "unknown"},
    ], "unsupported outcome"),
    ([
        {"operation_id": "op-1", "sha256": SHA, "status": "applied"},
        {"operation_id": "op-2", "sha256": "b" * 64, "status": "future"},
        {"operation_id": "op-3", "sha256": "c" * 64, "status": "future"},
    ], "unexpected operation"),
])
def test_shadow_report_rejects_missing_duplicate_mismatched_or_unknown_outcomes(outcomes, message):
    with pytest.raises(ValueError, match=message):
        verify_shadow_accounting(EXPECTED, outcomes, fingerprint=SHA)


def test_fingerprint_is_order_independent_and_validated():
    assert deterministic_fingerprint({"sources": ["a", "b"], "schema": "2"}) == deterministic_fingerprint({"schema": "2", "sources": ["a", "b"]})
    with pytest.raises(ValueError, match="cannot be empty"):
        deterministic_fingerprint({})
    with pytest.raises(ValueError, match="fingerprint"):
        verify_shadow_accounting([], [], fingerprint="not-a-sha")


def test_zero_operations_have_unknown_coverage_not_vacuous_success():
    report = verify_shadow_accounting([], [], fingerprint=SHA)
    assert report["operations_expected"] == 0
    assert report["operations_accounted"] == 0
    assert report["coverage"] is None
    assert report["complete"] is True
    assert report["release_gate_passed"] is False
    assert report["publishable"] is False
