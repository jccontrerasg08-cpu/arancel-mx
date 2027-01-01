# Automation and engineering log

This file is append-only. Add a new dated entry for each meaningful autonomous or manual engineering iteration. Do not rewrite previous entries. Use UTC and record evidence rather than narrative claims.

## 2026-12-19: portable handoff initialized

- Repository: `jccontrerasg08-cpu/arancel-mx`.
- Main SHA observed: `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- PR #431 observed open/draft at `968befee6a2822683d75573afcc69d9099573078`; docs-only platform architecture package.
- PR #429 observed open/draft at `66a515096e17e1702bd059051c52763ec79c2ef5`; legal shadow work.
- Runtime registry inspected: `src/arancel_mx/sources/source_registry.json`, loader `src/arancel_mx/sources/registry.py`, tests `tests/sources/test_registry.py`. Confirmed it is a tariff-pipeline registry, not a national catalogue.
- Official pipeline workflow inspected at `.github/workflows/official-data-pipeline.yml`; no changes made to runtime or publication controls in this iteration.
- Created portable agent instructions, project handoff, prioritized work queue and this log.
- Tests: not run. This iteration used GitHub repository APIs only; no local checkout or executable test environment was available.
- CI: not yet available for the new branch at log creation.
- Scheduling: the existing ChatGPT task named “Operación de arancel-mx” is configured hourly, but its prompt update was rejected by the current plan's scheduling constraint. A new hourly task could not be created. Do not claim the new protocol is active in that task until the automation is successfully updated. Existing automation prompt/schedule was not modified.
- Safety: no merge, release, deployment, source activation, dataset change, legal publication, secret, permission or infrastructure change.
- Next: P0 inventory of producers/consumers and workflow publication gates, then P1 schema/validator/fixtures in a separate reviewed slice.


## 2026-12-19: handoff PR opened and CI checked

- Opened draft PR #432: https://github.com/jccontrerasg08-cpu/arancel-mx/pull/432
- Branch: `codex/ai-handoff-operating-system`; initial head SHA: `2f81ea866277bf6f79a6f8ee1a959b7134d1db0c`.
- Compare against main: 4 commits ahead, 0 behind; 4 files added, 257 lines added, 0 deletions.
- CI lookup for the PR head returned no GitHub Actions workflow runs. Combined status contained Vercel = pending. No pass is claimed.
- No code tests or Markdown lint executed; GitHub API inspection only.
- PR remains draft and unmerged. Next: inspect Vercel result and obtain human review; proceed to P0/P1 only in a separate bounded slice.


## 2026-12-19: PR #432 final head check

- Latest head SHA: `5c2275c76bf05b432b80827a54a8a30c414e997b`.
- PR #432 remains open, draft and mergeable; 6 commits ahead of main, 0 behind; 4 files changed, 268 additions, 0 deletions.
- GitHub Actions CI run #50534151148 is pending. At the check-runs snapshot, CodeQL JavaScript/TypeScript was in progress and CodeQL Actions was queued. Vercel status remained pending. No CI pass is claimed.
- Next verification: refresh all checks after completion and inspect any failures before considering review readiness.


## 2026-12-19: Source Registry v2 contract slice opened

- Refreshed main: `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- Inspected operational registry, loader, existing registry tests, source documentation, external-trade coverage test, package dependencies and workflow inventory.
- Confirmed current runtime registry remains tariff-pipeline-specific; no existing JSON Schema dependency is declared, so the new validator uses only Python standard library.
- Opened draft PR #433: https://github.com/jccontrerasg08-cpu/arancel-mx/pull/433
- Branch: `codex/source-registry-v2-contract`; head SHA: `4e184da857936425ae0848c4f48a2831a5de3c7e`.
- Files: `schemas/source-registry-v2.schema.json`, `scripts/validate_source_registry_v2.py`, `tests/test_source_registry_v2.py`, `docs/source-registry-v2-contract.md`.
- The contract records authority/source/collection/channel IDs, source roles, HTTPS allowlists, MIME, discovery method, cadence, terms/redistribution, retention, fallbacks and coverage. Fixtures use `example.test` only.
- Compatibility: did not modify the existing LIGIE/NICO registry, loader, pipeline, datasets, API, workflows or release process.
- Verification: inspected committed files and compare result (4 files, 289 additions, 0 deletions). No local checkout/runtime available; pytest, Ruff, schema meta-validation and CLI were not executed. PR workflow lookup returned no runs at check time; do not claim CI pass.
- Review hardening: corrected stable-ID regex escaping and guarded enum checks against malformed non-string JSON values before opening PR.
- Scheduling: hourly task prompt still not updated; no new coding loop claimed.
- Safety: no merge, deploy, source activation, data publication or production changes.
- Next: inspect CI for PR #433; add malformed nested-type tests and schema/validator parity; continue P0 producer/consumer inventory; then design compatibility adapter. Keep PR draft.


## 2026-12-19: Source Registry v2 validator hardening and CI queued

- PR #433 latest observed head: `ccd73e78e1341c122c4763add63016795f1bb92b`; PR remains open, draft and mergeable.
- Added regression test for malformed nested values (enum-like fields supplied as arrays) to ensure validation returns diagnostics rather than raising TypeError.
- Corrected stable-ID regex escaping in the validator after inspecting the committed source.
- CI workflow run #50534954171 was created for this exact head; at the latest check it was pending with zero jobs reported yet. Combined status: Vercel pending. No green CI or local pytest result is claimed.
- Initial P0 tree inventory: 20 files under source modules, 10 source-focused test files, 10 GitHub Actions workflows; external trade catalogue and map tests exist separately. Producer/consumer call-site inventory remains incomplete.
- PR #432 handoff snapshot corrected to the observed current head SHA. Its queue now tracks PR #433 and the first P1 slice.
- No production/runtime/data/workflow changes, no source activation, no merge, no deployment or legal publication.
- Next: inspect CI result; validate schema meta-structure and validator parity; map all registry references and publication gates; keep work on the existing PRs rather than opening more concurrent PRs.


## 2026-12-19: hourly automation update rejected by plan

- Looked up existing task “Operación de arancel-mx”: enabled, active, saved schedule `FREQ=HOURLY`; prompt still references obsolete PRs #362-365.
- Attempted to replace only its prompt, without changing its schedule. The Automations service rejected the update with `automation_schedule_not_available`, constraint `frequency`, requested `hourly`, allowed `once,daily,weekly,monthly,yearly`.
- Existing task was not changed. Do not treat the new AI handoff protocol as active in the hourly task. The account has a grandfathered/previously saved hourly task, but current plan rules prevent updating it or creating a new hourly task.
- A daily schedule is supported, but was not substituted because the user requested hourly and no consent was given to reduce the cadence.
- Latest observed PR #432 head after handoff updates: `2308457520aaa8635d53372009a1a68f886811c3`. Latest PR #433 head remains `ccd73e78e1341c122c4763add63016795f1bb92b`; CI run #50534954171 was queued/pending, Vercel pending.
- No schedule, task prompt, code, runtime, workflow, data, secrets, permissions, deployment or production state was changed by the rejected operation.


## 2026-12-19: PR #433 CI partial status

- Latest PR #433 head verified: `ccd73e78e1341c122c4763add63016795f1bb92b`.
- Workflow run #50534954171: `api-runtime` success; `official-sources` success; `cross-browser`, `test` and `browser-smoke` still in progress at the last poll.
- Combined Vercel status remained pending. No overall CI pass claimed.
- Posted the same status and the malformed nested-type regression test update in PR #433 conversation.
- Next: poll this exact run to completion; inspect any failing job/logs; do not modify the head while this run is active unless a verified defect requires a new run.


## 2026-12-19: repository-wide Markdown audit and documentation corrections

- Enumerated 83 Markdown files on main SHA `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`: 70 under `docs/`, 8 at repository root, 4 `.cursor/skills/` files and one PR template.
- Inspected all 83 documents for product scope, implementation claims, sources/authority, workflow semantics, publication, legal certification, dated research and internal navigation.
- Created `docs/platform/MARKDOWN-AUDIT.md` on draft PR #431.
- Corrected README.md/README.en.md, docs/README.md, architecture, release-process, sources, source-history, official-source-roles, GitHub settings, project overview, legal automation phase 04, external-trade coverage map and trade hub on PR #431.
- Repaired literal `\\n` table separators and duplicate platform index sections in `docs/README.md`; clarified that `no_change` skips a new Release but Pages may still materialize the previous release; separated technical bundle certification/attestation from independent legal certification.
- Updated PR #431 description to reflect 27 changed files (2,060 additions, 37 deletions) and the audit. Latest observed head `a9fd2f89846c25dcdae138491a292560694c3ccf`; CI was queued at the last poll. Do not claim success until all checks finish.
- PR #429 and #432/#433 had all observed checks green on their recorded SHAs; #429 remains shadow-only, #433 remains an isolated contract proposal.
- No merge, runtime change, data change, release, deployment, source activation, secret/permission change or legal publication was performed.
- Remaining: automated relative-link/heading checks, Markdown lint, inspect final CI, and refresh the audit after any new changes.


## 2026-12-19: public frontend audit cross-check

- Cross-checked the supplied read-only site audit against GitHub `main` source at `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- Confirmed A-01 in `frontend/src/pages.jsx`: `/release-analytics` and `/releases` both route to generic `MarketingPage`. Existing `ReleaseDiffPanel` validates a published verified diff and is currently mounted on `/data`, not the analytics route.
- Confirmed A-02 in `frontend/src/pages.jsx`: all eight documentation cards display the same generic description. Inspected the eight target Markdown files to identify their distinct purposes.
- Confirmed A-03 date in `frontend/src/content.js`: ANAM glossary consultation date is 2026-08-19. Counted 189 `term` entries in `frontend/src/glossary-data.js`; individual legal/documentary currency not verified.
- Verified GitHub release `data-2026.12.19` exists, is immutable and exposes six assets in release metadata. Asset bytes and the 8,183/11,514 counts were not independently reconciled in this iteration.
- Public SPA fetch returned only the app wrapper in the available web reader. No TinyFish session was started due the negative balance reported by the supplied audit; no charge or top-up made.
- Added `docs/platform/PRODUCT-AUDIT-2026-12-19.md` and linked it from `docs/platform/CURRENT-STATUS.md` and `docs/README.md` on PR #431. Latest observed PR #431 head: `09c88c5e38a44432fe9d1d251f14c6c174c574df`; CI run #50536936803 had jobs in progress/queued when inspected. No green CI claim.
- Added A-01/A-02/A-03 remediation and acceptance criteria to this queue.
- No runtime code, dataset, legal content, release, deployment, secrets, permissions, infrastructure or production state changed. PRs remain drafts; no merge or publication.
- Next: implement A-02 and A-01 in a bounded frontend change, then perform official-source comparison for A-03 with preserved snapshots and human semantic review.


## 2026-12-19: documentation CI failure classified and test expectation corrected

- PR #431 prior head CI run #50536936803: `api-runtime` failed in `tests/api/test_public_api_docs_contract.py::test_external_consumption_guide_documents_static_api_and_deprecated_v1`; 91 passed, 1 failed.
- Failure cause: the test expected `2027-01-31`, while the current external-consumption guide correctly records hosted Vercel `/v1` retirement on `2026-11-20`; the test also searched capitalized `Deprecation` in a lowercased string.
- Corrected only the test expectations to lowercase `deprecation` and `2026-11-20`. No runtime API code or production behavior changed.
- The correction and audit report update produced latest PR #431 head `e37dc946bee02d96d2918f2205d425982e27ac6e`. No new Actions run was visible for that exact SHA at the last lookup; Vercel check reported build-rate-limit. Therefore the test correction is not yet verified by CI.
- Product audit A-01/A-02/A-03 and acceptance criteria are recorded in PR #431. No browser session, Lighthouse, dynamic security scan, release asset download or dataset reconciliation was performed.
- Next: refresh PR #431 workflow runs; if no run is created, inspect Actions trigger/branch behavior. Do not rerun or alter workflow settings without evidence.


## 2026-12-19 21:45 UTC: frontend A-01/A-02/A-03, legal-status contract, PR CI repairs

- Agent: Claude Code (cloud session). Main observed `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b` at start and end.
- Branch `j/intelligent-gates-zzooj5` (from main, no PR, so no CI run): `78ffe42` A-01 audited `/release-analytics` (meta, manifest, diff index and report; SHA-256 of index and report against `manifest.json`; declared counts vs change list; figures withheld on any failure; missing manifest fails closed), A-02 eight real documentation summaries with verbatim examples, A-03 `scripts/audit_glossary.py` (never edits the glossary) and corrected glossary date wording. `fc5739e` stops tracking `test-results/`. `2d5df54` adds `legal_certification: {status: not_certified}` to `/data/v1/meta.json` (additive, static format 1) and shows it on `/trust` and `/release-analytics`. `7f9148d` fixes overflow found by the route sweep.
- PR #431 `f69179a`: aligned five stale keyword contracts with the corrected guides (retired `/v1` no longer sends Deprecation headers; `/api/trade_balance` is the one proxy; Spanish "bloquea la publicación"; runbook warns Neon deletion is irreversible; national-platform section moved under Alcance to keep the seven-section README limit). CI: `api-runtime` and `test` went from failure to success.
- PR #433 `77ed417`: first local run of the contract tests (7 passed, then 9 with two new tests). Parity run with jsonschema Draft 2020-12 on 24 mutations: validator accepted uppercase hosts (fixed) and self-fallback (now rejected); remaining differences are validator-stricter and documented. CI green.
- Tests run locally on the branch: ruff (pass), mypy (pass, 91 files), node frontend contracts (122 pass), new pytest files (glossary audit 4, documentation examples 5, static API 26 incl. legal status), Playwright Chromium full suite: 121 passed, 4 failed (the Ctrl+K palette tests, which also fail on `main` here). New `release-analytics.spec.mjs`: 7 passed. Full pytest by directory: all pass except tests needing hosts this environment blocks (`test_documented_urls.py`, `test_ligie_html_pages.py`: SNICE 403 from the agent proxy). `tests/package/` exceeded the 240 s chunk limit; rerun pending at log time.
- Not done: official ANAM glossary capture (host not reachable), CSP, bundle split, axe audit, Firefox/WebKit locally, production deploy checks (`arancel-mx.vercel.app` not reachable from this environment).
- Safety: no merge, release, deploy, source activation, legal publication, secret, permission or infrastructure change. Pushed only to `j/intelligent-gates-zzooj5`, #431 and #433 branches, and this branch, without force.
- Next: open a draft PR for `j/intelligent-gates-zzooj5` (or fold it into an existing one) so CI covers it; then obtain an archived ANAM glossary capture and run `scripts/audit_glossary.py --official`.

## 2026-12-19 22:10 UTC: production evidence after network access was granted

- The session moved to a personal environment that allows `arancel-mx.vercel.app`, `jccontrerasg08-cpu.github.io`, `www.snice.gob.mx` and `www.anam.gob.mx` (approved by the owner).
- Production `/data/v1/meta.json` serves `data-2026.12.19.r0001` (8,183 fractions, 11,514 NICO, `release_verified: true`, `nom_status: available`, no `legal_certification` field yet: that field exists only on branch `j/intelligent-gates-zzooj5`).
- The A-01 loader on that branch, run in Node against the production `/data/v1`, passed all 27 checks, including SHA-256 of `diffs/index.json` and of the report against `manifest.json`. The published pair is `2026.12.19` -> `2026.12.19.r0001` with 0 changes in tariff rows (26,648 each side), NOM and National Notes, so the live analytics page would show "no differences" for that pair.
- Production in Chromium still shows the generic `/release-analytics` page, eight identical documentation cards and the old glossary eyebrow: the fixes are not deployed (not merged; no deploy performed).
- `www.anam.gob.mx/glosario-anam/` answers 403 from its CDN (Akamai "Access Denied") to this environment. No evasion was attempted; an official capture must be saved by a person from a browser in the JSON format documented in `scripts/audit_glossary.py`.
- With SNICE reachable, `tests/test_ligie_html_pages.py` passed (19). `tests/package/test_sdist_rebuild.py` fails here only because the uv-created venv has no `pip`; CI installs pip.
- Next: draft PR for `j/intelligent-gates-zzooj5` so CI runs on it; consider publishing the comparison against the last release whose content differs, since revision pairs can be identical.

## 2026-12-19 23:30 UTC: draft PR #434, CSP Report-Only, bundle split, CodeQL fix

- Draft PR #434 opened for `j/intelligent-gates-zzooj5` (not merged). Commits since the last entry: `b3f2367` adds a `Content-Security-Policy-Report-Only` header in `vercel.json` (hashes for the two inline scripts and the one inline handler; no `unsafe-inline` for scripts) and lazy-loads the trade-context charts (main chunk 534 kB -> 463 kB, gzip 173 kB -> 147 kB). `d4b2bcd` replaces a regex in the CSP hash test with `html.parser` after CodeQL reported "bad HTML filtering regexp" (high) on `tests/test_public_site.py`.
- CI on `d4b2bcd`: test, api-runtime, browser-smoke, cross-browser, official-sources, CodeQL (python, actions, javascript-typescript) all success.
- Local evidence: CSP enforced in Chromium over 21 routes gave 0 violations; the same run without the hashes gave 62 (negative control).
- Vercel preview of `7f9148d` (viewed through a share link): new `/release-analytics` h1, verdict verified (27/27 checks), 8 distinct documentation cards, corrected glossary eyebrow, `/trust` shows "No certificada", no horizontal overflow, no page errors. Later previews are blocked by the Vercel free-tier build rate limit, so `b3f2367`/`d4b2bcd` have no preview yet.
- The CSP stays Report-Only until a preview of `b3f2367` or later shows no violations from Vercel's own scripts.
- Safety: no merge, deploy, release, source activation, legal publication, secret or permission change.
- Next: preview check of the CSP once the rate limit resets; official ANAM glossary capture by a person; axe/contrast audit; Firefox/WebKit locally.

## 2026-12-20 00:30 UTC: CSP enforced on PR #434 after preview verification

- Vercel preview of `d4b2bcd` (Report-Only policy), viewed through a share link: 21 routes plus search, Ctrl+K palette, a record page, trade charts and releases gave 0 violations, Vercel insights scripts included; the only third-party hosts contacted were Google Fonts. Control: an injected inline script and an external image were both reported.
- `51aaa9b` renames the header to `Content-Security-Policy` (enforced); the test now rejects a Report-Only header. CI on `51aaa9b`: all checks success.
- Preview of `51aaa9b` serves the enforced header: 21 routes render (expected h1, React root mounted, `/release-analytics` verdict verified) with 0 CSP blocks.
- The CodeQL review thread on `tests/test_public_site.py` is resolved (outdated after `d4b2bcd`).
- Safety: nothing merged or deployed to production; the policy reaches production only through a merge of #434.

## 2026-12-20 02:00 UTC: accessibility audit and fixes on PR #434

- axe-core 4.14.1 (installed in a scratch directory, not in the repo) on 20 routes, light and dark theme (`data-theme`, which the first pass had missed), reduced motion and settled pages. Transient findings from fade-in animations were separated from real ones by re-running with `reducedMotion: 'reduce'`.
- Real findings, fixed in `0f4c17a`: brand green `#00855a` and muted `#61707c` below 4.5:1 on their tints (now `#006f4a`, `#5a6874`); dark-theme primary button white on `#67c6df` (1.95:1, now dark text); dark home badges (`#2a8f6c`, `#b8681a` darkened); trade-structure soft/mute labels in dark; quick-search button name did not contain its visible text (name now from content plus a visually hidden verb; label visually hidden, not removed, on small screens; `aria-keyshortcuts`).
- `tests/test_frontend_contrast.py` pins the pairs; negative control with the old colours fails.
- `c80c8e5` moves an S310 `noqa` in `api/trade_balance.py` to the flagged line (fixed https INEGI host, token escaped; path outside CI's ruff scope).
- CI on `c80c8e5`: all checks success. Preview of `c80c8e5`: axe 0 violations on 21 routes (including the real 404) in both themes; the enforced CSP blocked the injected axe script until `bypassCSP` was used, confirming enforcement.
- Also checked: 83 Markdown files have no broken relative links or anchors; outside ADRs no document presents hosted `/v1` or Neon as active; every public HTML page has a unique title, description, canonical and OG tags.
- Playwright Chromium locally: 123 passed, same 4 Ctrl+K failures as on `main` in this environment (pass in CI).
- Safety: no merge, deploy, release, source activation, legal publication, secret or permission change.

## 2026-12-20 04:20 UTC: PR #434 merged; production verified

- The owner asked to merge. PR #434 was marked ready and squash-merged as `f61c148` (repository rules: squash only, `test` required, branch up to date; head `c80c8e5` had all checks green and main was still `a8904e8`).
- Vercel deployed main. Production check in Chromium: header `Content-Security-Policy` (enforced), 21 routes with expected h1 and 0 CSP violations, `/release-analytics` verdict verified.
- `legal_certification` in `/data/v1/meta.json` appears only after the next static API build on gh-pages; the frontend shows "No certificada" while the field is absent.
- Next: update and merge #432, #433, #431 and #429 one at a time after verification; #429 needs a fail-closed review of its legal shadow boundary.

## 2026-12-20 05:13 UTC: mission PRs merged one at a time; OpenAPI contract and DOF feed

- At the owner's request each PR was merged on its own: first main was merged into the branch (no rebase or force), then tests ran locally, CI went green, and the PR was squash-merged:
  - #432 as `fc269a3`
  - #433 as `b6a58a0`
  - #431 as `7d5e1fd` (40 documentation tests; 103 Markdown files with 0 broken links)
  - #429 as `74692d6`
- #429 review:
  - The legal shadow stays isolated. `release_gate_passed` and `publishable` are hard-coded false, the new evidence-capture flags in `watch_dof` require `--dry-run`, and no workflow changed.
  - Its one conflict, the `docs/roadmap/legal-automation-04-certification.md` status, was resolved by keeping main's status line and the branch's integration table.
  - Locally, 828 tests passed. Two failures are environmental and pass in CI: a venv without `pip` for the sdist rebuild, and a subprocess test without `PYTHONPATH`.
- PR #435 adds `/data/v1/openapi.json`, generated by `static_openapi.py` on every static API build. It follows the legislation.gov.uk patterns in the reference register.
  - Checks: a strict schema validator checks every published file in tests, and `openapi-spec-validator` accepts the document and rejects a broken control.
  - The same PR adds `/feeds/dof-changes.xml`: an Atom feed of the 26 DOF instruments, linked from `/changes`, with the "Consulta el DOF para efectos legales." caveat in each entry.
- Environmental failure: `tests/test_documented_urls.py` fails here only because the proxy blocks `dof.gob.mx` and `contributor-covenant.org`.
- Safety: no release, source activation, legal publication, secret or permission change. Merges to main deploy the site through Vercel, as the owner asked.
- Still blocked: the official ANAM glossary capture (Akamai 403) needs a person. The effects API and bulk downloads are pending.

## 2026-12-20 05:45 UTC: automation review against comparable projects

- Comparable projects reviewed:
  - Federal Register public inspection
  - UK Trade Tariff backend sync
  - git scraping and Flat Data
- The scheduled jobs were already healthy on main:
  - data pipeline 4 times a day, with alert issues that close on recovery
  - DOF watch, which opened 6 `dof-candidate` issues
  - source monitor every 30 minutes
  - daily canaries for the published bundle, the NOM/IMMEX annexes and PyPI
  - weekly Lighthouse audit
  - Dependabot for pip, npm and Actions
- Gaps found:
  - DOF detections waiting for review were visible only in GitHub issues.
  - Canary failures were visible only as red runs in Actions. None of the five canaries opens an alert issue.
- Implemented:
  - `/changes` lists open `dof-candidate` issues opened by `github-actions[bot]`, apart from the timeline. Links are rebuilt from the issue and DOF note numbers.
  - `/trust` shows the newest scheduled run on main of the pipeline and the five canaries; manual runs do not count, so they cannot hide a failed or stopped schedule.
  - Both read the public GitHub API from the browser, which the CSP already allowed, and fail soft.
- Verified:
  - 5 node tests and 3 Playwright tests, including a forged issue with markup that is not shown
  - full Chromium suite: 126 passed, plus the same 4 Ctrl+K failures this environment has on main
  - axe 0 violations on `/changes` and `/trust` in both themes
  - parsers run on the real API data: 6 candidates, 6 jobs passing
- Production after #435:
  - `/data/v1/openapi.json` is live since the 05:31 UTC pipeline run.
  - `meta.json` carries `legal_certification: not_certified`.
  - `meta`, `manifest`, `chapters`, `sections`, `nom-index`, records, provenance, national notes, regulations, the diff index and the latest diff all validate against the published contract with `jsonschema` 2020-12.
- Not done; needs the owner: deduplicated alert issues for the canaries. They need `issues: write` on those workflows, a permission change the mission brief reserves for the owner.
- Safety: no release, source activation, legal publication, secret or permission change.

## 2026-12-20 06:20 UTC: automation watchdog for every scheduled job

- The owner approved `issues: write` for canary alerts and asked to automate everything.
- Instead of adding the permission to five workflows, one scheduled job holds it: `automation-watchdog.yml`, every 3 hours.
  - It reads the newest *scheduled* run on main of the pipeline and the five canaries.
  - It keeps one `automation-alert` issue per job: opened on failure or stall, quiet while the state holds, commented on a state change, closed on recovery.
  - The pipeline is watched for stalls only, because its failures already go through `data_alert`. The separate label keeps the pipeline's recovery step from closing canary alerts.
- A stalled schedule is now detected. GitHub can delay, drop or disable cron runs, and that failure is otherwise silent.
- `/trust` lists the watchdog itself, so a stalled watchdog is visible. A test keeps the job list and thresholds equal between the script and the panel.
- Verification:
  - 10 pytest cases and the workflow hardening, contract and import tests
  - 143 node tests and 3 Playwright tests
  - ruff
  - read-only dry run against the live repository: all six jobs passing, no planned actions
- Left manual on purpose, with reasons in `docs/operations/public-service-observability.md`:
  - review of DOF detections, a legal decision
  - production certification, which creates and deletes a temporary release
  - DOF ledger rehearsal, made redundant by the daily watch
  - Dependabot merges, whose pins feed the official data build
- Safety: no release, source activation, legal publication or secret change. The only permission change is the owner-approved `issues: write` on the watchdog job.

## 2026-12-20 08:40 UTC: draft backlog merged; watchdog follows chained runs

- The owner asked to continue and to merge verified work. Each of the 12 open drafts was merged with current `main` (no rebase), tested locally, marked ready, reviewed by Codex and merged only after `test` and the other CI jobs passed and every review thread was resolved.
- Merged:
  - #422 canaries after each successful pipeline. The stricter public-contract check passed against production (`2026.12.19.r0002`).
  - #426 degraded DOF discovery in the monitor summary. Codex fix: the warning names the real cause, so an outage is no longer reported as missing index headings.
  - #437 crash-safe ledger append. Codex fixes: the replacement keeps the ledger's mode, and a new ledger gets the process umask.
  - #424 public API delivery alert. Codex fix: the alert also runs when the whole workflow was cancelled.
  - #404 offline rollback rehearsal. Ran it on `data-2026.12.19.r0001` and `r0002`: the corruption was detected and the exact baseline manifest (491 files) restored. The docs now download both releases into one cache first, which a late Codex note and this run both found was missing.
  - #411 latest data release chosen apart from package releases. Live: `latest()` resolves `data-2026.12.19.r0002` from 80 data releases. Codex fix: drafts and prereleases are skipped before tag validation.
  - #413 estimator IGI provenance. Codex fix, confirmed on published data: a NICO (`0101210100`, `igi: null`) inherits its fraction's IGI only from the same release.
  - #421 PyPI bytes against the approved build. Live: the verifier accepted the real PyPI 0.3.8 wheel and sdist and rejected a tampered sdist. The wheel hash matches the original build log. Codex fix: resets and incomplete reads mid-response are retried.
  - #417 PyPI/Vercel hash parity. A local build of `r0002` publishes hashes equal to the cached release, and the parity script passed end to end against it. The OpenAPI `Meta` schema now requires both hashes.
- Closed as superseded by #429: #392, #393 and #414. Every file is identical to or older than `main`; the branches are kept.
- Watchdog and `/trust` now read the newest *automatic* run (scheduled, or chained after the pipeline). Manual runs and skipped chained runs never count, so a failing post-pipeline canary alerts at once. It is still one API request per job. A dry run against the live repository found all six jobs passing and planned no actions.
- Pending observation: #417's parity check passes only after the next pipeline run republishes `meta.json` with the hashes (scheduled 11:17 UTC; the chained `pypi-freshness` run follows).
- Safety: no release, deployment trigger, source activation, legal publication, secret or permission change.

## 2026-12-20 20:30 UTC: post-merge verification and full production review

- First automatic runs after the merges, all on `main`:
  - Data pipeline `50621247050` (scheduled, 11:49 UTC): build, publish, Pages and notify passed; `data-2026.12.20` published.
  - Chained after it: release canary, NOM/IMMEX canary and `pypi-freshness` passed. The parity step compared the PyPI package's verified release with `/data/v1/meta.json` by hash.
  - Production `meta.json`: `data-2026.12.20`, `release_verified: true`, both release hashes present.
  - Automation watchdog: scheduled runs at 15:16 and 19:23 UTC passed; no `automation-alert` issue open.
  - Vercel production deployed again after the daily deployment limit reset; `/trust` serves the #439 wording from `main`'s bundle.
- Merged #440 (roadmap status after #429; `74692d6` corrected from "merge commit" to squash) and #441 (`no_change` disposition for reviewed instruments, plus a test that a `no_change` review cannot hide operations found for its note). CI green and Codex reviews with no findings on both final heads.
- Production review of all 19 sitemap routes, desktop and mobile: every route 200 with its own title, description and canonical; no broken internal link; security headers present; no horizontal overflow; no console error from the site itself. axe (WCAG 2.1 AA) clean on 18 routes; `/release-analytics` had 59 contrast failures from the scroll-linked fade on its tall audit table, fixed on this branch.
- Found and fixed on this branch: `/trust` reported "no job needs attention" when GitHub's anonymous rate limit refused some requests. Refused rows now read "No disponible" and are counted in the summary; successful answers are reused for 10 minutes per session.
- Status documents (`CURRENT-STATUS.md`, `AI-HANDOFF.md`, `WORK-QUEUE.md`) updated: no PR is open, and the earlier draft table is kept only as history.
- Safety: no release, manual pipeline dispatch, source activation, legal publication, secret or permission change.

## 2026-12-20 23:30 UTC: interactive trade maps (/maps)

- The owner asked for an interactive federal map and world map of Mexico's foreign trade, built from INEGI and the best official foreign-trade sources.
- Sources checked:
  - The INEGI BCMM open-data zip link is dead.
  - RNM microdata are restricted to INEGI's secure enclave.
  - `api.datamexico.org` returns 502. The Secretaría de Economía now serves the same DataMéxico cubes at `www.economia.gob.mx/apidatamexico/tesseract/`.
  - Used: `inegi_foreign_trade_country` (BCMM by country), `inegi_foreign_trade_state` (ETEF), `economy_foreign_trade_nat` and `economy_foreign_trade_ent` (customs records by chapter), and World Bank `TX/TM.VAL.MRCH.CD.WT`.
- Checks on the built data:
  - Partner sums are 99.96 % of the national totals.
  - 2025 totals match INEGI: exports 664,719.5 M and imports 663,969.1 M USD.
  - The ETEF quarters match the existing `state-exports.json`.
- These are statistical series for context, not regulatory sources. Nothing was added to the source registry and no publication pipeline consumes them.
- Verification on the local build:
  - axe (WCAG 2.1 AA and best practice): clean on the federal and world views, desktop and mobile, light and dark.
  - Node tests: 159/159.
  - Playwright chromium: 140 passed. The 4 known local Ctrl+K failures pass in CI.
  - pytest: see the PR.
- Also fixed: the static sync left superseded chunks behind for lazy pages missing from its name list. It now matches any Vite-hashed chunk.
- Safety: no release, pipeline dispatch, source activation, legal publication, secret or permission change.

## 2026-12-20 23:55 UTC: IMMEX 4.0 status in the wiki

- The owner reported two things: IMMEX 4.0 (quarterly evaluations, about 30 more activities) was not in the DOF as of 2026-12-11, and summaries disagree on the temporary Regla 8.ª deadline (13 or 15 days).
- Checked SNICE's official DOF history (fetched 2026-12-20, entries up to 2026-12-15):
  - no IMMEX 4.0 or Regla 8.ª instrument;
  - no foreign-trade publication on 2026-12-03;
  - last change to the Economía rules Acuerdo on 2026-11-24;
  - last Anexo 22 change in the Tercera RMRGCE of 2026-11-23.
- `dof.gob.mx` and `www.sat.gob.mx` are blocked in this environment, so the DOF note and the compiled Anexo 22 PDF were not read. The page makes no claim about Anexo 22.
- `/wiki#immex` now labels IMMEX 4.0 as an unpublished proposal. It drops the half-yearly evaluation stated as settled and fixes no Regla 8.ª deadline. A Playwright assertion pins the status note.
- No legal fact was encoded and nothing was published as law. This is editorial context only.

## 2026-12-21 00:20 UTC: bounded downloads in the trade-maps builder

- Codex review on PR #444 (P1): `scripts/build_trade_maps.py` parsed DataMéxico and World Bank replies without a size limit.
- `fetch_json` now reads at most 64 MiB and stops with `ResponseTooLarge` instead of retrying. The largest reply today is under 10 MiB.
- `tests/test_build_trade_maps_script.py` covers the cap, the no-retry path and the HTTPS check.
- Safety: no network call in tests; no data, release or source change.

## 2026-12-20 23:30 UTC: Source Registry v2 malformed types and schema parity

- Base `main` `09c8cf58ba1fc5311bc2390674337c706e784040`; branch `claude/code-run-hm2y7y`. Open work PRs before this slice: #443 (draft) and #444.
- Work item: P1 "explicit negative tests for malformed nested JSON types and complete JSON Schema/validator parity".
- Characterized first: 33 malformed-value cases against `scripts/validate_source_registry_v2.py`. Nothing crashed, but the validator accepted seven values the schema rejects: `cadence.max_age_days: null`, repeated `media_types`, a fallback ID without the `src.` prefix (only reported later as an unknown source), and dates or timestamps outside RFC 3339 that Python's `fromisoformat` takes (`2026-12-19` or `2026-12-19T12:00:00` as `generated_at`, `20261219`, `2026-W51-6`).
- Fix: RFC 3339 shape check before parsing; explicit null `max_age_days` fails; duplicate `media_types` fail; fallback IDs must start with `src.`. Valid RFC 3339 variants (lowercase `t`, fractional seconds, numeric offset) still pass.
- Parity: no JSON Schema engine is a dependency, so the tests compare the schema with the validator's tables (required fields, closed objects, every enum, ID patterns, `uniqueItems` arrays). A schema edit not mirrored in the validator now fails the suite.
- Evidence: `python3 -m pytest -q tests/test_source_registry_v2.py` -> 72 passed (9 before). With the old validator the new tests give 8 failed, 64 passed. `ruff check src tests scripts` -> all checks passed. The full suite was not run locally because the package's dependencies are not installed in this environment; CI runs it on the PR.
- Not changed: the operational `source_registry.json`, runtime wiring, workflows, dependencies.
- Safety: no release, deployment, source activation, legal publication, secret or permission change.
- Next action: official source fixtures and the compatibility adapter (P1), with source evidence.

## 2026-12-21 01:15 UTC: #444 merged; number formatting per language

- PR #444 squash-merged as `012a339` after the owner's explicit approval, with CI green, Codex clean and no open threads. Production serves the new bundle: `/maps` renders 33 map shapes with no console errors, and `/wiki#immex` shows the status note (Chromium check, 2026-12-21).
- Normalization pass on the frontend text: product name, TIGIE, LIGIE and NICO are already used consistently. Fixed: the trade-analytics ranking always printed USD in Spanish style, percentages kept the Spanish space before % in English, and one caption said "mdd" instead of "millones de dólares".
- Not checked against the official source: SAT and DOF are blocked here; ANAM refuses automated access.

## 2026-12-21 01:45 UTC: /maps links keep every setting; CSV download

- Production check of `/maps` (Chromium, desktop and iPhone 13):
  - clicking, hovering, the keyboard and direct links work;
  - there is no horizontal overflow on mobile and no console error.
- Gap found: only the tab and the selection were in the URL. A shared link lost the layer, measure, period, region and flows.
- Following Our World in Data and Datawrapper:
  - every control is now in the query string, and defaults are left out;
  - each table gets an RFC 4180 CSV download, with a UTF-8 BOM, raw millions of USD and ISO/INEGI codes.
- Legend thresholds read "10 millones", not "10.0 millones". English percentages drop the Spanish space.
- Spot check against the source: Jalisco ETEF 2025-T2 10,219.3 and 2026-T2 23,585.1 million USD. These match DataMéxico's `inegi_foreign_trade_state` cube, fetched 2026-12-21.

## 2026-12-21 02:30 UTC: weekly freshness check for the /maps data

- `scripts/build_trade_maps.py --check` downloads the series and compares the latest period of each one with the committed files. It writes nothing and exits 1 when a source is newer.
- `.github/workflows/trade-maps-freshness.yml` runs it every Monday at 14:41 UTC, with read-only permissions and actions pinned by SHA. It is registered in the automation watchdog and in the `/trust` feed.
- Live run on 2026-12-21: every series matches what is published. INEGI partners 2025 and YTD through 2026-07; ETEF 2026-T2; customs records 2025; World Bank 2025.
- Not automated: opening the refresh PR, which would need write permission (owner decision).

## 2026-12-21 05:00 UTC: source registry consumer map

- PR #446 merged as `b488b61` with Juca's explicit approval. Production checked: Vercel deploy and every check on main green; `/maps` renders 33 paths with 0 browser errors; `/trust` lists the new job; a manual run of `trade-maps-freshness.yml` (50728962410) passed.
- P0 item closed: `docs/platform/source-registry-consumers.md` lists every reader of `source_registry.json`, and a test keeps it in step.
- Fixed: `scripts/monitor_sources.py` parsed the raw JSON and trusted each URL's own host, bypassing the loader's HTTPS and allowlist checks. It now uses `load_source_registry()`; the monitored URLs are unchanged.

## 2026-12-21 08:00 UTC: source monitor once a day

- Branch `j/intelligent-gates-zzooj5`, PR #450, base `a94bfe9`, head `ed3bd3f` (the code change; later commits on the PR touch only these notes).
- PR #447 merged as `a94bfe9` with Juca's explicit approval; production checked (Vercel deploy and every check on main green, `/maps` and `/trust` with 0 browser errors, manual `source-monitor.yml` run 50741951914 green on the new code).
- Juca asked for the source monitor to run once a day. Schedule `17 13 * * *` (07:17 Mexico City); every run is now a full scan, since the full-scan interval is 6 hours. Stale threshold 12 h → 48 h in the watchdog and `/trust`, like the other daily jobs.
- Also added the missing `trade-maps-freshness.yml` row to the watchdog table in `docs/operations/public-service-observability.md`.
- Evidence: `pytest tests/automation tests/test_workflow_hardening.py` 146 passed; `node --test tests/e2e/frontend-automation-feed.test.mjs` 9 passed; Playwright `automation-panels.spec.mjs` 4 passed; the static bundle rebuilds with no diff.
- Unresolved risks: a failed DOF day is retried once a day instead of every run; GitHub may still run the schedule late.
- Next action: after merge, confirm the first daily run at 13:17 UTC passes.

## 2026-12-21 09:40 UTC: test coverage of the critical boundaries

- PR #450 merged by the owner as `3972595`; production checked (`/trust` lists the monitor as daily and passing; `/maps` 0 errors; every check on main green).
- Branch `j/intelligent-gates-zzooj5`, base `3972595`, head `cbb017a` (tests; the commits after it touch only notes).
- P0 item closed: `docs/platform/test-coverage-boundaries.md`. Full suite with `--cov-branch`: 1782 passed, 89.94% before; 1813 passed, 90.32% after.
- Gaps closed: `sources/registry.py` 93.6% → 100% (HTTPS and allowlist rejections), `pipeline/build.py` 85.9% → 89.0% (publishable gate), `release/package.py` 80.5% → 87.0% (21 manifest, artifact and SHA256SUMS checks).
- Unresolved risks: bundle and consumer certification rejection paths still untested; one unreachable check in `release/package.py`.
- Next action: confirm the first daily source-monitor run; then negative tests for `certification/bundle.py`.

## 2026-12-21 13:45 UTC: source-archive certification checks

- PR #451 merged as `274a0ab` with the owner's explicit approval. Main: Vercel production deploy and all 8 checks green; `/maps` renders 33 paths; `/trust` lists the source monitor as daily and passing. The browser check logged 403 "rate limit exceeded" from the anonymous GitHub API (60 requests/hour per IP, spent by this session's checks); the page shows those jobs as "No disponible", as designed.
- Branch `j/intelligent-gates-zzooj5`, base `274a0ab`, head `b7405f2`.
- `tests/certification/test_source_archive_gates.py`: 14 cases, each one defect in the official-sources archive. `pytest tests/certification`: 89 passed; `certification/bundle.py` 86.0% from those tests alone (83.1% before on the full suite).
- First daily `source-monitor.yml` run (13:17 UTC) not started by 13:33 UTC; to be confirmed.
- Next action: DuckDB and CSV/JSON mismatch paths in `certification/bundle.py`.

## 2026-12-21 14:05 UTC: consumer certification checks

- PR #455, branch `j/intelligent-gates-zzooj5`, base `274a0ab`, head `f05ac3a` (tests; the commit after it touches only notes).
- `tests/certification/test_consumer_gates.py`: 15 cases, one per `certify_duckdb` rejection that had no test. `certification/consumer.py` 81.3% → 98.0%; the remaining line 76 is unreachable.
- Codex review on `721c858` failed: the reviewer reported its usage limit. CodeRabbit skips this repository (under 10 stars). No automated review exists for PR #455.
- Next action: DuckDB and CSV/JSON mismatch paths in `certification/bundle.py`.

## 2026-12-21 14:50 UTC: download certification checks; skipped schedules

- PR #455, base `274a0ab`, head `7bca888` (tests; the commit after it touches only notes).
- `tests/certification/test_download_gates.py`: 16 cases. `certification/bundle.py` 86.0% → 92% from the certification tests alone; 120 certification tests pass. Two checks are unreachable and documented.
- The first daily `source-monitor.yml` run (13:17 UTC) had not started at 14:30 UTC. GitHub skipped most scheduled runs in the repository after 07:10 UTC; no code change can fix that.
- Official data pipeline run 50740295842 (06:06) failed closed with `source_network`: SNICE read timeout. Data alert #449 is open; SNICE also timed out from this session at 14:31 UTC.
- Next action: recheck the schedules and SNICE at 16:33 UTC; then the amendment-provenance branches in `certification/bundle.py`.

## 2026-12-21 16:45 UTC: amendment-provenance certification checks

- PR #455 merged as `9990ff2` with the owner's explicit approval. Production: Vercel deploy and every check on main green; `/maps` 33 paths, 0 browser errors; `/trust` source monitor daily and passing.
- Branch `j/intelligent-gates-zzooj5`, base `9990ff2`, head `e4587b3`. Five cases for the amendment-provenance checks; `certification/bundle.py` 92% → 95%; 125 certification tests pass.
- Schedules: today's `source-monitor.yml` run and the watchdog after 10:41 UTC still had not run at 16:33 UTC. The official data pipeline recovered at 14:39 UTC (run 50824476551); the NOM canary after it failed on a SNICE timeout.
- Next action: confirm the source monitor runs on schedule, or run it manually with the owner's go-ahead.

## 2026-12-21 18:20 UTC: incomplete DOF discovery on /trust

- PR #456 merged as `448a871` with the owner's explicit approval; production checked.
- Manual `source-monitor.yml` run 50859885491 (owner's go-ahead): success, 0 DOF candidates, 17 untitled notes without index-heading evidence (warning only).
- Branch `j/intelligent-gates-zzooj5`, base `448a871`, head `b4a1acb`. `/trust` shows the source monitor as Incompleto when its green run carries the `DOF discovery is …` warning; unreadable warnings show as unavailable.
- Evidence: feed unit tests 13 passed; Playwright automation panels 5 passed; automation and workflow tests 147 passed; bundle rebuild has no diff.
- Next action: owner decision on reusing the pipeline's index evidence in the monitor.

## 2026-12-21 19:05 UTC: source monitor uses DOF index evidence

- PR #457 merged as `e10255d` with the owner's explicit approval; production checked (`/trust` shows the monitor as incomplete for the 07:10 UTC run).
- Branch `j/intelligent-gates-zzooj5`, base `e10255d`, head `c160216`. The monitor verifies untitled SIDOF notes with `fetch_index_headings`; index failures are named, not retried.
- Evidence: related tests 174 passed; ruff and mypy clean. Live check pending (`dof.gob.mx` blocked here).
- Next action: confirm on the next monitor run on main.

## 2026-12-21 23:30 UTC: next-stage plan, PR 1 (SIAVI note)

- PR #458 merged as `f5ecd97`; manual monitor run 50881273828 resolved untitled notes with index evidence.
- NotebookLM plan compared with code; version mismatch not reproduced; seven-PR order approved by the owner.
- Branch `j/intelligent-gates-zzooj5`, base `f5ecd97`, head `e7bce54`: `/learn` notes SIAVI is historical since February 2022 (SNICE notice checked live).
- Evidence: Playwright Learn test passed; route-page unit tests 4 passed; public site tests 36 passed.
- Next action: owner's yes for PR 1.

## 2026-12-21 23:50 UTC: PR 2, Ley Aduanera articles on /moa

- PR #461 merged as `e61dbff` with the owner's explicit approval.
- Branch `j/intelligent-gates-zzooj5`, base `e61dbff`, head `9053ff4`: `/moa` links seven Ley Aduanera articles with checked summaries, plus VUCEM.
- Evidence: Playwright explorer spec 83 passed; summaries checked against a hash-verified copy of the official text.
- Next action: owner's yes for PR 2.

## 2026-12-22 00:00 UTC: PR 3, legal basis per line on /trade

- PR #462 merged as `1ae60e9` under the owner's Allow card for PRs 2 to 7.
- Branch `j/intelligent-gates-zzooj5`, base `1ae60e9`: each `/trade` line cites its legal basis; notes on prevalidation, LA 86-A and LA 90 carry no amounts.
- Evidence: Playwright trade-desk, trade-tools, cross-browser and explorer specs 124 passed.
- Next action: merge on green CI.

## 2026-12-22 00:15 UTC: PR 4, SCIAN class on the record page

- PR #463 merged as `0928758` on green CI.
- Branch `j/intelligent-gates-zzooj5`, base `0928758`: record pages show INEGI's SCIAN 2023 class from the packaged crosswalk.
- Evidence: Playwright full e2e 144 passed locally before rebase; node unit tests 164 passed.
- Next action: merge on green CI.

## 2026-12-22 00:40 UTC: PR 5, trade by SCIAN class

- PR #464 merged as `c94d086` on green CI.
- Branch `j/intelligent-gates-zzooj5`, base `c94d086`, head `047c1b4`: `/trade-analytics` ranks 2025 trade by SCIAN class with stated coverage.
- Evidence: `tests/test_scian_trade.py` 2 passed; Playwright `scian-trade.spec.mjs` and `explorer.spec.mjs` 84 passed; node unit tests 164 passed; ruff and mypy clean.
- Next action: merge on green CI.

## 2026-12-22 01:00 UTC: SCIAN trade freshness check

- PR #466 merged as `409cccd` on green CI.
- Branch `j/intelligent-gates-zzooj5`, base `409cccd`, head `e35770c`: weekly freshness job also checks the SCIAN trade year.
- Evidence: live check exit 0; 152 tests passed.
- Next action: merge on green CI; owner decision on PR 6.

## 2026-12-22 01:30 UTC: PR 7 (reduced) and a record-page timing fix

- PR #467 merged as `3221cd1` on green CI.
- Branch `j/intelligent-gates-zzooj5`, base `3221cd1`, head `5279afd`: LA 47, 48, 49 bis on /moa; SNICE treaty link; SCIAN loading hint no longer a second status region.
- Evidence: `explorer.spec.mjs` + `scian-trade.spec.mjs` 85 passed three runs in a row (before the fix: 2 failed); node unit tests 164 passed; public-site contracts 22 passed.
- Next action: merge on green CI; PR 6 waits for the owner.

## 2026-12-22 00:45 UTC: PR 6 declined; seven-PR plan closed

- PR #468 merged as `af08df0`; production verified.
- PR 6 (duckdb-wasm) not built, per the owner's choice between CDN and not doing it: `/data` already answers in the browser.
- Next action: TLC matrix and Anexo 6 only when verified sources are reachable.

## 2026-12-24 05:30 UTC: legal shadow coverage workflow

- Branch `j/intelligent-gates-zzooj5`, base `ad88846`, head `eb5e811`: daily read-only shadow certification of DOF discovery coverage.
- Evidence: workflow hardening and automation tests 149 passed; empty-batch rehearsal offline exit 0 with `publishable: false`. Live run pending (SIDOF blocked here).
- Next action: owner's yes to dispatch or merge.

## 2026-12-24 05:55 UTC: legal shadow coverage verified live on the branch

- Owner said "Probarlo". Runs on branch `j/intelligent-gates-zzooj5`: `51517550196` failure (watched days outside the window), `51517898774` success after aligning the watcher to the window: coverage matches, 0 candidates, 49 index headings, `publishable: false`.
- Next action: owner's yes to merge #473.


## 2026-12-29 01:10 UTC: API extra CI boundary correction

- Main baseline: `94ff5c36c41c2e272553b2d2879cf6448aa8b0a1`. Existing PR #549 branch: `fix/fastapi-como-extra`, original head `e6dc34b8caf89c0c584208391723cc2ee2a04c43`.
- Reviewed PR #549's dependency split. On original head, required `test` passed (including Ruff, mypy, pytest, wheel/sdist certification and tracked-file check); `api-runtime` passed; `official-sources` passed. CI run: `52420932299`.
- Found two real CI regressions: `browser-smoke` job `162156405936` and `cross-browser` job `162156406293` installed `-e .` but launch an ASGI server; both stopped before Playwright with `No module named uvicorn` after FastAPI moved to the optional extra.
- Corrected both browser jobs to install `-e ".[api]"`; left consumer-only `official-sources` on the base install and retained the required job name `test`.
- Corrective commit: `7ae97c41082857f5867e42331372bfdf4b26eb62` (CI workflow, work queue, portable handoff). Branch update used an expected-head check against `e6dc34b8caf89c0c584208391723cc2ee2a04c43`; no force update.
- Verification after correction: pending a fresh Actions run on the new head. No local checkout or local tests were available in this session. Do not call the corrected branch green until the run completes.
- Follow-up risks: PR #549 changes `uv.lock` revision 5 to 3; validate with the repository's intended uv version using `uv lock --check` and `uv sync --locked`. Add a base-only MCP initialize/tools-list smoke test if it can be done deterministically without network access.
- Safety: no new PR created, no merge, no main-branch write, no deployment, no PyPI release, no production setting change.
- Next: inspect fresh CI on the corrected head; resolve any failures before considering the dependency boundary complete.


## 2026-12-29 18:30 UTC: optional local PDF OCR integration validation

- Base `main`: `af459df431acad37726e9e04ed13b965e7dce6b6`; existing draft PR #557, branch `feat/optional-pdf-ocr-fallback-20261229`.
- CI on prior head `b4b8feecf0cb322706a9b7e537c3db18368645fc`: `test`, `api-runtime`, `browser-smoke`, and `cross-browser` succeeded; `official-sources` failed because all eight documented SNICE URLs returned HTTP 502 after bounded retries. The same source-probe failure occurred on #556. No source check was weakened.
- Added `tests/parsers/test_pdf_ocr_integration.py`: creates a synthetic image-only PDF locally from inline SVG, verifies native text is absent, then exercises real `PyMuPDF -> Tesseract` extraction and checks recognized text. No official document, user data, network request, cloud API, or paid OCR provider is used.
- Added isolated `ocr-integration` CI job installing Tesseract and Spanish/English language packs, then running only the real integration test. This is a validation-only job; it does not wire OCR into scheduled or production workflows.
- Updated OCR architecture documentation and queue/handoff. Next action: verify CI on the new head and record measured runtime; then review the OCR module for any remaining edge cases. No merge, package release, dataset publication, or deployment.


## 2026-12-29 18:32 UTC: real OCR test failure analysis and official-page fixture

- CI run `52585969398` installed Tesseract and executed the new integration path. PyMuPDF/Tesseract successfully recognized `ARANCEL OCR TEST`; the test's additional `2026` assertion failed because the synthetic SVG text exceeded the image width. This was a fixture-layout defect, not an OCR runtime failure.
- Corrected the synthetic fixture to place the year on a separate line within the image bounds.
- Added a second integration case that rasterizes page 2 of the existing official `LIGIE_2022_tarifa16_13oct26.pdf` fixture and checks OCR recognition of fraction `9803.00.01`. The original PDF fixture is read-only; no network or official-source download is used.
- CI for the corrected head is pending. The prior run's other jobs were still running when inspected; its OCR integration job failed only on the over-wide fixture assertion. SNICE URL checks remain a separate external 502 failure.
- Next action: inspect the new CI run, especially both OCR assertions and measured job duration. This still does not establish complete OCR extraction, a true independently scanned official original, legal interpretation, or publication permission.


## 2026-12-29 18:38 UTC: full-suite environment isolation for OCR integration

- CI run `52586621212` on head `04c5906d6ed8d5f6834603349547e11276b69442`: Ruff and mypy passed; browser smoke, cross-browser, API runtime and dedicated `ocr-integration` passed. The dedicated OCR job completed both tests (synthetic scan and rasterized official tariff page) in 7.84 seconds of pytest time; job wall time was 49 seconds including environment setup.
- The full required `test` job ran 2,122 passed and 2 skipped, but failed on the two OCR integration tests because the general test runner intentionally does not install Tesseract. This is a test-environment isolation defect: OCR-specific integration belongs only in the dedicated job.
- Added a module-level `skipif(shutil.which("tesseract") is None)` guard. The dedicated job installs Tesseract and therefore still executes both integration cases; the general suite skips them rather than requiring Tesseract globally.
- Official URL probe again received HTTP 502 for all eight SNICE URLs from the GitHub runner. An independent Exa fetch retrieved seven of the eight pages; `hce.mi.fraccion.arancelaria.html` also returned 502 there. This indicates route/source-specific reachability differences, not proof that all SNICE pages are globally unavailable. The URL check remains strict and unchanged.
- Latest correction commit: `88bbf5d47cddb6aa71a40072995208929497487d`. Fresh CI is pending. No merge, publication, release or deployment.
## 2026-12-29 UTC: durable DOF ledger append-only merge primitive

- Verified #555 CI run [#52564336236](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52564336236): all five jobs completed successfully, including Python tests, API runtime, official sources, cross-browser and browser smoke. PR remains draft and unmerged.
- Confirmed `main` remains `af459df431acad37726e9e04ed13b965e7dce6b6`; the latest scheduled official pipeline [#52573226460](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52573226460) passed. Production Vercel deployment is READY on that main commit.
- Opened the next implementation slice on `codex/dof-ledger-append-only-20261229`: `DiscoveryLedger.merge_extension()` plus `scripts.merge_dof_ledger`. It validates both hash chains, requires the incoming snapshot to preserve the durable chain as an exact prefix, supports idempotent replay, rejects truncation/divergence/tampering, and atomically fsyncs the replacement.
- Added tests for valid extension, idempotency, truncation, divergent history, tampered input and same-path rejection. No local test execution is claimed; GitHub Actions CI will provide verification.
- Protection inspection: active `main-production` ruleset protects only the default branch, requires the `test` status and linear history, and disallows deletion/non-fast-forward. No dedicated ledger branch or ruleset exists. Therefore this PR deliberately adds the persistence primitive but does not activate a writer job or grant workflow write permissions. A protected writer path must be provisioned before durable CI persistence is enabled.
- No Neon, new external storage service, main merge, publication, deployment or legal certification.


## 2026-12-29 UTC: #556 verification update

- Test-first specification commit: `cf39d21a51647464cc53828c9846ae258cc173c4`; implementation restored in `1d463c06b44e9b05116162448e7cb135a8da3be8`. The tests are present in the PR, but no failing test execution was observed before implementation; do not describe this as a verified red/green cycle.
- Vercel preview for `1d463c0` is READY. CodeQL run [#52574500590](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52574500590) completed successfully for Python, Actions and JavaScript/TypeScript analyses.
- The repository CI workflow has not run on the current #556 head. The connected browser automation could not dispatch it because its wallet was below zero; no retry was made. This is an execution blocker, not a code failure. The PR body records the status. Do not merge until full CI is run and green.
- PR #556 remains open/draft and mergeable; main remains unchanged.
## 2026-12-29 UTC: blocked instrument disposition in legal shadow

- Refreshed `main` at `af459df431acad37726e9e04ed13b965e7dce6b6`. Main CI #52500233448 passed; scheduled official pipeline #52544535547 passed. The PR #362-365 branches are closed and 156 commits behind; their shadow primitives are already partly represented in main through #429 and #440/#441.
- Opened draft PR #555 from `codex/legal-shadow-blocked-disposition-20261229`, head `43f9df2f207b0065a8597de2256aa146f48e67d0`. It adds a strict `blocked` instrument disposition requiring an empty operation list and a non-empty reason; the report records the block separately and coverage remains false.
- Changed `src/arancel_mx/certification/legal_shadow.py`, `tests/test_rehearse_legal_shadow.py`, and `docs/roadmap/legal-automation-04-certification.md`. Negative cases cover missing reason, operations attached to a blocked note, and reason attached to a non-blocked disposition.
- Vercel preview for the exact head is READY: `https://arancel-e53dssvoz-j-4933.vercel.app`. GitHub Actions has not returned a CI run for the head at this check; no local checkout/test run was available. CI and test status remain unverified, not passed.
- PR #540 remains blocked on frontend asset parity after React Router 7.18.8. The job log shows Vite 8.4.5 build output and the tracked static assets are stale; no assets or production files were changed.
- Safety: no merge, publication, production deploy, legal interpretation, or certification performed.
- Next: obtain a fresh CI run for #555 and inspect its complete results; then continue the next P0 gap only after the current slice is green. Separately regenerate #540 assets from its exact lockfile and rerun all five checks.


## 2026-12-29 UTC: CI feedback and minimal type correction for #555

- CI run [#52563929992](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52563929992) on head `6ad7a6b66819d0da7209e64b175d27579aa0a7a5` ran Ruff successfully and `official-sources` successfully. The `test` job failed at `python -m mypy src/arancel_mx`: `reason` remained inferred as `str | None` at the blocked-reason assignment. The test suite did not complete in that job; other jobs were still running when inspected.
- Minimal correction: capture the validated reason in a `str | None` local inside the `blocked` branch and assign only after the non-empty string check. No behavior or publication boundary changed.
- PR #540 CI details rechecked: `test`, `api-runtime`, `official-sources`, and `cross-browser` succeeded; `browser-smoke` alone failed on generated frontend asset parity.
- Next: wait for the fresh #555 CI on the corrected head; require all five jobs and preview readiness before considering this slice prepared.


## 2026-12-30 UTC: shadow instrument certification artifact and independent verifier

- Base `main`: `39ec83e182591eab19daf979f58acc5b7b297ef3`. Branch `cursor/instrument-certification-shadow-a731`. Issue #415 remains open.
- Added `schemas/instrument-certification-v1.schema.json`, `src/arancel_mx/certification/instrument_certificate.py`, `scripts/verify_instrument_certificate.py`, and `tests/certification/test_instrument_certificate.py`.
- The artifact binds instrument identity, edition/note IDs, official source URLs, source-document hashes, publication/effective dates, tariff scope, parser/schema versions, baseline release identity, and exact proposed operations. The verifier re-reads hash-bound evidence, recomputes identities, and does not trust a builder publication boolean.
- Signature authenticity stays `unverified` or `not_applicable`. HTTPS, hostname and SHA-256 are not treated as proof of DOF signature authenticity.
- Negative tests cover missing evidence, tampered source, stale baseline, incomplete discovery, unresolved candidate, partial instrument, blocked instrument, UNKNOWN operations, claimed signature verification, and a builder `publishable` flag.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2154 passed, 2 skipped, coverage 90.43%; later focused run `tests/certification/test_instrument_certificate.py` reported 19 passed after additional schema/hash negatives. `python -m build` succeeded. `git diff --check` passed.
- Not changed: `.github/workflows/official-data-pipeline.yml`, `legal_certification.status`, publication, Pages, release, or merge. No runtime AI, Neon, or new external service.
- Remaining #415 gaps: signed-edition authenticity/authorization/revocation/signing time; full operation taxonomy; independent reference snapshots; publication gate on `built`/`no_change`/Pages; canary, rollback and explicit release authorization.
- Next: keep the draft PR unmerged; do not close #415.


## 2026-12-30 15:18 UTC: shadow SIDOF signature integrity checks

- Continued draft PR #565 on `cursor/instrument-certification-shadow-a731` from head `14ec0640e14c28b6949e76a9bc410e61405b6b99`. `main` remains `39ec83e182591eab19daf979f58acc5b7b297ef3`. Issue #415 remains open.
- Next #415 criterion after the instrument artifact is signed DOF edition authenticity. This slice adds shadow integrity checks only: detached PKCS#7 digest, whole-document ByteRange, and chain verification against pinned Banxico `0005` and SAT `AC-Sat1190` certificates whose DER SHA-256 values match the issue record.
- Official edition `330185` was downloaded from SIDOF; its SHA-256 is `0e41ca4a9a0aeb4c3dab4f8302537f8940b51f99c61311444b3f1f9456ed0bd2`, matching #415. The fixture is stored at `tests/fixtures/pdf/sidof/330185.pdf`.
- Signature authenticity remains `unverified`. Signer authorization, revocation, and independent signing time are still unknown. HTTPS, hostname and SHA-256 are still not treated as signature proof.
- Negative tests cover unsigned PDFs, tampered official bytes, and operation pages outside the signed edition.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2165 passed, 2 skipped, coverage 90.42%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Remaining #415 gaps: signer authorization, revocation, independent signing time, discovery completeness on the publication path, full operation taxonomy, independent reference snapshots, publication gate, canary/rollback, and explicit release authorization.
- Next: keep draft PR #565 unmerged; do not close #415.


## 2026-12-30 15:57 UTC: shadow discovery completeness for instrument certification

- Continued draft PR #565 on `cursor/instrument-certification-shadow-a731` from head `62686c72f69ee46823bc73c5c6e55f7fb362043b`. `main` remains `39ec83e182591eab19daf979f58acc5b7b297ef3`. Issue #415 remains open. CI on the previous head, including `cross-browser`, succeeded.
- Next #415 criterion after signed-edition integrity is discovery completeness. The shadow instrument verifier now requires the edition catalog pin, the discovery ledger, a verified index for every edition in the window, and SIDOF captures for every date. Untitled notes, unresolved candidates, unavailable indexes, duplicate note IDs, and contradictory receipts fail closed.
- Signature authenticity remains `unverified`. Signer authorization, revocation, and independent signing time are still unknown.
- Negative tests cover a missing index, a duplicate note ID, a contradictory SIDOF/ledger receipt, and a missing SIDOF capture.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2167 passed, 2 skipped, coverage 90.43%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Remaining #415 gaps: signer authorization, revocation, independent signing time, extraction/replay/reconciliation connected in shadow, full operation taxonomy, independent reference snapshots, publication gate, canary/rollback, and explicit release authorization.
- Next: keep draft PR #565 unmerged; do not close #415.


## 2026-12-30 16:46 UTC: shadow extraction, replay, and reconciliation

- Continued draft PR #565 on `cursor/instrument-certification-shadow-a731` from head `cae7674c6dccecb2b29919e9c76aa4e26e0b6380`. `main` remains `39ec83e182591eab19daf979f58acc5b7b297ef3`. Issue #415 remains open. CI on the previous head succeeded.
- Next #415 criterion is connecting extraction to replay and reconciliation in shadow mode. The independent verifier re-extracts IGI/IGE operations from the bound PDF, requires an exact match with the certified batch, replays against a pinned legal baseline, and reconciles the result against an independently prepared reference. A blocked extraction row, a partial batch, or a reference mismatch rejects the whole instrument.
- The match covers the supplied reference scope only. It is not certification of the whole dataset, and it does not authorize publication.
- Signature authenticity remains `unverified`. Signer authorization, revocation, and independent signing time are still unknown.
- Negative tests cover a reference value mismatch and a legal baseline that does not support the certified before-value.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2168 passed, 2 skipped, coverage 90.35%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Remaining #415 gaps: signer authorization, revocation, independent signing time, full operation taxonomy, independent reference snapshots for the whole dataset, publication gate, canary/rollback, and explicit release authorization.
- Next: keep draft PR #565 unmerged; do not close #415.


## 2026-12-30 17:20 UTC: shadow disposition of unsupported operation classes

- Continued draft PR #565 on `cursor/instrument-certification-shadow-a731` from head `4e340360629a3476dc0c32feea22f32f10778259`. CI on that head succeeded, including `cross-browser`. Issue #415 remains open.
- Next #415 criterion is the operation taxonomy. Shadow replay supports `UPDATE_IGI`, `UPDATE_IGE`, `UPDATE_DESCRIPTION`, and `UPDATE_UNIT`. Any other class, including CREATE/DELETE, NICO, temporary or scheduled rates, repeal, corrigendum, and `UNKNOWN`, blocks the whole instrument and names the kind. This is an explicit block, not support for those legal effects.
- Transitory provisions are still not interpreted. Signer authorization, revocation, and independent signing time remain unverified.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2177 passed, 2 skipped, coverage 90.35%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Next: keep draft PR #565 unmerged; do not close #415.


## 2026-12-30 17:55 UTC: shadow NICO reconciliation against pinned snapshots

- Continued draft PR #565 on `cursor/instrument-certification-shadow-a731` from head `9c575a9ad3244527c45ffdfe68dc3ecb5e33b2d8`. CI on that head succeeded, including `cross-browser`. Issue #415 remains open.
- The shadow verifier now requires pinned DuckDB baseline and reference snapshots and reconciles inherited NICO duties for fractions whose IGI or IGE changed. A missing snapshot, hash mismatch, parent mismatch, or unexplained NICO addition or removal blocks the instrument. The check covers the supplied snapshot scope, not the whole dataset.
- Negative tests cover an as-of date before entry into force and a reference snapshot whose NICO duty does not inherit the replayed rate.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2178 passed, 2 skipped, coverage 90.36%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Remaining gaps that cannot be finished in shadow code alone: signer authorization, revocation, independent signing time, extractors and independent annotation for unsupported operation classes and transitory provisions, whole-dataset reference snapshots, the publication gate, production rollback proof, independent legal review, and explicit release authorization.
- Next: keep draft PR #565 unmerged; do not close #415.


## 2026-12-30 18:00 UTC: shadow transitory disposition

- Started from `main` `4934865fcfab2da20af15d5342ad75f2ed367e4e`, the squash of merged PR #565. Branch `cursor/shadow-transitory-disposition-a731`. The owner closed #415 at merge time; this slice does not reopen or close it.
- Production `meta.json` on Vercel and GitHub Pages both serve `data-2026.12.30` with matching manifest and DuckDB SHA-256 values, and `legal_certification.status` remains `not_certified`. The published release target is `39ec83e`, behind current `main`.
- The merged shadow verifier ignored transitory text in the bound PDF. Official fixtures for Tarifa 16 and SIDOF edition 330185 contain `TRANSITORIO`. The verifier now blocks the instrument unless independently supplied effective dates match the artifact, and records `interpretation: unverified`.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2179 passed, 2 skipped, coverage 90.34%.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Next: open a draft PR; do not merge.


## 2026-12-30 18:20 UTC: refresh stale CURRENT-STATUS cut

- Branched from `main` `4934865fcfab2da20af15d5342ad75f2ed367e4e`. After #567 merged, `main` became `8443fef515d94d438a6e6b6fa8d41f9466d1c893`. This branch was updated onto that main.
- `docs/platform/CURRENT-STATUS.md` still named `main` as `52b45d8` and said no PRs were open. The new cut records current `main`, production `data-2026.12.30` hashes, `legal_certification.status = not_certified`, open PRs #564/#560/#540, and that #415 was closed by the owner at the #565 merge without its acceptance boxes being checked.
- Not changed: publication workflow, legal certification status, releases, Pages, or deploy.
- Verification for this documentation change: `git diff --check`. No runtime behavior changed.
- Next: open a draft PR; do not merge.


## 2026-12-30 18:40 UTC: shadow verifier missing-ledger and recovery checks

- Started from `main` `5c63fa76fa26f5310791cbaa338bf0ecc27b468f`, the squash of merged PR #568. Branch `cursor/shadow-verifier-recovery-a731`.
- Production `meta.json` on Vercel and GitHub Pages still serve `data-2026.12.30` with matching hashes, and `legal_certification.status` remains `not_certified`.
- Characterization: a missing reference and a missing NICO snapshot already failed closed. A tampered discovery-ledger hash chain already failed closed. A missing ledger file was reported as incomplete discovery, because `DiscoveryLedger.read()` treats an absent file as an empty chain. The shadow verifier now rejects a missing ledger as missing evidence. Recovery tests restore tampered source bytes and require the same shadow report, with pinned inputs unchanged.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2182 passed, 2 skipped, coverage 90.36%; `python -m build` succeeded; `git diff --check` passed.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Next: open a draft PR; do not merge.


## 2026-12-30 19:10 UTC: shadow no_change NICO inheritance

- Started from `main` `10a5e95e44a46ee966d8f0a888a048f1724396ec`, the squash of merged PR #569. Branch `cursor/shadow-no-change-nico-a731`.
- Characterization: a reviewed `no_change` instrument whose extracted rates already match the pinned baseline failed shadow verification with `reconciliation failed: NICO inheritance differs from the pinned snapshots`, because NICO reconciliation only inspected fractions with duty-changing operations. Empty `tariff_scope` on `no_change` was also accepted by the artifact validator.
- The verifier now requires a non-empty tariff scope unless the instrument is blocked, requires that scope to be covered by the pinned legal baseline and reference, and reconciles NICO inheritance for those scoped fractions even when no duty changed.
- Production now serves `data-2026.12.30.r0001`. Vercel and Pages `meta.json` match the release manifest and DuckDB SHA-256 values. `legal_certification.status` remains `not_certified`.
- Verification: `python -m ruff check src tests scripts` passed; `python -m mypy src/arancel_mx` passed; `python -m pytest -q --cov=arancel_mx --cov-report=term-missing` reported 2184 passed, 2 skipped, coverage 90.37%; `python -m build` succeeded; `git diff --check` passed.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy.
- Next: open a draft PR; do not merge.


## 2026-12-30 20:05 UTC: regenerate frontend assets for react-router-dom 7.18.8

- Started from `main` `b3feb8debc206393a9a0e55d7e71bf7af109522e`, the squash of merged PR #570. Branch `cursor/react-router-assets-a731`.
- Characterization: current `main` assets already match `npm run build:frontend` on Node 22. #540 failed `browser-smoke` because it bumped `react-router-dom` to 7.18.8 without committing the new hashed bundles. #560 also failed that check; its committed hashes do not match a fresh locked build of the catalog branch.
- This slice applies the same `react-router-dom` 7.18.8 lockfile bump on current `main` and regenerates `src/arancel_mx/api/static/site`. The rebuilt hashes match the #540 CI output. No legal data, publication workflow, or production config changed.
- Verification: Node 22 `npm ci` and `npm run build:frontend` left `git status --porcelain -- src/arancel_mx/api/static/site` empty after the regenerated assets were committed. `node --test tests/e2e/frontend-*.test.mjs tests/e2e/set-site-origin.test.mjs` reported 162 passed. Local static serve returned `/assets/index-e6eb83a5a9a9.js`.
- Not changed: official publication workflow, `legal_certification.status`, merge, release, Pages, or deploy. #564 stays open for the owner's signature decision.
- Next: open a draft PR; do not merge.


## 2026-12-31 23:40 UTC: MCP server UTF-8 on Windows and release refresh

- Started from `main` `a21413daa545d778a749b395691bb902ce14f096`, then moved onto `ed73b44` (squash of merged PR #587). Branch `fix/mcp-utf8-and-stale-release`.
- Characterization: on Windows `arancel-mx mcp` read and wrote stdio in cp1252, so answers were invalid UTF-8 and `search` with an accent (`burdéganos`) returned nothing. The server also read `manifest.json` once; after `data-2026.12.31.r0003` replaced `r0002`, `lookup` of a chapter not loaded yet failed with the SHA-256 mismatch until restart. Both reproduced against the public site.
- Change: `mcp_server.main` sets stdin/stdout to UTF-8. `Server` reopens and reverifies the release every 5 minutes, and once at a mismatch. A second mismatch is refused. An outage keeps the last verified release; an unverified new release stops tariff answers.
- Verification: the 7 new tests failed before the change and pass after it. `python -m ruff check src tests scripts` passed; `python -m mypy --platform linux src/arancel_mx` passed; `python -m build` succeeded. The full suite on Windows, on base `a21413d`, reported 2100 passed, 61 failed, 1 skipped, 36 errors. Those failures are outside the MCP code; most come from `os.fchmod`, which that Python lacks. CI on Linux is the reference run and was pending when this entry was written.
- Not changed: dataset, publication workflow, `legal_certification.status`, package version, merge, release, or deploy. The DOF, wiki and `canasta` data in `mcp_sources` are still cached for the whole session.
- Next: owner reviews the draft PR, ideally before tagging `pkg-v0.4.1`.


## 2026-12-31 UTC: a data release only when the data change

- Started from `main` `867f5db`. Branch `fix/release-only-on-data-change`.
- Characterization: the manifests of the 45 releases from `data-2026.12.15.r0002` to `data-2026.12.31.r0003` all record `national_notes` as updated; in 44 it is the only change. The two captured pages of `r0002` and `r0003` differ in whitespace and footer markup and parse to the same 266 notes. `sha256sum -c SHA256SUMS`, as documented, failed on every file because the lines ended in CRLF.
- Change: change detection compares the parsed notes when only the bytes of that page moved. The page SHA-256 is still captured and published. A hash of the build code also triggers a release, because a parser fix used to reach users only through those spurious releases. `SHA256SUMS` now ends lines in LF.
- Audit of the same release against its captured sources: 8,183 fractions equal the SNICE workbook except the two registered description corrections; 11,514 NICO equal the NICO sheet of the newer SNICE workbook; the 43 fractions reported as `unclassified_missing` are exactly the 43 with a prohibited import rate.
- Verification: the official pipeline ran locally against live sources without publishing. The first run built `r0004` with no tariff or NOM row differences and passed `certify_bundle`; the second run, against that manifest, returned `no_change`. `ruff` and `mypy --platform linux` passed. Focused suites: 682 passed, 1 failed (`test_data_update_no_change_is_idempotent`, a Windows path assertion that also fails on `main`).
- Not changed: sources, tariff values, `legal_certification.status`, merge, release or deploy.
- Next: owner review. The first scheduled run after a merge publishes one release, which records the new hashes.

## 2026-12-31 UTC: NOM-251-SE-2025 from the DOF of 30 December

- Started from `main` `867f5db`. Branch `data/nom-251-anexo-2-4-1`.
- Characterization: DOF note 5809925 amends numerals 1 and 5 of Annex 2.4.1. Alert #566 was closed, but `data-2026.12.31.r0003` has no NOM-251 row. Of the nine agreements amending those rules between 2026-04-02 and 2026-12-30, it is the only one that touches Annex 2.4.1 and is not reflected.
- Change: 13 fractions of numeral 1 enter `dof_amendments.json`, effective 2026-12-31. Rows were read from the SIDOF document with SHA-256 `57a5800b184d60050287865f326272a42c3803de2bbf50ac403ce4d2d3798642`; pages 865-867 come from the signed edition 331815. The four cement fractions of numeral 5 stay out: their application depends on a notice from the Secretaría that has not been reviewed.
- Verification: the official pipeline ran locally against live sources without publishing. It added exactly those 13 rows (3,305 to 3,318), removed none, changed no tariff row, and passed `certify_bundle`. Focused suites: 193 passed.
- Not changed: merge, release, deploy or `legal_certification.status`.
- Next: independent review of the 13 rows against the DOF, then reopen or annotate #566.

## 2027-01-01 UTC: corrections to a registered DOF amendment

- After merging `main` `57af74b`, editing the rows of a note already in `dof_amendments.json` could leave every source hash and row count unchanged, so no release would carry the correction. `change_detection.amendments_sha256` now triggers one.
- Verification on Windows: the pipeline, release, docs, certification, sources and automation suites fail on exactly the same 74 tests as `main` (mostly `os.fchmod`, absent on Windows); 641 passed.
