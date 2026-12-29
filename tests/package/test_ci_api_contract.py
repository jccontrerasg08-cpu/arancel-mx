from __future__ import annotations

from pathlib import Path
import re


CI = Path(".github/workflows/ci.yml")
_JOB_HEADER = re.compile(r"(?m)^  ([A-Za-z0-9_-]+):$")


def _job(name: str) -> str:
    workflow = CI.read_text(encoding="utf-8")
    header = re.search(rf"(?m)^  {re.escape(name)}:$", workflow)
    assert header is not None, f"CI workflow must define job {name}"
    start = header.start()
    following = [
        match.start()
        for match in _JOB_HEADER.finditer(workflow[header.end() :])
    ]
    end = header.end() + following[0] if following else len(workflow)
    return workflow[start:end]


def test_live_source_probes_run_outside_the_required_check() -> None:
    # An official host outage must not block merges through the required `test`.
    assert "Verify documented official URLs are accessible" not in _job("test")
    job = _job("official-sources")

    assert "timeout-minutes: 30" in job
    assert "python -m scripts.check_documented_urls --timeout 15" in job
    assert "python -m scripts.validate_ligie_html_pages --timeout 15" in job


def test_required_ci_type_checks_the_full_package() -> None:
    job = _job("test")

    assert "Type-check full package" in job
    assert "python -m mypy src/arancel_mx" in job


def test_ci_smokes_the_self_hosted_api_python_runtime() -> None:
    job = _job("api-runtime")

    assert 'python-version-file: ".python-version"' in job
    # Versions come from the constraints file only, so Dependabot bumps stay in one place.
    assert (
        'python -m pip install -c requirements/production-build.txt -e ".[api]" pytest httpx2'
    ) in job
    assert "==" not in job.split("-e \".[api]\"", 1)[1].split("\n", 1)[0]
    assert (
        "python -m pytest -q tests/api tests/package/test_api_install_smoke.py"
    ) in job


def test_api_runtime_job_exercises_default_verified_startup() -> None:
    job = _job("api-runtime")

    assert "Smoke-test default FastAPI startup" in job
    assert "ARANCEL_MX_API_DATASET: data-2026.08.15" in job
    assert 'ARANCEL_MX_CACHE_DIR: "${{ runner.temp }}/arancel-mx-api-cache"' in job
    assert "from arancel_mx.api.app import app" in job
    assert "with TestClient(app) as client:" in job
    assert 'client.get("/readyz")' in job
    assert 'client.get("/v1/meta")' in job
