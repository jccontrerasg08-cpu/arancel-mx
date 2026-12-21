from datetime import datetime, timezone
from pathlib import Path
import re
from urllib.parse import unquote

import pytest

from scripts.automation_watchdog import (
    ALERT_LABEL,
    JOBS,
    MARKER,
    classify,
    main,
    open_alerts,
    reconcile,
)
from scripts import automation_watchdog as watchdog
from scripts.github_api import GitHubNotFound

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
MONITOR = next(job for job in JOBS if job.file == "source-monitor.yml")
PIPELINE = next(job for job in JOBS if job.file == "official-data-pipeline.yml")


def run(**overrides):
    values = {
        "id": 77,
        "status": "completed",
        "conclusion": "success",
        "created_at": "2026-12-20T10:00:00Z",
        "html_url": "https://github.com/o/r/actions/runs/77",
    }
    values.update(overrides)
    return values


class FakeClient:
    repository = "o/r"

    def __init__(self, issues=None, labels=()):
        self.issues = [dict(issue) for issue in (issues or [])]
        self.labels = set(labels)
        self.calls = []

    def request_json(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs.get("json")))
        if method == "GET" and path.startswith("/labels/"):
            if unquote(path.removeprefix("/labels/")) not in self.labels:
                raise GitHubNotFound(404, "Not Found")
            return {}
        if method == "POST" and path == "/labels":
            self.labels.add(kwargs["json"]["name"])
            return {}
        if method == "GET" and path.startswith("/issues?"):
            assert f"labels={ALERT_LABEL}" in path
            return [issue for issue in self.issues if issue["state"] == "open"]
        if method == "POST" and path == "/issues":
            issue = {"number": len(self.issues) + 1, "state": "open", **kwargs["json"]}
            self.issues.append(issue)
            return issue
        number = int(re.search(r"/issues/(\d+)", path).group(1))
        issue = next(item for item in self.issues if item["number"] == number)
        if method == "PATCH":
            issue.update(kwargs["json"])
        return {}

    def mutations(self):
        return [(method, path) for method, path, _ in self.calls if method != "GET"]


def test_classify_uses_the_same_rules_as_the_trust_panel():
    assert classify(MONITOR, run(), NOW).state == "ok"
    assert classify(MONITOR, run(conclusion="failure"), NOW).state == "failed"
    assert classify(MONITOR, run(conclusion="timed_out"), NOW).state == "failed"
    assert classify(MONITOR, run(conclusion="cancelled"), NOW).state == "unknown"
    assert classify(MONITOR, run(status="in_progress", conclusion=None), NOW).state == "running"
    # A run left queued or running past the threshold is stuck, so it alerts like a missing run.
    assert classify(MONITOR, run(status="queued", conclusion=None, created_at="2026-12-01T00:00:00Z"), NOW).state == "stale"
    assert classify(MONITOR, run(status="in_progress", conclusion=None, created_at="2026-12-01T00:00:00Z"), NOW).state == "stale"
    assert classify(MONITOR, run(created_at="2026-12-18T00:00:00Z"), NOW).state == "stale"
    assert classify(MONITOR, None, NOW).state == "unknown"
    assert classify(MONITOR, run(created_at="not a date"), NOW).state == "stale"


def test_a_failure_opens_one_issue_and_repeats_stay_quiet():
    client = FakeClient()
    statuses = [classify(MONITOR, run(conclusion="failure"), NOW)]
    reconcile(client, statuses, NOW)
    assert client.labels == {ALERT_LABEL, "automation"}
    [issue] = client.issues
    assert issue["title"] == "[AUTOMATION] Source monitor: failing"
    assert MARKER.format(file="source-monitor.yml") in issue["body"]
    assert "https://github.com/o/r/actions/workflows/source-monitor.yml" in issue["body"]
    assert issue["labels"] == [ALERT_LABEL, "automation"]

    client.calls.clear()
    assert reconcile(client, statuses, NOW) == []
    assert client.mutations() == []

    client.calls.clear()
    reconcile(client, [classify(MONITOR, run(id=78, conclusion="failure"), NOW)], NOW)
    assert client.mutations() == [("PATCH", "/issues/1")]  # new failing run: body refreshed, no comment


def test_a_state_change_is_commented_and_a_pass_closes_the_issue():
    client = FakeClient()
    reconcile(client, [classify(MONITOR, run(conclusion="failure"), NOW)], NOW)
    client.calls.clear()
    reconcile(client, [classify(MONITOR, run(created_at="2026-12-18T00:00:00Z"), NOW)], NOW)
    assert client.mutations() == [("PATCH", "/issues/1"), ("POST", "/issues/1/comments")]
    assert client.issues[0]["title"] == "[AUTOMATION] Source monitor: stopped running on schedule"

    client.calls.clear()
    actions = reconcile(client, [classify(MONITOR, run(id=90), NOW)], NOW)
    assert [action["action"] for action in actions] == ["comment", "close"]
    assert client.issues[0]["state"] == "closed"


def test_running_or_unknown_leaves_an_open_alert_alone():
    client = FakeClient()
    reconcile(client, [classify(MONITOR, run(conclusion="failure"), NOW)], NOW)
    client.calls.clear()
    reconcile(client, [classify(MONITOR, run(status="queued", conclusion=None), NOW), classify(MONITOR, None, NOW)], NOW)
    assert client.mutations() == []
    assert client.issues[0]["state"] == "open"


def test_the_pipeline_is_watched_for_stalls_only():
    client = FakeClient()
    assert reconcile(client, [classify(PIPELINE, run(conclusion="failure"), NOW)], NOW) == []
    reconcile(client, [classify(PIPELINE, run(created_at="2026-12-18T00:00:00Z"), NOW)], NOW)
    assert client.issues[0]["title"] == "[AUTOMATION] Official data pipeline: stopped running on schedule"


def test_dry_run_plans_without_changing_anything():
    client = FakeClient()
    actions = reconcile(client, [classify(MONITOR, run(conclusion="failure"), NOW)], NOW, dry_run=True)
    assert actions == [{"action": "open", "workflow": "source-monitor.yml", "state": "failed", "issue": None}]
    assert client.mutations() == []


def test_only_marked_issues_count_and_duplicates_fail_closed():
    marker = MARKER.format(file="source-monitor.yml")
    unrelated = {"number": 1, "state": "open", "body": "someone else's issue"}
    pull = {"number": 2, "state": "open", "body": marker, "pull_request": {}}
    assert open_alerts(FakeClient([unrelated, pull])) == {}
    twins = [{"number": 3, "state": "open", "body": marker}, {"number": 4, "state": "open", "body": marker}]
    with pytest.raises(ValueError, match="more than one"):
        open_alerts(FakeClient(twins))


def test_the_job_list_matches_the_trust_panel_and_the_workflows():
    source = (ROOT / "frontend/src/automation-feed.js").read_text(encoding="utf-8")
    panel = {
        file: eval(hours)  # noqa: S307 - literal integer expressions from a repository file, e.g. "24 * 9"
        for file, hours in re.findall(r"file: '([^']+)'.*?staleAfter: ([0-9* ]+)", source)
    }
    # The panel also lists the watchdog itself, which cannot alert on its own stalls.
    assert panel.pop("automation-watchdog.yml") == 9
    assert panel == {job.file: job.stale_after_hours for job in JOBS}
    for job in JOBS:
        workflow = (ROOT / ".github/workflows" / job.file).read_text(encoding="utf-8")
        assert re.search(r"(?m)^\s+schedule:", workflow), job.file


def test_the_watchdog_workflow_scopes_issue_writes_to_one_job():
    workflow = (ROOT / ".github/workflows/automation-watchdog.yml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^permissions:\n\s+contents: read\s*$", workflow)
    assert workflow.count("issues: write") == 1
    assert "python -m scripts.automation_watchdog" in workflow
    assert "default: true" in workflow  # a manual run is a dry run unless asked otherwise


def test_main_reports_configuration_errors(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    assert main(["--dry-run"]) == 2
    assert "error:" in capsys.readouterr().out


def test_only_automatic_runs_count_and_skipped_chained_runs_are_ignored():
    def run(event, conclusion="success", run_id=1):
        return {"id": run_id, "event": event, "status": "completed", "conclusion": conclusion}

    assert watchdog.newest_automatic_run([
        run("workflow_dispatch", run_id=1),
        run("workflow_run", "skipped", run_id=2),
        run("workflow_run", "failure", run_id=3),
        run("schedule", run_id=4),
    ])["id"] == 3
    assert watchdog.newest_automatic_run([run("workflow_dispatch"), run("schedule", "failure", 5)])["id"] == 5
    assert watchdog.newest_automatic_run([run("workflow_dispatch")]) is None
    assert watchdog.newest_automatic_run(None) is None


def test_runs_are_read_newest_first_without_an_event_filter():
    class Client:
        def __init__(self):
            self.paths = []

        def request_json(self, method, path, **kwargs):
            self.paths.append(path)
            return {"workflow_runs": [{"id": 9, "event": "workflow_run", "conclusion": "success"}]}

    client = Client()
    assert watchdog.latest_automatic_run(client, watchdog.JOBS[2])["id"] == 9
    assert "event=" not in client.paths[0] and "branch=main" in client.paths[0]


def test_a_window_of_manual_runs_falls_back_to_each_automatic_event():
    class Client:
        def __init__(self):
            self.paths = []

        def request_json(self, method, path, **kwargs):
            self.paths.append(path)
            if "event=schedule" in path:
                return {"workflow_runs": [{"id": 1, "event": "schedule", "conclusion": "success",
                                           "created_at": "2026-12-19T10:00:00Z"}]}
            if "event=workflow_run" in path:
                return {"workflow_runs": [
                    {"id": 2, "event": "workflow_run", "conclusion": "skipped", "created_at": "2026-12-20T09:00:00Z"},
                    {"id": 3, "event": "workflow_run", "conclusion": "failure", "created_at": "2026-12-20T08:00:00Z"},
                ]}
            return {"workflow_runs": [{"id": n, "event": "workflow_dispatch"} for n in range(10, 30)]}

    client = Client()
    assert watchdog.latest_automatic_run(client, watchdog.JOBS[2])["id"] == 3
    assert len(client.paths) == 3
