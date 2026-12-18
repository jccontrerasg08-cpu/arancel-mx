from arancel_mx.pipeline.legal_nico_reconciliation import _ordered_duty_changes


def test_duty_change_order_is_stable_for_equal_effective_dates():
    operations = [
        {"kind": "UPDATE_IGI", "effective_from": "2026-01-01", "instrument_id": "DOF-B", "operation_id": "op-b"},
        {"kind": "UPDATE_IGE", "effective_from": "2026-01-01", "instrument_id": "DOF-A", "operation_id": "op-z"},
        {"kind": "UPDATE_IGI", "effective_from": "2026-01-01", "instrument_id": "DOF-A", "operation_id": "op-a"},
        {"kind": "UNKNOWN", "effective_from": "2025-01-01", "instrument_id": "DOF-0", "operation_id": "ignored"},
    ]
    expected = ["op-a", "op-z", "op-b"]
    assert [row["operation_id"] for row in _ordered_duty_changes(operations)] == expected
    assert [row["operation_id"] for row in _ordered_duty_changes(list(reversed(operations)))] == expected
