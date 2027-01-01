from pathlib import Path

import yaml

from scripts import review_signoff

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "review-signature.yml"


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_signature_workflow_runs_after_merges_of_review_documents_only():
    triggers = _workflow()[True]  # YAML reads the bare key `on` as True
    assert triggers["push"]["branches"] == ["main"]
    assert set(triggers["push"]["paths"]) == {
        "docs/research/decrees/*.md", "docs/research/treaty-preferences/*.md", "docs/research/legal-review-prefill.md",
        "docs/research/legal-review-checklist.md",
    }


def test_signature_workflow_opens_a_draft_pr_and_never_merges_or_pushes_to_main():
    workflow = _workflow()
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["sign"]
    assert job["permissions"] == {"contents": "write", "pull-requests": "write", "actions": "write"}
    script = job["steps"][-1]["run"]
    assert "-F draft=true" in script and 'branch="bot/firma-$pr"' in script
    assert "/merge" not in script and "heads/main" not in script and "git push" not in script
    assert "|| true" not in WORKFLOW.read_text(encoding="utf-8")


def test_signature_workflow_looks_for_the_same_blank_line_sign_fills():
    script = _workflow()["jobs"]["sign"]["steps"][-1]["run"]
    assert f"placeholder='{review_signoff.PLACEHOLDER}'" in script
    assert "scripts/review_signoff.py sign" in script


def test_signature_workflow_starts_the_ci_on_its_own_pr():
    script = _workflow()["jobs"]["sign"]["steps"][-1]["run"]
    dispatch = 'gh api -X POST "repos/$GITHUB_REPOSITORY/actions/workflows/ci.yml/dispatches" -f ref="$branch"'
    assert dispatch in script
    assert script.index(dispatch) > script.index('-F draft=true')  # only after the PR exists
    # The only workflow it may dispatch is the CI, and only on its own bot/firma-* branch.
    assert script.count("/dispatches") == 1


def test_a_dispatched_ci_run_never_skips_the_signature_gate():
    ci = yaml.safe_load((WORKFLOW.parent / "ci.yml").read_text(encoding="utf-8"))
    assert "workflow_dispatch" in ci[True]
    gate = next(s for s in ci["jobs"]["test"]["steps"] if s.get("name") == "Signature gate for legal review documents")
    assert gate["if"] == "github.event_name != 'push'"
    # Without a base to diff against, a dispatched run checks every review document.
    assert "printf '%s\\n' docs/research/decrees/*.md docs/research/treaty-preferences/*.md docs/research/legal-review-prefill.md" in gate["run"]
    assert "python -m scripts.review_signoff check $(cat review-docs.txt)" in gate["run"]
