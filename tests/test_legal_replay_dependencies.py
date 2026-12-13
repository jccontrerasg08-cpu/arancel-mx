from __future__ import annotations

from datetime import date
from hashlib import sha256

import duckdb
import pytest

from arancel_mx.parsers.legal_operations import create_operation
from arancel_mx.pipeline.legal_replay import apply_shadow_operations, initialize_shadow_schema
from scripts.rehearse_legal_shadow import rehearse


def _operation(
    digest: str,
    *,
    kind: str = "UPDATE_IGI",
    before: str = "10",
    after: str = "15",
    effective_from: str = "2026-01-01",
    dependencies: tuple[str, ...] = (),
):
    return create_operation(
        instrument_id="fixture-instrument",
        note_id=5800977,
        sha256=digest,
        source_url="https://sidof.segob.gob.mx/notas/docFuente/5800977",
        page=1,
        article="Único",
        evidence="Fixture oficial de operación",
        kind=kind,
        code="72091601",
        scope="fraction",
        before=before,
        after=after,
        published_at="2025-12-01",
        effective_from=effective_from,
        dependencies=dependencies,
    ).to_dict()


def test_shadow_rehearsal_accounts_for_dependency_chain(tmp_path):
    evidence = b"official evidence fixture"
    digest = sha256(evidence).hexdigest()
    (tmp_path / digest).write_bytes(evidence)
    first = _operation(digest)
    second = _operation(
        digest,
        kind="UPDATE_IGE",
        before="0",
        after="5",
        effective_from="2026-02-01",
        dependencies=(first["operation_id"],),
    )
    baseline = [
        {"code": "72091601", "field": "igi", "value": "10", "effective_from": "2025-01-01"},
        {"code": "72091601", "field": "ige", "value": "0", "effective_from": "2025-01-01"},
    ]

    report = rehearse(
        baseline=baseline,
        operations=[second, first],
        evidence_dir=tmp_path,
        effective_as_of=date(2026, 3, 1),
    )

    assert report["operations_accounted"] == 2
    assert {item["status"] for item in report["operation_outcomes"]} == {"applied"}
    assert report["publishable"] is False
    assert report["release_gate_passed"] is False


def test_shadow_rehearsal_rejects_missing_dependency(tmp_path):
    evidence = b"official evidence fixture"
    digest = sha256(evidence).hexdigest()
    (tmp_path / digest).write_bytes(evidence)
    operation = _operation(digest, dependencies=("op-not-in-batch-or-ledger",))

    with pytest.raises(ValueError, match="missing legal operation dependency"):
        rehearse(
            baseline=[{
                "code": "72091601",
                "field": "igi",
                "value": "10",
                "effective_from": "2025-01-01",
            }],
            operations=[operation],
            evidence_dir=tmp_path,
            effective_as_of=date(2026, 3, 1),
        )


def test_dependency_order_does_not_change_rehearsal_or_persisted_replay(tmp_path):
    evidence = b"official evidence fixture"
    digest = sha256(evidence).hexdigest()
    (tmp_path / digest).write_bytes(evidence)
    igi = _operation(digest)
    ige = _operation(digest, kind="UPDATE_IGE", before="0", after="5")
    description = _operation(
        digest, kind="UPDATE_DESCRIPTION", before="Original", after="Nueva",
        dependencies=(igi["operation_id"], ige["operation_id"]),
    )
    reordered = {**description, "dependencies": list(reversed(description["dependencies"]))}
    baseline = [
        {"code": "72091601", "field": field, "value": value, "effective_from": "2025-01-01"}
        for field, value in (("igi", "10"), ("ige", "0"), ("description", "Original"))
    ]
    as_of = date(2026, 3, 1)
    inputs = {"baseline": baseline, "evidence_dir": tmp_path, "effective_as_of": as_of}
    assert rehearse(operations=[igi, ige, description], **inputs) == rehearse(
        operations=[reordered, ige, igi], **inputs
    )

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.executemany(
            "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, NULL, 'baseline')",
            [(row["code"], row["field"], row["value"], row["effective_from"]) for row in baseline],
        )
        first = apply_shadow_operations(connection, [igi, ige, reordered], effective_as_of=as_of)
        second = apply_shadow_operations(connection, [description], effective_as_of=as_of)
        assert len(first["applied"]) == 3
        assert second["applied"] == []
        assert second["skipped"] == [description["operation_id"]]


def test_shadow_rehearsal_rejects_dependency_with_later_effective_date(tmp_path):
    evidence = b"official evidence fixture"
    digest = sha256(evidence).hexdigest()
    (tmp_path / digest).write_bytes(evidence)
    dependency = _operation(digest, effective_from="2026-03-01")
    dependent = _operation(
        digest,
        kind="UPDATE_IGE",
        before="0",
        after="5",
        effective_from="2026-02-01",
        dependencies=(dependency["operation_id"],),
    )

    with pytest.raises(ValueError, match="operation effective date precedes dependency"):
        rehearse(
            baseline=[
                {"code": "72091601", "field": "igi", "value": "10", "effective_from": "2025-01-01"},
                {"code": "72091601", "field": "ige", "value": "0", "effective_from": "2025-01-01"},
            ],
            operations=[dependency, dependent],
            evidence_dir=tmp_path,
            effective_as_of=date(2026, 3, 1),
        )


def test_shadow_replay_rejects_dependency_cycles():
    digest = "a" * 64
    first = _operation(digest)
    second = _operation(digest, kind="UPDATE_IGE", before="0", after="5")
    first["operation_id"] = "op-first"
    second["operation_id"] = "op-second"
    first["dependencies"] = ["op-second"]
    second["dependencies"] = ["op-first"]

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        with pytest.raises(ValueError, match="cyclic legal operation dependencies"):
            apply_shadow_operations(
                connection,
                [first, second],
                effective_as_of=date(2026, 3, 1),
            )



def test_shadow_replay_rejects_future_dependency_already_in_ledger():
    digest = "a" * 64
    dependent = _operation(
        digest,
        effective_from="2026-02-01",
        dependencies=("op-existing-future",),
    )

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.execute(
            "INSERT INTO legal_shadow_operations VALUES (?, ?, ?)",
            ["op-existing-future", digest, "prior-instrument"],
        )
        connection.execute(
            """
            INSERT INTO legal_shadow_state
            (code, field, value, effective_from, effective_to, operation_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ["72091601", "igi", "15", date(2026, 3, 1), None, "op-existing-future"],
        )

        with pytest.raises(ValueError, match="operation effective date precedes dependency"):
            apply_shadow_operations(
                connection,
                [dependent],
                effective_as_of=date(2026, 3, 1),
            )

        assert connection.execute(
            "SELECT COUNT(*) FROM legal_shadow_operations"
        ).fetchone()[0] == 1



def test_shadow_replay_rolls_back_prior_operation_when_later_precondition_fails():
    digest = "a" * 64
    first = _operation(digest)
    second = _operation(
        digest,
        kind="UPDATE_IGE",
        before="9",
        after="5",
        effective_from="2026-02-01",
        dependencies=(first["operation_id"],),
    )

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.executemany(
            """
            INSERT INTO legal_shadow_state
            (code, field, value, effective_from, effective_to, operation_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ["72091601", "igi", "10", date(2025, 1, 1), None, "baseline-igi"],
                ["72091601", "ige", "0", date(2025, 1, 1), None, "baseline-ige"],
            ],
        )

        with pytest.raises(ValueError, match="precondition failed"):
            apply_shadow_operations(
                connection,
                [second, first],
                effective_as_of=date(2026, 3, 1),
            )

        state = connection.execute(
            """
            SELECT field, value, effective_from, effective_to
            FROM legal_shadow_state
            ORDER BY field
            """
        ).fetchall()
        operations = connection.execute(
            "SELECT COUNT(*) FROM legal_shadow_operations"
        ).fetchone()[0]

        assert state == [
            ("ige", "0", date(2025, 1, 1), None),
            ("igi", "10", date(2025, 1, 1), None),
        ]
        assert operations == 0


@pytest.mark.parametrize("dependency", ["", "   ", "\t", " op-prerequisite "])
def test_dependency_ids_must_not_be_blank(dependency):
    operation = {
        "operation_id": "op-dependent",
        "instrument_id": "fixture-instrument",
        "kind": "UPDATE_IGI",
        "code": "72091601",
        "before": "10",
        "after": "15",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "sha256": "a" * 64,
        "dependencies": [dependency],
    }
    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        with pytest.raises(ValueError, match="dependencies must contain non-empty IDs"):
            apply_shadow_operations(
                connection, [operation], effective_as_of=date(2026, 3, 1)
            )
        assert connection.execute(
            "SELECT COUNT(*) FROM legal_shadow_operations"
        ).fetchone()[0] == 0
