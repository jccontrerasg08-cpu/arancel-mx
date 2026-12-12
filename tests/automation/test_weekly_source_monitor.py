from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "official-data-pipeline.yml"


def test_official_source_review_runs_daily_and_retains_manual_dispatch() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "workflow_dispatch:" in workflow
    # Daily since decision 0002; unchanged sources end as no_change.
    assert '- cron: "17 11 * * *"' in workflow
    assert '- cron: "17 11 * * 1"' not in workflow


def test_workflow_uses_one_instant_for_local_cutoff_and_utc_provenance(tmp_path):
    import os
    import subprocess
    import sys

    import pytest

    if not sys.platform.startswith("linux"):
        pytest.skip("GitHub's Ubuntu runner uses GNU date")
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert '- cron: "47 17 * * *"' in workflow
    block = workflow.split("Resolve Mexico City dataset date and UTC provenance", 1)[1]
    shell = block.split("run: |", 1)[1].split("      - name:", 1)[0]
    for instant, day in [("2027-01-01T05:59:59Z", "2026-12-31"), ("2027-01-01T06:00:00Z", "2027-01-01")]:
        output = tmp_path / day
        subprocess.run(
            ["bash", "-c", shell.replace("$(date -u +%Y-%m-%dT%H:%M:%SZ)", instant)],
            env={**os.environ, "GITHUB_ENV": str(output), "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "1"},
            check=True,
        )
        values = dict(line.split("=", 1) for line in output.read_text().splitlines())
        assert values["DATASET_DATE"] == day
        assert values["DATASET_VERSION"] == day.replace("-", ".")
        assert values["GENERATED_AT"] == instant
