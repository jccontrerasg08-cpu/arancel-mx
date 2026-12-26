"""Watch the scheduled automation and keep one alert issue per job in step with it.

Every scheduled job is a promise that something is checked regularly. This watchdog reads the newest
*automatic* run on main of each job (from its schedule, or chained after another workflow) and keeps
one issue per job:

- opened when the job failed or stopped running on schedule (GitHub delays, drops and, after long
  repository inactivity, disables scheduled workflows; a stalled schedule fails silently otherwise);
- commented only when the state changes, so a job failing every 30 minutes does not flood the issue;
- closed, with the recovering run, when the job passes again.

Manual runs never count, so a dispatched success cannot hide a failed schedule. A chained run that was
skipped (its upstream workflow failed) is not a result either. The data pipeline keeps its
own failure alerts (``scripts.data_alert``); here it is watched for stalls only. The same job list and
thresholds feed the status panel on ``/trust`` (``frontend/src/automation-feed.js``); a test keeps them equal.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
import re
from urllib.parse import quote

from scripts.github_api import GitHubApi, GitHubApiError, GitHubNotFound


ALERT_LABEL = "automation-alert"
LABELS = {
    ALERT_LABEL: ("B60205", "A scheduled job failed or stopped running"),
    "automation": ("1D76DB", "Created or maintained by repository automation"),
}
MARKER = "<!-- arancel-mx-automation-alert:{file} -->"
STATE_MARKER = re.compile(r"<!-- arancel-mx-automation-state:([a-z]+):([0-9]*) -->")
FAILED_CONCLUSIONS = {"failure", "timed_out", "startup_failure"}
# Runs that GitHub started on its own. The canaries also run after each successful data pipeline.
AUTOMATIC_EVENTS = {"schedule", "workflow_run"}
RUN_WINDOW = 20


@dataclass(frozen=True)
class Job:
    file: str
    name: str
    stale_after_hours: int
    alert_on_failure: bool = True


# Keep in step with WATCHED_WORKFLOWS in frontend/src/automation-feed.js.
JOBS: tuple[Job, ...] = (
    Job("official-data-pipeline.yml", "Official data pipeline", 24, alert_on_failure=False),
    Job("source-monitor.yml", "Source monitor", 48),
    Job("published-bundle-canary.yml", "Published release canary", 48),
    Job("nom-annex-canary.yml", "NOM and IMMEX annex canary", 48),
    Job("pypi-freshness.yml", "PyPI package freshness", 48),
    Job("lighthouse-weekly.yml", "Lighthouse audit", 24 * 9),
    Job("trade-maps-freshness.yml", "Trade maps freshness", 24 * 9),
    Job("trade-measures-refresh.yml", "Countervailing duties by fraction", 24 * 9),
    Job("legal-shadow-coverage.yml", "Legal shadow coverage", 48),
)


@dataclass(frozen=True)
class Status:
    job: Job
    state: str  # ok | failed | stale | running | unknown
    run_id: str
    run_url: str
    created_at: str
    conclusion: str

    @property
    def alerting(self) -> bool:
        return self.state == "stale" or (self.state == "failed" and self.job.alert_on_failure)


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def classify(job: Job, run: Mapping[str, object] | None, now: datetime) -> Status:
    """Classify the newest automatic run of one job, with the same rules as the /trust panel."""

    if not run:
        return Status(job, "unknown", "", "", "", "")
    created = _parse_time(run.get("created_at"))
    age_hours = (now - created).total_seconds() / 3600 if created else float("inf")
    conclusion = str(run.get("conclusion") or "")
    if run.get("status") != "completed":
        state = "running"
    elif conclusion == "success":
        state = "ok"
    elif conclusion in FAILED_CONCLUSIONS:
        state = "failed"
    else:
        state = "unknown"
    # Applies to unfinished runs too: every job times out within 30 minutes, so a run still queued or
    # running past the threshold is stuck (for example waiting for a runner), not progressing.
    if age_hours > job.stale_after_hours:
        state = "stale"
    run_id = run.get("id")
    return Status(
        job,
        state,
        str(run_id) if isinstance(run_id, int) and not isinstance(run_id, bool) else "",
        str(run.get("html_url") or ""),
        str(run.get("created_at") or ""),
        conclusion,
    )


def newest_automatic_run(runs: object) -> Mapping[str, object] | None:
    """The newest run GitHub started on its own, skipping manual runs and skipped chained runs."""

    if not isinstance(runs, list):
        return None
    for run in runs:
        if not isinstance(run, Mapping) or run.get("event") not in AUTOMATIC_EVENTS:
            continue
        if run.get("event") == "workflow_run" and run.get("conclusion") == "skipped":
            continue
        return run
    return None


def _runs(client: GitHubApi, job: Job, query: str) -> object:
    response = client.request_json(
        "GET", f"/actions/workflows/{quote(job.file, safe='')}/runs?branch=main&{query}&exclude_pull_requests=true",
    )
    return response.get("workflow_runs") if isinstance(response, Mapping) else None


def latest_automatic_run(client: GitHubApi, job: Job) -> Mapping[str, object] | None:
    # Usually one request: the newest runs of any event, filtered here because the API takes one event.
    run = newest_automatic_run(_runs(client, job, f"per_page={RUN_WINDOW}"))
    if run is not None:
        return run
    # The window held only manual runs: ask for each automatic event, and keep the newest result.
    found = [
        newest_automatic_run(_runs(client, job, f"event={event}&per_page={RUN_WINDOW}"))
        for event in sorted(AUTOMATIC_EVENTS)
    ]
    candidates = [item for item in found if item is not None]
    return max(candidates, key=lambda item: str(item.get("created_at") or ""), default=None)


def _state_line(status: Status) -> str:
    return f"<!-- arancel-mx-automation-state:{status.state}:{status.run_id} -->"


def issue_title(status: Status) -> str:
    what = "stopped running on schedule" if status.state == "stale" else "failing"
    return f"[AUTOMATION] {status.job.name}: {what}"


def issue_body(status: Status, checked_at: datetime, repository: str) -> str:
    job = status.job
    if status.state == "stale":
        summary = (
            f"No automatic run on main in the last {job.stale_after_hours} hours. GitHub may have delayed, "
            "dropped or disabled the schedule (it disables schedules after long repository inactivity)."
        )
    else:
        summary = f"The newest automatic run on main ended as `{status.conclusion}`."
    run = f"[{status.run_id}]({status.run_url})" if status.run_url else "none found"
    return "\n".join(
        [
            MARKER.format(file=job.file),
            _state_line(status),
            f"# {issue_title(status)}",
            "",
            summary,
            "",
            f"- Workflow: [`{job.file}`](https://github.com/{repository}/actions/workflows/{job.file})",
            f"- Newest automatic run: {run}",
            f"- Run started: `{status.created_at or 'unknown'}`",
            f"- Checked: `{checked_at.isoformat(timespec='minutes')}`",
            "",
            "This issue is maintained by `.github/workflows/automation-watchdog.yml`. It closes itself when a later "
            "automatic run passes. Manual runs do not count.",
            "",
        ]
    )


def ensure_labels(client: GitHubApi) -> None:
    for name, (color, description) in LABELS.items():
        try:
            client.request_json("GET", f"/labels/{quote(name, safe='')}")
            continue
        except GitHubNotFound:
            pass
        try:
            client.request_json("POST", "/labels", json={"name": name, "color": color, "description": description})
        except GitHubApiError as error:
            if error.status_code != 422:  # created concurrently
                raise


def open_alerts(client: GitHubApi) -> dict[str, Mapping[str, object]]:
    response = client.request_json("GET", f"/issues?state=open&labels={ALERT_LABEL}&per_page=100")
    if not isinstance(response, list):
        raise ValueError("GitHub issues response must be a list")
    found: dict[str, Mapping[str, object]] = {}
    for issue in response:
        if not isinstance(issue, Mapping) or "pull_request" in issue:
            continue
        body = str(issue.get("body") or "")
        for job in JOBS:
            if MARKER.format(file=job.file) in body:
                if job.file in found:
                    raise ValueError(f"more than one open automation alert for {job.file}")
                found[job.file] = issue
    return found


def _number(issue: Mapping[str, object]) -> int:
    number = issue.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        raise ValueError("automation alert issue is missing a valid number")
    return number


def reconcile(client: GitHubApi, statuses: Sequence[Status], now: datetime, *, dry_run: bool = False) -> list[dict[str, object]]:
    """Open, update or close one alert issue per job. Returns the actions taken (or planned)."""

    existing = open_alerts(client)
    actions: list[dict[str, object]] = []
    labels_ready = False

    def act(kind: str, status: Status, call: Callable[[], object], number: int | None = None) -> None:
        actions.append({"action": kind, "workflow": status.job.file, "state": status.state, "issue": number})
        if not dry_run:
            call()

    for status in statuses:
        issue = existing.get(status.job.file)
        if status.alerting:
            if issue is None:
                if not labels_ready and not dry_run:
                    ensure_labels(client)
                    labels_ready = True
                act("open", status, lambda s=status: client.request_json(
                    "POST", "/issues", json={"title": issue_title(s), "body": issue_body(s, now, client.repository), "labels": [ALERT_LABEL, "automation"]}
                ))
                continue
            number = _number(issue)
            previous = STATE_MARKER.search(str(issue.get("body") or ""))
            if previous and previous.group(1) == status.state and previous.group(2) == status.run_id:
                continue  # nothing new: stay quiet
            act("update", status, lambda s=status, n=number: client.request_json(
                "PATCH", f"/issues/{n}", json={"title": issue_title(s), "body": issue_body(s, now, client.repository)}
            ), number)
            if not previous or previous.group(1) != status.state:
                act("comment", status, lambda s=status, n=number: client.request_json(
                    "POST", f"/issues/{n}/comments", json={"body": f"State changed to **{s.state}**. Newest automatic run: {s.run_url or 'none'}"}
                ), number)
        elif status.state == "ok" and issue is not None:
            number = _number(issue)
            act("comment", status, lambda s=status, n=number: client.request_json(
                "POST", f"/issues/{n}/comments", json={"body": f"Recovered: automatic run {s.run_url} passed."}
            ), number)
            act("close", status, lambda n=number: client.request_json("PATCH", f"/issues/{n}", json={"state": "closed"}), number)
        # running or unknown: leave any open alert as it is until a run settles.
    return actions


def _client_from_environment() -> GitHubApi:
    repository = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    return GitHubApi(repository, token, api_url=os.getenv("GITHUB_API_URL", "https://api.github.com"))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="report the actions without changing issues")
    args = parser.parse_args(list(argv) if argv is not None else None)
    now = datetime.now(timezone.utc)
    try:
        client = _client_from_environment()
        statuses = [classify(job, latest_automatic_run(client, job), now) for job in JOBS]
        actions = reconcile(client, statuses, now, dry_run=args.dry_run)
    except (ValueError, GitHubApiError) as error:
        print(f"error: {error}")
        return 2
    print(json.dumps({
        "dry_run": args.dry_run,
        "jobs": {status.job.file: status.state for status in statuses},
        "actions": actions,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
