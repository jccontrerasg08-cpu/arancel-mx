# Test coverage of the critical boundaries

Measured 2026-12-21 at base `3972595` with
`python -m pytest tests --ignore=tests/e2e --deselect tests/test_documented_urls.py --ignore=tests/package/test_sdist_rebuild.py --cov=arancel_mx --cov-branch`
(1813 passed; three `SHA256SUMS` cases added after the run bring the suite to 1816). Total line and branch coverage: 90.3%. CI enforces at least 87%
(`[tool.coverage.report] fail_under` in `pyproject.toml`, `test` job in `ci.yml`).
The figures are a dated snapshot; rerun the command to refresh them.

A boundary is a place where bad input must be refused rather than passed on:
a fetch from an official host, a release gate, a published file, a public route.

| Boundary | Code | Tests | Coverage |
|---|---|---|---|
| Official fetch: HTTPS only, registered hosts, bounded size, redirects and retries | `sources/http.py` | `tests/sources/test_http.py` | 91.2% |
| Operational source registry: HTTPS and per-entry host allowlist | `sources/registry.py` | `tests/sources/test_registry.py`, `tests/sources/test_registry_consumers.py` | 100% |
| Capture evidence and DOF ledger (append-only, crash-safe) | `sources/capture.py`, `sources/dof_ledger.py`, `sources/legal_evidence.py`, `sources/sidof_note.py` | `tests/sources/test_capture.py`, `test_dof_ledger.py`, `test_legal_evidence.py`, `tests/test_legal_shadow_sidof_captures.py` | 86.7%, 95.9%, 95.2%, 88.5% |
| Capture and reconciliation: a non-publishable report stops the release | `pipeline/official_sources.py`, `pipeline/reconcile.py` | `tests/pipeline/test_official_sources.py`, `test_reconcile.py` | 93.5%, 94.0% |
| Build gate: release metadata must be publishable and well-formed | `pipeline/build.py` | `tests/pipeline/test_build.py`, `test_release_metadata_gate.py` | 89.0% |
| Dataset change detection and rate validity | `pipeline/official_dataset.py`, `pipeline/rate_validity.py` | `tests/pipeline/test_official_dataset*.py`, `test_rate_validity.py` | 89.5%, 94.3% |
| Release verification: manifest, checksums, source archive | `release/package.py`, `release/metadata.py` | `tests/release/test_package.py`, `test_manifest_gates.py`, `test_metadata.py` | 87.0%, 92.2% |
| Publication bundle certification | `certification/bundle.py`, `certification/consumer.py` | `tests/certification/test_bundle.py`, `test_source_archive_gates.py`, `test_consumer.py`, `test_consumer_gates.py`, `test_download_gates.py`, `test_fault_injection.py` | 95%, 98.0% (certification tests alone; 83.1% and 81.3% before, full suite) |
| Legal shadow (never publishable) | `certification/legal_shadow.py`, `pipeline/legal_replay.py`, `pipeline/semantic_reconciliation.py` | `tests/certification/test_legal_shadow.py`, `tests/test_rehearse_legal_shadow.py`, `tests/test_legal_replay_dependencies.py` | 87.3%, 92.9%, 95.2% |
| Static data API and its OpenAPI contract | `static_api.py`, `static_openapi.py` | `tests/test_static_api.py`, `tests/test_static_openapi.py` | 94.8%, 100% |
| FastAPI server | `api/app.py`, `api/routes.py` | `tests/api/` (also run alone in the `api-runtime` job) | 95.9%, 97.0% |
| Consumer dataset integrity | `consumer/integrity.py`, `consumer/dataset.py` | `tests/consumer/` | 89.1%, 100% |
| Workflows: pinned actions, least privilege, pipefail | `.github/workflows/` | `tests/test_workflow_hardening.py`, `tests/package/test_action_pinning.py`, `tests/certification/test_workflow_contract.py` | not measured (YAML) |
| Public site and frontend | `frontend/src/` | `tests/e2e/*.test.mjs` (Node), `tests/e2e/*.spec.mjs` (Playwright; `browser-smoke`, `cross-browser` jobs) | not measured |

## Gaps found and closed in this pass

Before this pass, these fail-closed checks were never run by any test:

- `sources/registry.py`: rejecting a plain-HTTP URL and a host outside the entry's allowlist. Now covered by three tests in `tests/sources/test_registry.py`.
- `pipeline/build.py` (`_validated_release_metadata`): rejecting non-publishable reconciliation (including the string `"true"`), a non-list `source_identity`, an unknown NOM annex status and non-object metadata sections. Now covered by `tests/pipeline/test_release_metadata_gate.py`.
- `release/package.py` (`verify_release`): 21 manifest, artifact and SHA256SUMS checks, including validation status, schema version, row and level counts, non-empty reconciliation errors, a malformed artifact digest, a tampered artifact, and a wrong, malformed or duplicate `SHA256SUMS` entry with the manifest intact. Now covered by `tests/release/test_manifest_gates.py`.

## Known gaps

- Two checks in `release/package.py` cannot fire, because an earlier check rejects the same input: line 168 (`source_identity must not be empty`; `release/metadata.py` rejects an empty list first) and line 229 (`SHA256SUMS checksum is invalid`; `_checksum_lines` already requires 64 hex digits). Harmless; left as is.
- `certification/bundle.py`: the source-archive rejections are now covered by `tests/certification/test_source_archive_gates.py` (14 cases). Its CSV, JSON and DuckDB download checks and the `manifest.source_documents` checks are covered by `tests/certification/test_download_gates.py` (21 cases, including the amendment-provenance checks); the module reaches 95% from the certification tests alone. Four checks cannot be reached through `certify_bundle`: "Missing DuckDB records from CSV" (the consumer row-count gate, unique DuckDB ids and the unexpected-id check leave no CSV record over) and "DuckDB NOM counts query returned no row" (`COUNT(*)` always returns a row), and the missing or invalid `manifest.effective_as_of` checks (the DuckDB release gate runs first and requires it to equal the database's date).
- `certification/consumer.py`: every `certify_duckdb` rejection now has a negative test in `tests/certification/test_consumer_gates.py` (15 cases). Line 76 (`dataset_release` row is `None`) cannot be reached: the count check just before it requires exactly one row. A duplicate or blank `record_id` can only reach the public view through a hand-edited view, because `canonical_record` has a primary key; the tests use that edit.
- `api/repository.py` is at 45.2%: its error paths are reached only through the API tests' happy paths.
- Coverage is not measured for the frontend or the workflow YAML; those rely on the Node, Playwright and hardening tests listed above.
