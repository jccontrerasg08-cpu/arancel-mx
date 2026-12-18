from __future__ import annotations

from datetime import date

import duckdb
import pytest

from arancel_mx.pipeline.legal_replay import apply_shadow_operations, initialize_shadow_schema


def op(operation_id="op-1", *, before="10", after="15", start="2026-12-10"):
    return {
        "operation_id": operation_id,
        "instrument_id": "official-fixture-2026-001",
        "kind": "UPDATE_IGI",
        "code": "72091601",
        "before": before,
        "after": after,
        "effective_from": start,
        "effective_to": None,
        "sha256": "a" * 64,
    }


def connection():
    db = duckdb.connect(":memory:")
    initialize_shadow_schema(db)
    db.execute(
        "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, ?)",
        ["72091601", "igi", "10", date(2020, 1, 1), None, "baseline"],
    )
    return db


def test_duckdb_shadow_replay_applies_expected_value_and_is_idempotent():
    db = connection()
    operation = op()
    first = apply_shadow_operations(db, [operation], effective_as_of=date(2026, 12, 10))
    second = apply_shadow_operations(db, [operation], effective_as_of=date(2026, 12, 10))
    row = db.execute(
        "SELECT value, effective_from, effective_to FROM legal_shadow_state "
        "WHERE code = '72091601' AND field = 'igi' ORDER BY effective_from DESC LIMIT 1"
    ).fetchone()
    assert first["applied"] == ["op-1"]
    assert second["skipped"] == ["op-1"]
    assert row == ("15", date(2026, 12, 10), None)


def test_replay_rejects_wrong_before_value_and_rolls_back_everything():
    db = connection()
    with pytest.raises(ValueError, match="precondition failed"):
        apply_shadow_operations(
            db,
            [op("op-good"), op("op-bad", before="999", after="20", start="2026-12-11")],
            effective_as_of=date(2026, 12, 12),
        )
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    assert db.execute(
        "SELECT COUNT(*) FROM legal_shadow_state WHERE effective_to IS NOT NULL"
    ).fetchone()[0] == 0


def test_future_operation_is_recorded_as_skipped_without_mutation():
    db = connection()
    result = apply_shadow_operations(db, [op()], effective_as_of=date(2026, 12, 9))
    assert result["skipped"] == ["op-1"]
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0


def test_operation_id_payload_collision_is_rejected():
    db = connection()
    apply_shadow_operations(db, [op()], effective_as_of=date(2026, 12, 10))
    with pytest.raises(ValueError, match="different payload"):
        apply_shadow_operations(db, [op(after="16")], effective_as_of=date(2026, 12, 10))


@pytest.mark.parametrize(
    ("field", "value"),
    [("operation_id", "   "), ("instrument_id", ""), ("operation_id", " op-1"), ("instrument_id", "official-fixture-2026-001 ")],
)
def test_replay_rejects_blank_identity_fields_before_mutation(field, value):
    db = connection()
    operation = {**op(), field: value}

    with pytest.raises(ValueError, match=f"operation {field} must be a non-empty canonical string"):
        apply_shadow_operations(db, [operation], effective_as_of=date(2026, 12, 10))

    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    assert db.execute(
        "SELECT COUNT(*) FROM legal_shadow_state WHERE effective_to IS NOT NULL"
    ).fetchone()[0] == 0


@pytest.mark.parametrize(("field", "value"), [
    ("code", None), ("code", 72091601), ("code", " 72091601 "),
    ("effective_to", ""), ("effective_to", False),
])
def test_invalid_code_or_end_date_cannot_write_shadow_state(field, value):
    with connection() as db:
        invalid = {**op("invalid", before=None if field == "code" else "10"), field: value}
        expected_message = "operation code must not contain surrounding whitespace" if field == "code" and value == " 72091601 " else field
        with pytest.raises(ValueError, match=expected_message):
            apply_shadow_operations(db, [invalid], effective_as_of=date(2026, 12, 10))

        assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone() == (0,)
        assert db.execute("SELECT code, effective_to FROM legal_shadow_state").fetchall() == [("72091601", None)]


def test_unsupported_kind_and_duplicate_ids_fail_before_transaction():
    db = connection()
    with pytest.raises(ValueError, match="unsupported operation kind"):
        apply_shadow_operations(db, [{**op(), "kind": "UNKNOWN"}], effective_as_of=date(2026, 12, 10))
    with pytest.raises(ValueError, match="duplicate"):
        apply_shadow_operations(db, [op(), op()], effective_as_of=date(2026, 12, 10))


def test_create_operation_requires_expected_absence_and_rolls_back():
    db = connection()
    with pytest.raises(ValueError, match="precondition failed"):
        apply_shadow_operations(
            db,
            [op("op-create", before=None, after="20")],
            effective_as_of=date(2026, 12, 10),
        )
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    current = db.execute(
        "SELECT value FROM legal_shadow_state WHERE code = '72091601' AND field = 'igi' "
        "ORDER BY effective_from DESC LIMIT 1"
    ).fetchone()
    assert current == ("10",)


def test_replay_uses_each_effective_date_for_a_batch_with_a_temporary_rate():
    db = connection()
    temporary = {**op("temporary"), "effective_to": "2026-12-11"}
    followup = op("followup", before=None, after="20", start="2026-12-11")

    result = apply_shadow_operations(
        db, [followup, temporary], effective_as_of=date(2026, 12, 12)
    )

    assert result["applied"] == ["temporary", "followup"]
    assert db.execute(
        "SELECT value, effective_from, effective_to FROM legal_shadow_state ORDER BY effective_from"
    ).fetchall() == [
        ("10", date(2020, 1, 1), date(2026, 12, 10)),
        ("15", date(2026, 12, 10), date(2026, 12, 11)),
        ("20", date(2026, 12, 11), None),
    ]


def test_replay_rejects_backdated_write_without_changing_existing_intervals():
    db = connection()
    apply_shadow_operations(db, [op()], effective_as_of=date(2026, 12, 12))
    before = db.execute("SELECT * FROM legal_shadow_state ORDER BY effective_from").fetchall()

    with pytest.raises(ValueError, match="out-of-order effective date"):
        apply_shadow_operations(
            db, [op("late", before="15", start="2026-12-09")],
            effective_as_of=date(2026, 12, 12),
        )

    assert db.execute("SELECT * FROM legal_shadow_state ORDER BY effective_from").fetchall() == before


def test_dependency_chain_replay_is_idempotent_when_batch_order_changes():
    db = duckdb.connect(":memory:")
    initialize_shadow_schema(db)
    db.executemany(
        "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, ?)",
        [
            ["72091601", "igi", "10", date(2020, 1, 1), None, "baseline-igi"],
            ["72091601", "ige", "0", date(2020, 1, 1), None, "baseline-ige"],
        ],
    )
    first = op("op-igi")
    second = {
        **op("op-ige", before="0", after="5", start="2026-12-11"),
        "kind": "UPDATE_IGE",
        "dependencies": ["op-igi"],
    }

    initial = apply_shadow_operations(
        db, [second, first], effective_as_of=date(2026, 12, 12)
    )
    replay = apply_shadow_operations(
        db, [first, second], effective_as_of=date(2026, 12, 12)
    )

    assert initial["applied"] == ["op-igi", "op-ige"]
    assert replay["skipped"] == ["op-igi", "op-ige"]
    assert db.execute(
        "SELECT COUNT(*) FROM legal_shadow_operations"
    ).fetchone()[0] == 2
    assert db.execute(
        "SELECT COUNT(*) FROM legal_shadow_state"
    ).fetchone()[0] == 4
    db.close()

def test_dependency_can_reference_operation_committed_in_an_earlier_batch():
    db = duckdb.connect(":memory:")
    initialize_shadow_schema(db)
    db.executemany(
        "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, ?)",
        [
            ["72091601", "igi", "10", date(2020, 1, 1), None, "baseline-igi"],
            ["72091601", "ige", "0", date(2020, 1, 1), None, "baseline-ige"],
        ],
    )

    prerequisite = op("prerequisite", start="2026-12-10")
    dependent = {
        **op("dependent", before="0", after="5", start="2026-12-11"),
        "kind": "UPDATE_IGE",
        "dependencies": ["prerequisite"],
    }

    first = apply_shadow_operations(
        db, [prerequisite], effective_as_of=date(2026, 12, 12)
    )
    second = apply_shadow_operations(
        db, [dependent], effective_as_of=date(2026, 12, 12)
    )

    assert first["applied"] == ["prerequisite"]
    assert second["applied"] == ["dependent"]
    assert db.execute(
        "SELECT operation_id, effective_from FROM legal_shadow_state "
        "WHERE operation_id IN ('prerequisite', 'dependent') ORDER BY effective_from"
    ).fetchall() == [
        ("prerequisite", date(2026, 12, 10)),
        ("dependent", date(2026, 12, 11)),
    ]
    db.close()



def test_missing_dependency_fails_closed_before_any_shadow_write():
    db = connection()
    operation = {**op("dependent"), "dependencies": ["not-present"]}
    with pytest.raises(ValueError, match="missing legal operation dependency"):
        apply_shadow_operations(db, [operation], effective_as_of=date(2026, 12, 12))
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    assert db.execute(
        "SELECT value, effective_to FROM legal_shadow_state WHERE operation_id = 'baseline'"
    ).fetchall() == [("10", None)]
    db.close()


def test_cyclic_dependencies_fail_closed_before_any_shadow_write():
    db = connection()
    first = {**op("cycle-a"), "dependencies": ["cycle-b"]}
    second = {
        **op("cycle-b", before="10", after="15", start="2026-12-10"),
        "dependencies": ["cycle-a"],
    }
    with pytest.raises(ValueError, match="cyclic legal operation dependencies"):
        apply_shadow_operations(
            db, [first, second], effective_as_of=date(2026, 12, 12)
        )
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    assert db.execute(
        "SELECT value, effective_to FROM legal_shadow_state WHERE operation_id = 'baseline'"
    ).fetchall() == [("10", None)]
    db.close()


def test_dependency_with_later_effective_date_is_rejected_before_mutation():
    db = connection()
    prerequisite = op("later-prerequisite", start="2026-12-11")
    dependent = {
        **op("earlier-dependent", before="0", after="5", start="2026-12-10"),
        "kind": "UPDATE_IGE",
        "dependencies": ["later-prerequisite"],
    }
    with pytest.raises(ValueError, match="precedes dependency"):
        apply_shadow_operations(
            db, [dependent, prerequisite], effective_as_of=date(2026, 12, 12)
        )
    assert db.execute("SELECT COUNT(*) FROM legal_shadow_operations").fetchone()[0] == 0
    assert db.execute(
        "SELECT value, effective_to FROM legal_shadow_state WHERE operation_id = 'baseline'"
    ).fetchall() == [("10", None)]
    db.close()
