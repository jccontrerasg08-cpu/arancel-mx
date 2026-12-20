from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import duckdb
import pytest

from arancel_mx.parsers.legal_operations import create_operation
from arancel_mx.pipeline.legal_replay import apply_shadow_operations, initialize_shadow_schema, shadow_state_sha256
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


def test_shadow_replay_rejects_a_baseline_advanced_by_another_writer(tmp_path):
    database = tmp_path / "shadow.duckdb"
    operation = _operation(sha256(b"fixture").hexdigest())
    day = date(2026, 3, 1)
    with duckdb.connect(str(database)) as connection, duckdb.connect(str(database)) as other_writer:
        initialize_shadow_schema(connection)
        connection.execute("INSERT INTO legal_shadow_state VALUES ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline')")
        baseline_sha = shadow_state_sha256(connection)
        other_writer.execute("UPDATE legal_shadow_state SET value = '11'")
        advanced_sha = shadow_state_sha256(other_writer)

        with pytest.raises(ValueError, match="shadow baseline SHA-256 mismatch"):
            apply_shadow_operations(connection, [operation], effective_as_of=day, expected_baseline_sha256=baseline_sha)

        assert shadow_state_sha256(connection) == advanced_sha
        assert connection.execute("SELECT count(*) FROM legal_shadow_operations").fetchone() == (0,)


def test_overlapping_shadow_writers_conflict_even_for_disjoint_fields(tmp_path):
    database = tmp_path / "shadow.duckdb"
    digest = sha256(b"fixture").hexdigest()
    igi = _operation(digest)
    ige = _operation(digest, kind="UPDATE_IGE", before="0", after="5")
    day = date(2026, 3, 1)
    with duckdb.connect(str(database)) as connection, duckdb.connect(str(database)) as another:
        initialize_shadow_schema(connection)
        connection.execute("""
            INSERT INTO legal_shadow_state VALUES
                ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline'),
                ('72091601', 'ige', '0', '2025-01-01', NULL, 'baseline')
        """)
        baseline_sha = shadow_state_sha256(connection)

        class InterleavedConnection:
            def execute(self, sql, params=None):
                result = connection.execute(sql, params)
                if sql.startswith("UPDATE legal_shadow_checkpoint"):
                    with pytest.raises(duckdb.TransactionException, match="[Cc]onflict"):
                        apply_shadow_operations(
                            another, [ige], effective_as_of=day, expected_baseline_sha256=baseline_sha,
                        )
                return result

        receipt = apply_shadow_operations(
            InterleavedConnection(), [igi], effective_as_of=day, expected_baseline_sha256=baseline_sha,
        )
        assert another.execute("SELECT operation_id FROM legal_shadow_operations").fetchall() == [
            (igi["operation_id"],),
        ]
        with pytest.raises(ValueError, match="shadow baseline SHA-256 mismatch"):
            apply_shadow_operations(another, [ige], effective_as_of=day, expected_baseline_sha256=baseline_sha)
        second = apply_shadow_operations(
            another, [ige], effective_as_of=day, expected_baseline_sha256=receipt["result_sha256"],
        )
        assert second["applied"] == [ige["operation_id"]]


def test_shadow_replay_recovers_when_process_exits_after_uncommitted_write(tmp_path):
    database = tmp_path / "shadow.duckdb"
    operation = _operation(sha256(b"fixture").hexdigest())
    with duckdb.connect(str(database)) as connection:
        initialize_shadow_schema(connection)
        connection.execute("INSERT INTO legal_shadow_state VALUES ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline')")
        baseline_sha = shadow_state_sha256(connection)

    worker = """
from datetime import date
import json
import os
import sys
import duckdb
from arancel_mx.pipeline.legal_replay import apply_shadow_operations

class InterruptedConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=None):
        result = self.connection.execute(sql, params)
        if sql.startswith("INSERT INTO legal_shadow_operations"):
            os._exit(73)
        return result

connection = duckdb.connect(sys.argv[1])
apply_shadow_operations(
    InterruptedConnection(connection), [json.loads(sys.argv[2])],
    effective_as_of=date(2026, 3, 1), expected_baseline_sha256=sys.argv[3],
)
"""
    interrupted = subprocess.run(
        [sys.executable, "-c", worker, str(database), json.dumps(operation), baseline_sha],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=30,
    )
    assert interrupted.returncode == 73, interrupted.stderr

    with duckdb.connect(str(database)) as connection:
        assert shadow_state_sha256(connection) == baseline_sha
        assert connection.execute("SELECT count(*) FROM legal_shadow_operations").fetchone() == (0,)
        day = date(2026, 3, 1)
        receipt = apply_shadow_operations(
            connection, [operation], effective_as_of=day, expected_baseline_sha256=baseline_sha,
        )
        assert receipt["applied"] == [operation["operation_id"]]
        assert receipt["baseline_sha256"] == baseline_sha
        assert receipt["result_sha256"] == shadow_state_sha256(connection) != baseline_sha
        retry = apply_shadow_operations(
            connection, [operation], effective_as_of=day, expected_baseline_sha256=receipt["result_sha256"],
        )
        assert retry["skipped"] == [operation["operation_id"]]
        assert retry["result_sha256"] == receipt["result_sha256"]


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


def test_replay_rolls_back_earlier_writes_when_an_affected_field_has_overlapping_baseline_rows():
    digest = sha256(b"fixture").hexdigest()
    first = _operation(digest, kind="UPDATE_IGE", before="0", after="5")
    second = _operation(digest, effective_from="2026-02-01")
    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.execute("""
            INSERT INTO legal_shadow_state VALUES
                ('72091601', 'ige', '0', '2025-01-01', NULL, 'baseline'),
                ('72091601', 'igi', '9', '2024-01-01', NULL, 'baseline'),
                ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline')
        """)
        checkpoint = shadow_state_sha256(connection)
        with pytest.raises(ValueError, match="overlapping shadow baseline"):
            apply_shadow_operations(
                connection, [first, second], effective_as_of=date(2026, 3, 1),
                expected_baseline_sha256=checkpoint,
            )
        assert shadow_state_sha256(connection) == checkpoint
        assert connection.execute("SELECT count(*) FROM legal_shadow_operations").fetchone() == (0,)
        assert connection.execute("SELECT generation FROM legal_shadow_checkpoint").fetchone() == (0,)


@pytest.mark.parametrize("mutation", [
    "DELETE FROM legal_shadow_state WHERE operation_id = ?",
    "UPDATE legal_shadow_state SET value = '999' WHERE operation_id = ?",
    "UPDATE legal_shadow_state SET effective_to = '2026-01-15' WHERE operation_id = ?",
])
def test_retry_rejects_receipt_with_missing_or_inconsistent_saved_state(tmp_path, mutation):
    operation = _operation(sha256(b"fixture").hexdigest())
    day = date(2026, 3, 1)
    with duckdb.connect(str(tmp_path / "shadow.duckdb")) as connection:
        initialize_shadow_schema(connection)
        connection.execute("INSERT INTO legal_shadow_state VALUES ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline')")
        apply_shadow_operations(connection, [operation], effective_as_of=day)
        connection.execute(mutation, [operation["operation_id"]])
        checkpoint = shadow_state_sha256(connection)
        with pytest.raises(ValueError, match="applied operation state mismatch"):
            apply_shadow_operations(
                connection, [operation], effective_as_of=day, expected_baseline_sha256=checkpoint,
            )
        assert shadow_state_sha256(connection) == checkpoint


def test_retry_accepts_interval_shortened_by_a_recorded_later_operation():
    digest = sha256(b"fixture").hexdigest()
    first = _operation(digest)
    second = _operation(digest, before="15", after="20", effective_from="2026-02-01")
    day = date(2026, 3, 1)
    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.execute("INSERT INTO legal_shadow_state VALUES ('72091601', 'igi', '10', '2025-01-01', NULL, 'baseline')")
        apply_shadow_operations(connection, [first, second], effective_as_of=day)
        checkpoint = shadow_state_sha256(connection)
        retry = apply_shadow_operations(
            connection, [second, first], effective_as_of=day, expected_baseline_sha256=checkpoint,
        )
        assert retry["skipped"] == [first["operation_id"], second["operation_id"]]
        assert retry["result_sha256"] == checkpoint


@pytest.mark.parametrize(
    ("field", "value"),
    [("effective_from", "20260301"), ("effective_to", "20260401")],
)
def test_replay_rejects_noncanonical_effective_dates_before_mutation(field, value):
    operation = _operation(sha256(b"official date fixture").hexdigest())
    operation[field] = value

    with duckdb.connect(":memory:") as connection:
        initialize_shadow_schema(connection)
        connection.execute(
            "INSERT INTO legal_shadow_state VALUES (?, ?, ?, ?, ?, ?)",
            ["72091601", "igi", "10", date(2025, 1, 1), None, "baseline"],
        )
        checkpoint = shadow_state_sha256(connection)

        with pytest.raises(ValueError, match=f"operation {field} must"):
            apply_shadow_operations(
                connection,
                [operation],
                effective_as_of=date(2026, 3, 1),
                expected_baseline_sha256=checkpoint,
            )

        assert shadow_state_sha256(connection) == checkpoint
        assert connection.execute(
            "SELECT COUNT(*) FROM legal_shadow_operations"
        ).fetchone() == (0,)
