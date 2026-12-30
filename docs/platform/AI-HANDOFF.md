# arancel-mx: portable AI handoff

**Last refreshed:** 2026-12-30 UTC  
**Repository:** https://github.com/jccontrerasg08-cpu/arancel-mx  
**Default branch:** `main`  
**Purpose:** enable any future AI agent or developer to continue safely without relying on a previous chat.

## Current continuation state — 2026-12-30

- Verified `main`: `39ec83e182591eab19daf979f58acc5b7b297ef3`.
- PRs #549 (base/API dependency split), #556 (append-only ledger merge primitive), #557 (optional local OCR), and #563 (legal review prefill) are closed as merged. Do not treat the older 2026-12-29 queue entries below as current.
- PR #564 remains open and draft, head `96406cb3bd33fbef6a9b878271ed335ea0f13174`. CI run [52707800021](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52707800021) completed successfully: all six jobs passed, including the main test job, API runtime, official sources, browser smoke, cross-browser and OCR integration. No review approvals were recorded when checked. CI success does not authorize merge or establish legal certification.
- PR #560 remains open and draft. Its head `1444f5b418d4ffb7ccbffffd2b951bcb6c539f32` is five commits behind current main. It expands the DOF measures catalogue from 30 to 103 notes and remains explicitly `certified: false`. Structural checks found 103 unique note IDs, 7,370 fraction keys, complete reverse-index agreement, valid eight-digit fractions, DOF URLs and SHA-256 fingerprints; these checks do not establish legal interpretation or current applicability. Its latest observed CI run [52622469412](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52622469412) ended `action_required` with no jobs available to inspect, so it is not a passing validation. Rebase/rebuild and full CI are required before review.
- PR #540 remains open. Its head `8cd621a886139e7659f50be098c84440125cddfe` is five commits behind main and changes only the React Router dependency lock. CI run [52500637254](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52500637254) failed in `browser-smoke` at `Verify published frontend assets match the locked build`; the build generated a different set of hashed JS assets and changed static HTML, so Chromium/contract/browser tests were skipped. Reproduce the locked build, commit the exact intended generated assets, then rerun CI; never weaken the gate.
- The latest scheduled official data pipeline run checked here, [52699648559](https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52699648559), failed during DOF discovery (HTTP 504 / index-read failures). The `publish` and `pages` jobs were skipped, preserving the last known-good release. Do not interpret this as `no_change`.
- DOF discovery persistence is partially integrated: the production pipeline restores the newest retained, non-expired ledger artifact from a same-repository `main` run, validates the hash chain, and uploads a new checkpoint with 90-day retention. The local JSONL ledger and merge primitive also use locking, atomic replacement and fsync. This is not permanent archival storage or proof of complete legal discovery.
- The national Source Registry v2 remains an isolated schema/validator contract with synthetic fixtures only. It is not wired into the runtime and has no verified official-source catalogue.
- Legal publication remains shadow-only and blocked. No CI pass, checksum, DOF discovery ledger, OCR result or source catalogue is a legal certification.
- A focused semantic audit of PR #560 found parser risks requiring correction before integration: note 5791119 uses “originarias del Reino de Tailandia” but its origin is blank; note 5780168 contains two distinct investigation-origin clauses that the current regex collapses into one misleading origin string; note 5608676 lists many RGCE annexes but is labelled specifically as an Annex 10 sector-register change; note 5785818 amends both TIGIE and PROSEC but receives only the PROSEC kind due first-match classification. Structural index checks pass, but these semantic defects mean the dataset is not ready for legal interpretation or certification.
- This reconciliation was read-only: no main-branch commit, merge, release, production deployment, source activation or new PR was performed.

## 1. Mission and product boundary

Build a public, open, versioned, traceable, temporal, reproducible platform for Mexican foreign-trade legislation and data, using the functional breadth of legislation.gov.uk as inspiration while respecting Mexican legal sources and institutions.

The current product is a working LIGIE/NICO tariff-data package and static/API distribution surface. It is not yet a nationwide legal corpus or a complete customs-compliance decision engine. The national platform is an incremental target, not a current coverage claim.

Target domains include:
- DOF publications, laws, decrees, regulations, agreements, resolutions, amendments, corrections, transitories and repeal/abrogation events.
- LIGIE/TIGIE, tariff fractions, NICO, national notes, correlations, rates, quotas and tariff-rate quotas.
- RRNA, NOMs, permits, notices, quotas, trade remedies and sector-specific measures.
- Treaties, origin rules, preferences and origin evidence metadata.
- Customs law, RGCE and annexes, customs procedures and public VUCEM procedure metadata.
- IMMEX, PROSEC, Drawback and other trade programs.
- INEGI/Banxico trade statistics, kept separate from normative/legal data.
- Stable identifiers, historical and as-of queries, feeds, bulk exports, APIs and public instrument pages.

## 2. Repository baseline snapshot (2026-12-19)

This section is a dated snapshot, not the live state. Read `WORK-QUEUE.md` and the end of `automation-log.md`, then refresh main, PRs and CI yourself. Since the snapshot: PR #434 (frontend audit fixes, CSP, WCAG AA) was merged on 2026-12-20 as `f61c148`. Every PR listed below as open or draft was merged on 2026-12-20 (#429 `74692d6`, #431 `7d5e1fd`, #432 `fc269a3`, #433 `b6a58a0`), followed by the draft backlog and #439-#441; `CURRENT-STATUS.md` and `WORK-QUEUE.md` carry the current table. The bullets below are kept as the historical record of that snapshot.

Repository metadata checked on 2026-12-19:
- Public repository; default branch `main`.
- Main SHA observed: `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- PR #431 is open, draft, mergeable, base `main`, head `codex/mexico-trade-law-platform-clean`, SHA `968befee6a2822683d75573afcc69d9099573078`. It adds 12 platform design documents (1,694 additions, no deletions); documentation only. Vercel was reported pending at that head. Do not claim CI passed.
- PR #429 is open, draft, mergeable, base `main`, head `codex/legal-certification-integration-rebased`, SHA `66a515096e17e1702bd059051c52763ec79c2ef5`. It is shadow-only legal replay/reconciliation/extraction work; no legal publication or production dataset promotion.
- PR #432 (portable handoff) is open, draft, base `main`, current observed head `2308457520aaa8635d53372009a1a68f886811c3`. It adds four documentation/instruction files.
- PR #433 (Source Registry v2 contract) is open, draft, base `main`, current observed head `ccd73e78e1341c122c4763add63016795f1bb92b`. It adds schema, stdlib validator, synthetic tests and docs only; no local test execution or CI pass is claimed.
- Main remains `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`; all PRs remain unmerged at this snapshot.
- These values are a dated snapshot, not permanent truth. Refresh before every action.

### Existing operational source registry
- Runtime registry: `src/arancel_mx/sources/source_registry.json`.
- Loader/classifier: `src/arancel_mx/sources/registry.py`.
- Characterization tests: `tests/sources/test_registry.py`.
- The current registry is versioned and specialized for the existing tariff pipeline (LIGIE, NICO, notes, NOM annex and analytical indicators). It is not a national source registry. Do not widen its meaning or activate new connectors as part of a schema-only change.
- Current loader validates HTTPS and allowlisted hosts, media types, family patterns, source roles, and explicit direct documents. Preserve behavior unless a separately tested migration is approved.

## 3. Architecture principles

1. Official source and role first: DOF is the legal publication authority; complementary sources may provide discovery, structured operational datasets, statistics or consolidated editorial text, each with an explicit role.
2. Capture original bytes and metadata before parsing. Preserve URL, retrieval/final URL, timestamps, HTTP status, MIME, size, hash and source locator.
3. Immutable, content-addressed evidence and append-only event ledger.
4. Separate instrument, publication, version, provision, legal operation, tariff line, measure, procedure, program and statistical series.
5. Bitemporal model: legal valid time and system observation/knowledge time are distinct. Use half-open effective intervals `[from, to)`; unknown dates remain unknown.
6. Legal effects are typed and evidence-bound. Unsupported or ambiguous operations are quarantined and block affected projections.
7. Every derived record traces to source, capture, original hash, locator, parser/schema version, review and coverage state.
8. API and UI are projections of verified versioned artifacts, not independent sources of truth.
9. Preserve last known-good release during source outage.
10. Keep infrastructure static-first and low-cost until volume or reliability measurements justify more.

## 4. Legal publication safety boundary

Legal publication automation remains disabled until every requirement is met:
- defined and approved baseline and collection universe;
- durable source discovery and capture evidence;
- instrument-atomic inventory and complete extraction, including tables, annexes, NICO, transitories, corrigenda, temporary rates and all relevant operation classes;
- independent authenticated legal review with reviewer attribution;
- independent replay from pinned inputs in a clean environment;
- semantic reconciliation against independently supplied projections;
- cryptographically/provenance-bound certificate for inputs, code, rules, review and outputs;
- universal fail-closed gates for `built`, `no_change`, Pages, API, release and promotion;
- negative/failure-injection tests, canary, rollback and recovery;
- explicit production authorization.

A checksum proves byte integrity, not legal completeness or correctness. An index listing proves discovery metadata, not full-text extraction or legal effect. Never change the live legal dataset based only on an index or a secondary source.

## 5. How to resume work

1. Read root `AGENTS.md`.
2. Read `docs/platform/README.md`, `WORK-QUEUE.md`, `implementation-gap-analysis.md`, and the relevant design chapter.
3. Query live repository state and open PRs. Refresh base SHA and check for concurrent changes.
4. Review the most recent entries in `automation-log.md`.
5. Select one unblocked queue item and record acceptance criteria before editing.
6. Use a dedicated branch from current `main`. Keep the change small and draft.
7. Run repository tests following `CONTRIBUTING.md` and CI. Record commands, exit status and exact scope.
8. Update this handoff and the queue with current evidence. Append, never rewrite, the automation log.
9. Open/update a draft PR; do not merge or deploy.

## 6. Prioritized delivery plan

- P0: inventory producers/consumers, workflows, endpoints, datasets and tests; characterize current LIGIE/NICO behavior.
- P1: separate national Source Registry v2 schema/catalog from operational tariff registry; initial schema, offline validator, synthetic tests and contract docs are in draft PR #433. Remaining: schema/validator parity tests, verified source inventory, migration adapter and no connector activation.
- P2: durable original-source capture, append-only ledger, hashes and offline replay.
- P3: bounded DOF corpus: instrument, publication, version, provisions, transitories and locators.
- P4: typed legal effects and bitemporal graph.
- P5: one RRNA/NOM collection vertical slice with measurable universe and evidence.
- P6: treaty/origin and quota vertical slices.
- P7: programs and public procedure metadata.
- P8: API, search, feeds, bulk and instrument/provision pages.
- P9: INEGI/Banxico statistics with methodology and revision metadata.
- P10: complete certification and universal publication gate.
- P11: collection-by-collection national expansion.

See `WORK-QUEUE.md` for the active next task and acceptance criteria.

## 7. Scheduling and autonomy

GitHub Actions schedules currently serve repository data/build/monitoring workflows. They do not automatically provide an autonomous coding agent. ChatGPT/Dot scheduled tasks are an external orchestrator and may be constrained by account plan, environment attachment and available tools. The existing task “Operación de arancel-mx” is enabled with an hourly schedule and still has its older prompt; an attempt to update its prompt was rejected with `automation_schedule_not_available` because this plan allows only once/daily/weekly/monthly/yearly frequencies. Do not claim the new protocol is active in that task. Never claim an hourly coding loop is active unless its task configuration and run history are verified. If hourly scheduling is unavailable, document the limitation and use the closest supported cadence; do not silently claim equivalence.

## 8. Official and technical reference starting points

- DOF: https://www.dof.gob.mx/
- SAT RGCE 2026 index: https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce2026.html
- SNICE LIGIE: https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html
- SNICE NICO: https://www.snice.gob.mx/cs/avi/snice/ligie.nico2022.html
- INEGI: https://www.inegi.org.mx/
- legislation.gov.uk API: https://www.legislation.gov.uk/openapi
- Akoma Ntoso OASIS: https://docs.oasis-open.org/legaldocml/akn-core/v1.0/os/part1-vocabulary/akn-core-v1.0-os-part1-vocabulary.html

Reference links are discovery aids. Verify each legal instrument against the legally authoritative publication and its transitories before modeling or publishing an effect.


## 9. Markdown audit and current documentation branch (2026-12-19)

A complete inventory of 83 Markdown files on `main` at `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b` was inspected. The audit and corrections are being carried in draft PR [#431](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/431), branch `codex/mexico-trade-law-platform-clean`. See `docs/platform/MARKDOWN-AUDIT.md` and `docs/platform/CURRENT-STATUS.md` on that PR branch. The branch corrects the real `publish`/`pages` job split, `no_change` semantics, technical versus legal certification, source integration claims, duplicate GitHub permissions text, and the malformed documentation index. It also labels national platform coverage as a target, not current implementation.

PR #431 received a subsequent cross-PR link correction after the earlier observed head `a9fd2f89846c25dcdae138491a292560694c3ccf`; that SHA is historical, not current. Refresh the live PR head and its checks before acting. The latest documentation commit requires its own CI result; do not call the PR green based on earlier runs. PR #432 remains draft and this handoff branch does not include PR #431's files unless separately merged or cherry-picked.

PR #433 latest observed head `ccd73e78e1341c122c4763add63016795f1bb92b` had all observed CI checks completed successfully, but it remains a proposal and is not integrated into the runtime. PR #429 remains shadow-only and does not enable legal publication.

## 10. Trade maps and IMMEX 4.0 status (2026-12-20)

**PR #444** (branch `j/intelligent-gates-zzooj5`, base `09c8cf5`) adds `/maps`: a federal map and a world map of Mexico's merchandise trade.

Data:
- `frontend/src/trade-maps-world.json` and `trade-maps-states.json` are written by `scripts/build_trade_maps.py`, which uses only the standard library; run it with `npm run build:trade-maps`.
- Sources:
  - INEGI BCMM by country, via the Secretaría de Economía's DataMéxico API at `www.economia.gob.mx/apidatamexico` (`api.datamexico.org` returns 502);
  - INEGI ETEF by state;
  - SE customs records by tariff chapter;
  - World Bank `TX/TM.VAL.MRCH.CD.WT`.
- `frontend/src/world-map.json` is written by `scripts/build_world_map.mjs`. The packages it needs are pinned in its header and installed outside the repository.

Status of these series:
- They are statistical context, not regulatory sources.
- They are not in either source registry, and no publication pipeline reads them.
- They are refreshed by hand. A scheduled refresh that opens PRs would need workflow write permission, which is an owner decision.

Evidence before merge:
- pytest: 1704 passed. Node: 159/159.
- Playwright chromium: all pass except the 4 known local Ctrl+K tests, which pass in CI.
- axe: clean on `/maps` in both views, both themes, desktop and mobile.
- CI green on every pushed head. The Codex findings on #444 were fixed with tests.

The same PR changes `scripts/sync-frontend-static.mjs`, which now prunes any Vite-hashed chunk. About 70 stale chunk copies were left in `src/arancel_mx/api/static/site/assets` and are gone.

**IMMEX 4.0 is a proposal, not law in force.** `/wiki#immex` says so and fixes no Regla 8.ª deadline: summaries say 13 or 15 days for the temporary authorization and 15 for the definitive one.
- SNICE's DOF history, checked 2026-12-20 with entries up to 2026-12-15:
  - no IMMEX 4.0 or Regla 8.ª instrument;
  - no foreign-trade publication on 2026-12-03;
  - last change to the Economía rules Acuerdo on 2026-11-24.
- `dof.gob.mx` and `www.sat.gob.mx` are not reachable from the agent environment, so the compiled Anexo 22 was not read.
- Encode nothing about IMMEX 4.0 until the DOF publishes it.

Merged since, each with the owner's explicit approval and a production check: #444 (`012a339`), #445 shareable links and CSV (`bbb6e6f`), #446 weekly freshness check (`b488b61`), #447 source registry reader map (`a94bfe9`).

## 11. Automation cadence (2026-12-21)

- PR #450 (branch `j/intelligent-gates-zzooj5`, base `a94bfe9`, head `ed3bd3f` (the code change; later commits on the PR touch only these notes)) moves `source-monitor.yml` from every 30 minutes to once a day at 13:17 UTC (07:17 Mexico City), at the owner's request. Every daily run is a full scan. The watchdog and `/trust` stale threshold is 48 h.
- Unresolved risks: GitHub runs schedules late on low-activity repositories (the 30-minute schedule ran every 3-4 h); a DOF day that fails is now retried once a day instead of every run. SAT, DOF and ANAM hosts remain unreachable from the agent environment, so the Anexo 22 PDF, the DOF note and the ANAM glossary are unverified.
- Owner decisions still open: legal review of the DOF candidate issues (#418, #391, #366, #343, #342, #336); Dependabot auto-merge; write permission for automatic `/maps` refresh PRs.

#450 was merged by the owner on 2026-12-21 as `3972595`; production checked (`/trust` shows the monitor as daily and passing).

## 12. Test coverage of the critical boundaries (2026-12-21)

- Branch `j/intelligent-gates-zzooj5`, base `3972595`, head `cbb017a` (tests; the commits after it touch only notes). `docs/platform/test-coverage-boundaries.md` maps each boundary to its code, tests and coverage. A coverage run found fail-closed checks that no test exercised (registry HTTPS and allowlist, the build's publishable gate, 21 checks in `verify_release`); each now has a negative test. Total 89.9% → 90.3%.
- Unresolved risks: `certification/bundle.py` and `certification/consumer.py` (81-83%) still have untested rejection paths; `release/package.py` has one unreachable check (line 168); frontend and workflow YAML coverage is not measured.

#451 merged with the owner's approval on 2026-12-21 as `274a0ab`; main checks and the production deploy passed.

## 13. Source-archive certification checks (2026-12-21)

- Branch `j/intelligent-gates-zzooj5`, base `274a0ab`, head `b7405f2` (tests; the commit after it touches only notes). `tests/certification/test_source_archive_gates.py` gives each source-archive rejection in `certify_bundle` a negative test (14 cases); `certification/bundle.py` reaches 86.0% from the certification tests alone (83.1% before, full suite).
- Same PR, head `f05ac3a` (tests; the commit after it touches only notes): `tests/certification/test_consumer_gates.py` gives each `certify_duckdb` rejection a negative test (15 cases); `certification/consumer.py` 81.3% → 98.0%. Line 76 cannot be reached (the count check requires exactly one row first).
- Same PR, head `7bca888` (tests; the commit after it touches only notes): `tests/certification/test_download_gates.py`, 16 cases for the CSV/JSON/DuckDB download and `manifest.source_documents` checks; `certification/bundle.py` 86.0% → 92%. Two checks there are unreachable (documented in `test-coverage-boundaries.md`).
- 14:30 UTC: the first daily `source-monitor.yml` run (13:17) had not started. GitHub skipped most scheduled runs repo-wide after 07:10 UTC (pipeline 11:17, canaries 09:41 and 12:47, watchdog 13:19). The watchdog is itself scheduled, so it cannot report that gap. The 06:06 pipeline run failed closed on a SNICE read timeout (data alert #449); SNICE also timed out from this session at 14:31.
- Unresolved risks: amendment-provenance branches in `certification/bundle.py` untested. Codex could not review PR #455 (usage limit). The first daily `source-monitor.yml` run (13:17 UTC) had not started at 13:33 UTC; GitHub runs schedules late.

**Next action:** confirm the first daily source-monitor run passed; then negative tests for the DuckDB and CSV/JSON mismatch paths in `certification/bundle.py`.

## 14. Amendment-provenance certification checks (2026-12-21)

- PR #455 merged as `9990ff2` with Juca's explicit approval; production checked (Vercel deploy and every check on main green, `/maps` 33 paths and 0 browser errors, `/trust` lists the source monitor as daily and passing).
- Branch `j/intelligent-gates-zzooj5`, base `9990ff2`, head `e4587b3` (tests; the commit after it touches only notes). Five more cases in `tests/certification/test_download_gates.py`; `certification/bundle.py` 92% → 95% from the certification tests alone. A missing or invalid `effective_as_of` is caught first by the DuckDB release gate, so those two checks cannot be reached through `certify_bundle`.
- 16:33 UTC: GitHub still had not run today's `source-monitor.yml` (13:17) or the watchdog after 10:41. The official data pipeline recovered at 14:39 (run 50824476551) and closed the data side of alert #449; the following NOM canary failed on a SNICE timeout.
- Unresolved risks: today's DOF check has not run, so a publication from today is not yet detected. The watchdog cannot report skipped schedules because it is scheduled too.

**Next action:** confirm `source-monitor.yml` runs on its next schedule (13:17 UTC tomorrow) or get Juca's go-ahead for a manual run today.

## 15. Incomplete DOF discovery on /trust (2026-12-21)

- PR #456 merged as `448a871` with Juca's explicit approval; production checked (Vercel deploy and every check on main green, `/maps` 33 paths, `/trust` loads; the only browser errors were the anonymous GitHub API rate limit).
- With Juca's go-ahead, `source-monitor.yml` ran by hand (run 50859885491, 17:37 UTC) because GitHub skipped the 13:17 schedule: success, 0 DOF candidates, SNICE home page changed, discovery degraded with 17 untitled notes lacking index-heading evidence. `/trust` still said "Correcto": the monitor reports this only as a warning annotation.
- Branch `j/intelligent-gates-zzooj5`, base `448a871`, head `b4a1acb` (code and tests; the commit after it touches only notes). `/trust` reads the source monitor's warning annotations and shows **Incompleto** when one starts with `DOF discovery is `; unreadable warnings make the row unavailable. Juca asked for this piece.
- Evidence: `node --test tests/e2e/frontend-automation-feed.test.mjs` 13 passed; Playwright `automation-panels.spec.mjs` 5 passed; `pytest tests/automation tests/test_workflow_hardening.py` 147 passed; site and distribution tests 34 passed; the bundle rebuilds with no diff.
- Unresolved risks: up to two more anonymous API requests per `/trust` visit (about ten in all). A day with one untitled note will show as incomplete until the official pipeline's index evidence is folded into the monitor; the watchdog does not alert on this state.

**Next action:** decide whether the monitor should use the official pipeline's index-heading evidence so a resolved untitled note stops marking discovery incomplete.

## 16. Source monitor uses DOF index evidence (2026-12-21)

- PR #457 merged as `e10255d` with Juca's explicit approval; production checked (Vercel deploy and every check on main green; `/maps` 33 paths and 0 browser errors; `/trust` already shows the source monitor as incomplete for the 07:10 UTC run, which left the incomplete-discovery warning).
- Juca asked the monitor to use the DOF index evidence the official pipeline looks up. Branch `j/intelligent-gates-zzooj5`, base `e10255d`, head `c160216` (code, tests, docs; the commit after it touches only notes). `scripts/monitor_sources.py` passes `verify_index=fetch_index_headings` to `watch`; index failures are not retried and are named separately in the warning.
- Evidence: `pytest tests/test_watch_dof_script.py tests/automation tests/test_workflow_hardening.py` 174 passed; ruff and mypy clean. Not verified live: `dof.gob.mx` is blocked from this session, so the first real check is a monitor run on main after merge.
- Unresolved risks: a DOF index outage now shows as incomplete instead of failing; the monitor makes a few more requests to `dof.gob.mx` per run.

**Next action:** after merge, confirm a monitor run on main resolves untitled headings (scheduled 13:17 UTC, or a manual run with Juca's go-ahead).

## 17. Next-stage plan and SIAVI note (2026-12-21)

- PR #458 merged as `f5ecd97`; manual monitor run 50881273828 on main resolved every untitled note with index evidence (0 unresolved, 0 annotations).
- Juca's NotebookLM plan was checked against code and production. The reported version mismatch does not exist (home, `/trust` and `meta.json` all show `2026.12.21`). Already present: four menu groups, the `/trade` estimator (customs value → IGI → DTA → IEPS → IVA), the Atom feed, release diffs, national notes, IMMEX annexes and the INEGI TIGIE-SCIAN crosswalk (2025 update, cut 2025-10-31; not yet shown on the site).
- Juca approved seven PRs, smallest first: (1) SIAVI note, (2) article links on `/moa`, (3) legal basis per line on `/trade` with no new figures, (4) SCIAN on the `/app` record, (5) SCIAN × INEGI trade balance, (6) duckdb-wasm on `/data`, (7) trade-agreement matrix and SAT criteria.
- PR 1: branch `j/intelligent-gates-zzooj5`, base `f5ecd97`, head `e7bce54`. `/learn` gains a key-concept answer and the SNICE notice as a source. Checked live against `https://www.snice.gob.mx/cs/avi/snice/hce.siavi.html`.
- Not verified (DOF, SAT and Cámara de Diputados blocked here): DTA 8 and 1.76 al millar (already on `/trade`), $461.61, $452.66, $330 prevalidation and LFD articles 73-G, 73-H, 86-C, 195, 195-K-7, 194-N-3. No new fee is shown until confirmed against the official text.

**Next action:** Juca's yes for PR 1; then PR 2.

## 18. Ley Aduanera articles on /moa (2026-12-21)

- PR #461 (SIAVI note) merged as `e61dbff` with Juca's explicit approval.
- PR 2 of the approved seven: branch `j/intelligent-gates-zzooj5`, base `e61dbff`, head `9053ff4`. `/moa` lists Ley Aduanera articles 16-A, 35, 36, 36-A, 40, 59-A and 90 with summaries, linking the official PDF, plus VUCEM.
- Evidence: each summary was checked against a copy of the Cámara de Diputados PDF whose SHA-256 (`43927095…41d`) matches the owner's archive manifest (retrieved 2026-08-13; last reform DOF 19-11-2025). A reform after that date would not show here; `diputados.gob.mx` is blocked from this session. Playwright explorer spec 83 passed.

**Next action:** Juca's yes for PR 2; then PR 3 (legal basis per line on `/trade`).

## 19. Legal basis per line on /trade (2026-12-21)

- PR #462 merged as `1ae60e9`. Juca's Allow card (23:48 UTC) authorizes merging each of PRs 3 to 7 once CI passes and there is no conflict, with no unverified legal figures.
- PR 3: branch `j/intelligent-gates-zzooj5`, base `1ae60e9`. `assets/trade-tools.js` exports `LEGAL_BASIS`; `assets/trade-desk.js` renders it under each line and adds three notes without amounts. Tests in `tests/e2e/trade-desk.spec.mjs`; older link lookups are scoped to the result captions.
- Checked against hash-verified copies: LA 16-A, 64, 65, 80, 86-A, 90 and RGCE rule 1.8.3 (which sets $350 per pedimento: $330 aprovechamiento + $20 to the prevalidator, each plus IVA; not shown). Not checked: the LIVA article (no copy available), LFD 49 fractions and fees.

**Next action:** merge when CI passes; then PR 4 (SCIAN on the record page).

## 20. SCIAN class on the record page (2026-12-22)

- PR #463 merged as `0928758` on green CI (owner's Allow card for PRs 2 to 7).
- PR 4: branch `j/intelligent-gates-zzooj5`, base `0928758`. `frontend/src/scian-section.jsx` imports the packaged `src/arancel_mx/sources/scian_2025.json` lazily (a ~45 kB gzip chunk) on 8- and 10-digit record pages. Exact code first; an 8-digit fraction without its own row lists its NICO's classes with counts; otherwise it says the code is not in the table.
- The crosswalk keeps its SHA-256 test (`tests/test_scian_crosswalk.py`). INEGI's table is the 2025 update; its classes are SCIAN 2023.

**Next action:** merge on green CI; then PR 5 (SCIAN × INEGI trade balance).

## 21. Trade by SCIAN class on /trade-analytics (2026-12-22)

- PR #464 merged as `c94d086` on green CI (owner's Allow card for PRs 2 to 7).
- PR 5: branch `j/intelligent-gates-zzooj5`, base `c94d086`, head `047c1b4`. `scripts/build_scian_trade.py` reads DataMéxico `economy_foreign_trade_nat` (drilldown HS6, Flow; year 2025, all 12 months present) and the packaged crosswalk; writes `frontend/src/scian-trade.json`; `frontend/src/scian-trade-section.jsx` renders it.
- Checks: HS6 totals equal the HS2 totals for 2025 (imports 594.7, exports 614.6 billion USD), so no confidential value is lost at HS6 in this cube. Coverage 2025: exports 66.9 % assigned, 32.7 % ambiguous, 0.4 % unmatched; imports 67.8 % / 31.0 % / 1.2 %.
- Not shown: subsector rollups (would assign 84 %) because official SCIAN subsector names are not in the packaged table; `api.datamexico.org` was unreachable, the `www.economia.gob.mx/apidatamexico` mirror worked.
- Not automated yet: refreshing the snapshot. `trade-maps-freshness.yml` could run this builder next to `build_trade_maps.py`.

**Next action:** merge on green CI; then PR 6 (duckdb-wasm on `/data`).

## 22. SCIAN trade freshness (2026-12-22)

- PR #466 merged as `409cccd` on green CI.
- Branch `j/intelligent-gates-zzooj5`, base `409cccd`, head `e35770c`. `scripts/build_scian_trade.py --check` reads DataMéxico's month list and fails when a newer complete year exists; `trade-maps-freshness.yml` runs it after the maps check and fails if either is stale. Read only.
- Evidence: `--check` live returned "committed 2025; latest complete 2025" (exit 0); workflow and automation tests 152 passed.
- PR 6 (duckdb-wasm) waits for Juca's choice: CDN with a wider CSP, self-hosting (~36 MB per bundle), or skipping it.

**Next action:** merge on green CI; PR 7 assessment.

## 23. Classification consultations on /moa; PR 6 waits (2026-12-22)

- PR #467 merged as `3221cd1` on green CI.
- PR 7, reduced: branch `j/intelligent-gates-zzooj5`, base `3221cd1`, head `5279afd`. LA 47, 48 and 49 bis on `/moa` from `ladua.txt` (SHA-256 `43927095…41d`); SNICE treaty link. Also fixes a timing bug from #464: the SCIAN loading hint had `role="status"`, colliding with the record status in two Playwright tests.
- Not done, and why: a per-fraction TLC preference matrix needs verified preferential rates; SNICE's treaty page renders only T-MEC without scripts, and SAT and DOF are unreachable here. SAT classification criteria themselves (RGCE Anexo 6) were not copied: no verified copy.
- PR 6 (duckdb-wasm): waiting for the owner's choice (CDN + wider CSP, self-host ~36 MB per bundle, or skip). Asked in session_012CqQSHzgupqQifaXjPPWE8.

**Next action:** merge PR 7 on green CI; PR 6 after the owner's choice.

## 24. PR 6 closed without code (2026-12-22)

- PR #468 merged as `af08df0` on green CI; production verified (10 article links and the SNICE treaty link on `/moa`, 0 page errors).
- PR 6 (duckdb-wasm on `/data`): the owner chose between CDN loading and not doing it ("haz lo mejor de entre la 1 y 3"). Decision: not doing it. `/data` already computes its figures in the browser; the console would add a third-party CDN to the CSP (or a ~36 MB binary) for no new answer.
- The seven-PR plan is closed: 1–5 and 7 (reduced) merged, 6 declined. Open follow-ups: TLC preference matrix and SAT classification criteria (Anexo 6) wait for verified sources.

## 25. Legal automation: daily shadow coverage in Actions (2026-12-24)

- Owner's request (relayed with his words): "continúa desarrollando hasta terminar la automatización jurídica". Limits he set: least new code, free plans only, draft PRs, no legal merge or publication without his yes.
- State found: production discovery is healthy (pipeline run `51451019309`: status ok, 0 failures, no backfill, 0 untitled notes, 114 index headings verified). #472 (FastAPI) was already merged as `ad88846` and deployed.
- This step: branch `j/intelligent-gates-zzooj5`, base `ad88846`, head `eb5e811`. New `legal-shadow-coverage.yml` runs the existing `scripts.rehearse_legal_shadow` daily with an empty batch and full coverage requirements. No Python changes.
- Live test (owner: "Probarlo"): dispatch is impossible before merge (the file must be on main), so a `push` trigger limited to this file runs it on the branch. Run `51517550196` failed: certification rejected watched days outside the window. Fixed by watching exactly the window (`--today END --days 4`). Run `51517898774` succeeded: 4 days, 0 failures, 0 candidates, 49 index headings, coverage `matches: True`, `publishable: False`.
- Remaining for "terminar": operation extraction with historical coverage (phase 02), historical field reconciliation against verified cuts (03), joining the shadow report to the bundle gate, and the independent, attributed human legal review (04), which automation cannot replace by the project's own rules.

**Next action:** owner's yes to merge #473; then wire it into the watchdog.

## 26. Trade maps review (2026-12-24)

- Owner handed the maps work to this session ("Pasárselo"): best presentation, every figure verified against official sources, draft PR, no merge without his yes.
- Verification against live sources (Economía's DataMéxico mirror of INEGI): 2025 exports 664,719.5 and imports 663,969.1 million USD, US 551,975.9 / 249,796.7, Chihuahua ETEF 2026-Q2 49,027.5 (+87.3% on 26,177.8) all equal the committed JSON. World Bank WDI 2025 exports 664.8 billion agree; WDI imports 683.0 billion differ because the WTO series values imports differently, not an error.
- Changes (presentation only, no data): headline labels say dollars, surplus/deficit and the year of the US share; sticky map on wide screens; active flow keeps the accent color.
- Evidence: map e2e 4 passed, node tests 164 passed, screenshots checked.

## 27. Trade maps data: weekly draft PR (2026-12-24)

- Owner's Allow: "haz que la revisión semanal de los datos del mapa abra un PR en borrador con los datos ya actualizados, dándole permiso de escritura solo a ese flujo. Usa la versión simple, sin token ni clave secreta nueva."
- `trade-maps-freshness.yml` keeps its read-only check. A new `refresh` job runs only when the check fails. It holds `contents: write` and `pull-requests: write`, rebuilds the JSON and the static site, runs the data tests and node tests, then force-pushes `bot/trade-maps-refresh` and opens a draft PR if none is open.
- Limits: a PR opened with `GITHUB_TOKEN` does not start CI, so push to the branch before merging. If the repository setting "Allow GitHub Actions to create and approve pull requests" is off, the PR step fails until the owner turns it on (not readable from the agent).

## 28. Whole-repository audit (2026-12-24)

Owner's request: "audita todo el repositorio, variables, código, seguridad, flow, misión, visión, arquitectura y decisión de todo, hay que reforzar y robustizar".

Verified:
- Tests: 1884 passed. Two failures are this container only: `test_sdist_rebuild` (local venv without pip) and `test_documented_urls` (dof.gob.mx and contributor-covenant.org blocked here). Both pass in CI.
- `ruff` clean; `npm audit --omit=dev` 0 vulnerabilities; no Dependabot alerts open; no secrets in tracked files.
- Security headers in production: strict CSP without inline scripts, HSTS preload, `frame-ancestors 'none'`, nosniff, referrer and permissions policies.
- Workflows: no repository secrets used anywhere; write permissions only at job level with a stated reason; actions pinned by SHA; no `pull_request_target`.
- Mission and architecture docs agree with the code: GitHub-first, static `/data/v1` on Pages, Neon only in historical ADRs, no hosted `/v1`.

Fixed in this step:
- `legal-shadow-coverage.yml` (#473) was not watched: a failure would raise no alert. Added to the watchdog `JOBS` and to `WATCHED_WORKFLOWS` on /trust.

For the owner (not changed here):
- Vercel keeps `ARANCEL_MX_GITHUB_TOKEN`, `ARANCEL_MX_API_DATASET` and `ARANCEL_MX_API_CACHE_DIR`, used only by the retired hosted `/v1`; the Vercel functions read only `INEGI_TOKEN`. Recommended: delete the three and revoke that GitHub token.
- `api/trade_analytics.py` was live at `/api/trade_analytics`, undocumented and unused by the frontend. The owner chose to remove it (follow-up PR); `/api/trade_balance` is the only Vercel function.
- CHANGELOG stopped at 0.3.0 while PyPI serves 0.3.8: added 0.3.6, 0.3.7 and 0.3.8 headings with PyPI dates and tag compare links, without inventing their contents.
- Open PRs from others: #454 (Vite, dependabot) and #474 (owner's). Not touched.
- #480 (absolute README links for PyPI) closed unmerged: `tests/test_brand_presentation.py` requires local links and a 10,000-character README on purpose. The broken links on the PyPI page remain an open owner decision (#416 C).
- `.coderabbit.yaml` dropped: CodeRabbit does not auto-review repositories with fewer than 10 stars.
- Phase 02: `docs/research/legal-review-checklist.md` (generated by `scripts/legal_review_checklist.py`) lists the 20 extractor rows of the three decree fixtures for human marking. "Before" comes from `data-2026.10.12` only for the 2026-10-13 decree; the 2025 decrees predate every dataset release. Example to check: in `ref01` row 1 the unit reads "Prohibida".
- Performance: Lighthouse 12.8.2 on production gave `/` 88 and `/trade` 89 here (77 and 72 on the weekly runner). `/trade` and `404.html`, maintained by hand, loaded Google Fonts as a render-blocking stylesheet (estimated 1.9 s on `/trade`); they now use the same preload + `onload` + `<noscript>` pattern as the generated pages. Next opportunity on `/`: about 86 KiB of unused JavaScript in the main bundle (`pages.jsx` is imported eagerly).
- #483 reverted: lazy-loading `pages.jsx` cut 29 kB from `/` but slowed `/app` (Lighthouse 98 → 85, CLS 0.18 from the Suspense fallback). Any future split must measure `/app` and `/` together, and keep the explorer in the first download or preload its chunk.
- `scripts/lighthouse-check.mjs` now writes a second table (`details()`/`detailTable()`) to the job summary. It is still report-only: performance never fails the run.
- Font stacks in hand-maintained CSS list a metric-close fallback (`Arial, "Liberation Sans"`) before the generic families: on Linux, `sans-serif` and `system-ui` resolve to DejaVu Sans, which is much wider than DM Sans and causes layout shift on swap.
- `/maps` geometry and figures ship as separate JSON files (`frontend/src/trade-maps-data.js`), downloaded alongside the page chunk from the `lazy()` factory in `App.jsx`, which hands them to `setTradeMapsData()` before render. Do not use top-level `await` in a lazy page: Rolldown then splits the entry bundle into a dozen shared chunks (measured: +7 KB JS and an extra round of requests on `/` and `/app`). The page waits only for the figures (`trade-maps-world.json`, 29 KB gzip); the geometry (70 KB) loads in parallel and the maps, the sources and the partner's display name in the hero read it through `useGeometry()` (React `use()` inside `<Suspense>`). The loader lives in the main bundle so the downloads start without an extra round trip. Lighthouse's simulated throttling does not show this gain (it estimates from an unthrottled trace where the geometry already arrived); measure with real throttling (CDP: 150 ms RTT, 1.6 Mbps, CPU ×4) and the browser's own LCP entry.



## Package base/API dependency split (2026-12-29)

- Live main baseline before this work: `94ff5c36c41c2e272553b2d2879cf6448aa8b0a1`.
- Existing draft PR #549, branch `fix/fastapi-como-extra`, moves FastAPI into the `api` extra and makes Pydantic an explicit base dependency because `arancel_mx.static_api` imports `arancel_mx.api.models`.
- CI on PR head `e6dc34b8caf89c0c584208391723cc2ee2a04c43`: required `test` passed, `api-runtime` passed, and `official-sources` passed. Both `browser-smoke` and `cross-browser` failed before Playwright started because those jobs installed the base extra only; the web server reported `No module named uvicorn`.
- Corrective scope: browser jobs that launch the self-hosted ASGI app must install `arancel-mx[api]`; official-source and consumer-only jobs remain base installs. The correction is limited to the existing PR branch. No new PR, merge, deployment, package release or main-branch write is authorized.
- Follow-up review: `uv.lock` in PR #549 changes lockfile revision 5 to 3; verify the intended uv version with `uv lock --check` and `uv sync --locked` before accepting that lockfile change. The clean-install certification currently proves the base package imports the MCP module without FastAPI, but a real MCP initialize/tools-list exchange in the base-only venv would strengthen the boundary test.
- Do not claim the corrected CI is green until a new run on the corrected branch head completes.


## 2026-12-29: Optional OCR validation slice

- Current observed main baseline: `af459df431acad37726e9e04ed13b965e7dce6b6`. Work remains on draft PR #557, branch `feat/optional-pdf-ocr-fallback-20261229`; no merge, release, or deployment.
- OCR helper: native PDF text is preferred; local Tesseract is called only for sparse pages; positive text threshold, 72-400 DPI and document page caps fail closed. OCR output remains unverified evidence.
- Added a dedicated CI job to install Tesseract Spanish/English and exercise a generated image-only synthetic PDF through PyMuPDF's real OCR integration. The fixture contains no official or personal data and uses no network.
- Last fully observed CI for the prior head: tests, API runtime, browser smoke and cross-browser passed; `official-sources` failed because SNICE endpoints returned HTTP 502. The dedicated integration job passed 2/2 OCR cases in 7.84 seconds; the general test job initially failed because Tesseract is not installed there. A skip guard now confines real OCR tests to the dedicated job; fresh CI pending.
- Next action: inspect the exact new CI run; if OCR integration passes, record duration and confirm the default job remains unaffected. Do not enable scheduled OCR or legal-operation interpretation.


## 2026-12-30: Trade-measure semantic parser correction in existing PR #560

- Work branch: `bot/trade-measures`; existing draft PR #560 remains open and draft. No new PR was created, and no merge, release, deploy or main write occurred.
- Latest observed PR head after this correction: `d90cfe420b1121e8e86d5bfba97a18727b25662b`.
- Parser fixes:
  - `_ORIGIN` now recognizes `del` and multiword prepositions, and stops before the next separately introduced investigation.
  - Titles with separate antidumping and antisubsidy investigations expose the combined procedure but suppress the single-origin field when the origin scopes differ; a bilingual review warning is shown.
  - RGCE notes listing Annex 10 together with other annexes are typed as `rgce_amendment`; only a title listing Annex 10 alone remains `sector_register`.
  - A TIGIE title that also modifies PROSEC, quotas or other decrees is represented as `multi_instrument_amendment`, with secondary subject labels and a warning that the title does not establish article-level legal effects.
- Frontend now renders the additional kinds, related subject labels and bilingual scope warnings.
- Regression coverage added to `tests/test_build_trade_measures.py` and `tests/e2e/frontend-trade-measures.test.mjs`.
- Targeted generated metadata refresh touched eight existing records only: 5772394, 5791119, 5780168, 5608676, 5778241, 5785818, 5671926 and 5783297. Dates, DOF URLs, `textSha256`, fraction lists and the 7,370-key reverse index were preserved. Dataset remains 103 measures and `certified: false`.
- CI caveat: run `52711238856` was associated with intermediate head `44124ab5ddbf212cc93fb5bf9776262514071c73`; jobs were cancelled after later branch updates. No completed CI run has been observed for final head `d90cfe420b1121e8e86d5bfba97a18727b25662b`. Do not claim the tests passed.
- The targeted metadata edit follows the parser's deterministic title-only rules for these records, but it is not a full replay of all daily DOF captures. A clean full builder replay from retained `dof-diff-lab` captures remains required.
- Next: obtain a fresh CI run on the exact latest PR head; inspect every job and the full diff; perform a clean capture replay; then audit the remaining 103 titles and add source-backed fixtures for any further ambiguous multi-instrument or origin clauses. Keep the PR draft and publication shadow-only.

## 2026-12-30: CI result on final #560 head

- PR #560 head remains d90cfe420b1121e8e86d5bfba97a18727b25662b, draft, not merged. Latest run: https://github.com/jccontrerasg08-cpu/arancel-mx/actions/runs/52711345969 .
- Run status at last inspection: test job still in progress; ocr-integration, official-sources, api-runtime, and cross-browser succeeded; browser-smoke failed. Do not summarize the run as green.
- Browser-smoke failure is specifically the strict generated-asset cleanliness gate after npm ci and npm run build:frontend. The build completed successfully with Vite 8.4.5 and generated a new asset set (e.g. index-CXVJT_vV.js before stable-name sync; static sync produced index-9c3a1a8ae9eb.js). The tracked static site still referenced the previous asset set (e.g. index-95d2b48eec65.js), so the gate found modified/deleted/untracked files and exited 1. The gate is correct and must not be weakened.
- npm install reported 28 packages added and 0 vulnerabilities. This is not a substitute for the Python test job, which was still running.
- PR head is 5 commits behind main. Treat base drift and stale generated static output as a required reconciliation; do not assume a source-code defect or overwrite static files without a clean reproducible build.
- Next: reconcile the branch with current main; run the exact locked Node 22/npm build (npm ci, npm run build:frontend); review the entire generated static diff; commit generated output to the existing PR branch; rerun CI; inspect every job and wait for the test job to complete. Keep the draft and no production merge/deploy.
- Official DOF reading of note 5780168 confirms point 776 describes distinct antidumping and antisubsidy procedures with different origin scopes, and enumerates covered tariff lines and regimes. It supports keeping a single global origin blank, but does not by itself establish the effect on any particular import transaction. Source: https://www.dof.gob.mx/nota_detalle.php?codigo=5780168&fecha=16/02/2026 .

## 2026-12-30: Correct misleading trade-remedy category

- Additional semantic audit found that the old kind `countervailing_duty` was rendered as “Cuota compensatoria” / “Countervailing duty” for 60 records, including investigation initiations, preliminary/final antidumping resolutions, expiry reviews, reviews and notices. That label could falsely imply a duty was imposed.
- Existing PR #560 now uses the neutral kind `trade_remedy` for those 60 records; the UI renders “Remedio comercial” / “Trade remedy” and always shows the more specific procedure and stage. The parser and unit/E2E expectations were updated. A regression asserts 60 neutral records and zero remaining `countervailing_duty` records.
- Structural check after this change: 103 measures; 7,370 reverse-index keys; all reverse mappings match; no `countervailing_duty` remains; `certified: false` preserved. This is structural verification only, not test execution.
- New head: `792faf249f3fa8c1180aa204d18cd74dcf1ddea4`. New PR CI run 52712552169 was pending at last inspection. Earlier run 52711345969 had 4 jobs successful, browser-smoke failed on generated static asset drift, and test was still in progress. Do not treat either as green.
- This naming correction is intentionally conservative: a procedure category is not a statement that a final quota or duty is currently imposed. Actual duty amounts, legal validity and applicability require instrument-level evidence and a separately verified projection.


## 2026-12-30: DOF 5780168 source-level scope audit

- The current 5780168 row has 35 eight-digit fraction codes in one undifferentiated array. It does not retain paragraph-level locators, NICO conditions or explicit product exclusions.
- Direct DOF reading identifies product exclusions by characteristics and specific fraction+NICO combinations (point 42(c)); it also excludes certain Rule Eight operations based on their descriptions (point 42(e)). Point 43 states that some tariff fractions for electrical/magnetic steels are outside the investigation. Point 776 gives the initial listed tariff and Rule Eight codes and ends with “o por cualquier otra”.
- Do not interpret the 35 codes as 35 applicable tariff lines. At most they are aggregated mentions pending per-paragraph evidence. Some are cited in explanatory/classification contexts, while some combinations are expressly excluded.
- Required data model: preserve 8-digit tariff fraction and 10-digit NICO separately; attach each relation to a DOF paragraph and exact text span; record modality (antidumping/antisubsidy), product conditions, origin, customs regime, Rule Eight and explicit exclusions. Use relation values mentioned/included/excluded/unresolved; only reviewed evidence can promote a relation to applies_to.
- The catch-all phrase “o por cualquier otra” must remain a source-backed unresolved scope clause until interpreted in its legal context. Never expand it mechanically to all tariff lines.
- Source: https://www.dof.gob.mx/nota_detalle.php?codigo=5780168&fecha=16/02/2026 .

## 2026-12-30: latest observed #560 head update

- A follow-up commit `562c4eecdd42587e0a6f1286f40b7014f134577f` was observed after the trade-remedy relabeling. Its diff updates the E2E expectation for note 5797809 to `trade_remedy` and asserts its stage is `final`.
- Latest PR head is now `562c4eecdd42587e0a6f1286f40b7014f134577f`; new CI run `52712777386` was queued at last inspection. Earlier run `52712552169` had browser-smoke fail on static-asset drift; other jobs were not all complete. Re-check the new run before claiming validation.
- Latest structural read still shows 103 measures, 60 `trade_remedy`, zero old `countervailing_duty`, and `certified: false`.

## 2026-12-30: semantic stage regression test

- The existing #560 branch data for note 5780168 is correctly `trade_remedy`, stage `inicio`, combined antidumping/antisubsidy procedure, and blank global origin because its origin scopes differ. Do not relabel it as an imposed countervailing duty.
- Fixed stale E2E assertion for note 5797809 from `countervailing_duty` to `trade_remedy`, with explicit `stage === "final"`.
- Added a Python unit regression asserting a mixed antidumping/antisubsidy initiation stays `trade_remedy` / `inicio` with no global origin.
- Latest #560 head: `2780ad5c9b7974016d3e6d627940bba45e1b64b0`. PR remains draft. No CI run was returned for this latest SHA at the time of inspection. A prior pending run on the previous SHA is not validation of this head.
- The full CI's browser-smoke asset-cleanliness failure remains unresolved; main/base drift and a clean locked frontend rebuild remain required. Keep the gate strict.

### Latest moving head / CI 52712845119

- Latest PR head at 2026-12-30 08:34Z: `2780ad5c9b7974016d3e6d627940bba45e1b64b0`, title “Test mixed trade remedy initiation stage semantics”. It adds a unit regression for the mixed antidumping/antisubsidy initiation in note 5780168.
- CI run `52712845119` is in progress; browser-smoke has already failed again on the generated static asset consistency gate. At last inspection, OCR integration, test, cross-browser, API runtime and official-sources were still running.
- Branch comparison: 15 commits ahead, 5 behind main. PR #560 remains draft, 41 changed files, not merged. Do not infer the other jobs' results until completed.

## 2026-12-30: #560 paragraph-level scope evidence follow-up

- Current #560 head: f255535756aaf81b513a889d947362d9ff9ea081; PR title corrected to “Catálogo de medidas de comercio exterior citadas por fracción”; PR remains draft.
- Added frontend/src/trade-measure-scope-evidence.json as a separate curated evidence ledger, not generated parser output. It records paragraph locators and preserves the difference between point 776 operative list and contextual/exclusion mentions.
- For note 5780168: aggregate capture = 35 mentions; point 776 = 29 explicit tariff codes (14 TIGIE + 15 Rule Eight); six extra codes are separately classified. Four are expressly outside the investigation in point 43. Two more appear in point 42(c) with NICO-specific exclusions. NICO exclusions also affect selected NICO under 7225.50.91, despite that fraction appearing in point 776.
- The source's “o por cualquier otra” is not expanded. legalEffect=investigation_initiated_not_duty_imposed; applicabilityStatus=not_determined.
- E2E assertions added for the ledger counts, disjoint semantic classes, explicit exclusions and non-expansion of catch-all wording. These assertions have not yet run in CI.
- CI 52712845119 on previous head: four successful jobs, browser-smoke failed on static assets, Python test job cancelled after branch update. No new workflow run observed on f255535. Do not report CI green.
- Manual workflow dispatch is needed on the latest head; the installed GitHub connector exposes no dispatch action. The existing CI workflow supports workflow_dispatch.
- Branch is 16 commits ahead and 5 behind main. Main's newer commits touch CI, OCR, DOF ledger, legal-shadow and release publishing. Reconcile carefully before rebuilding frontend.
- UI does not yet display the new evidence ledger. Keep this explicitly pending; do not claim the ledger is user-visible.
- Build issue: npm ci succeeds and Vite build completes, but generated content-hashed static bundles differ from tracked output. Do not weaken the cleanliness gate or update hashes manually.

## 2026-12-30: #560 reconciled with main

- Merge commit 587a22c74b2ba08c2edc8bb28b04036670c16476 integrates current main into bot/trade-measures. This is a feature-branch reconciliation, not a merge of PR #560 into main.
- Tree comparison from common base found zero overlapping changed file paths. Current branch comparison: 17 ahead, 0 behind.
- PR #560 remains draft/open/not merged. Raw GitHub says mergeable=true but mergeable_state=blocked; CI and review are still required.
- Latest merge head has no workflow run observed. Run 52712845119 on previous head had 4 passing jobs, browser-smoke failure on generated static assets, and test cancelled after branch movement.
- Evidence ledger for note 5780168 is committed, machine-readable and guarded by E2E assertions, but not yet rendered in UI or executed in CI.
- Do not report green CI, do not weaken asset gate, do not merge to main or deploy. Manually dispatch CI on latest head, then reconcile/regenerate static assets and verify every job.

## 2026-12-30: latest evidence-ledger refinement

- Current #560 head 7d8a53f78488a01c49453e1d46dd4e830db8d2c3 adds paragraph 42(e) and eleven Rule Eight operation-description exclusions to the curated evidence ledger for note 5780168.
- E2E assertions cover the new list and locator. They remain unexecuted in CI.
- Branch is 18 ahead and 0 behind main after merge commit 587a22c74b2ba08c2edc8bb28b04036670c16476. Main was not modified.
- No workflow run observed for current head; old run 52712845119 had asset gate failure and cancelled test. Keep PR draft and do not claim green CI.


## 2026-12-30: fresh CI and deleted-file clarification

- Latest #560 head 7d8a53f78488a01c49453e1d46dd4e830db8d2c3 has CI run 52714005613 in progress. Four jobs passed: official-sources, api-runtime, ocr-integration, cross-browser. browser-smoke failed on the strict generated-static-assets cleanliness check. Python test job still in progress at last poll.
- npm ci and Vite build both succeed under Node 22.24.0 / npm 10.9.9; the generated output differs from the committed static site. The gate is correctly catching drift.
- No source component, tests or trade-measures source JSON was deleted. The only removed PR path is the obsolete hashed bundle trade-measures-section-lfDArjGi.js, replaced by trade-measures-section-BaYt8evd.js. Remaining hashed bundles are renames.
- Do not restore or rename assets by hand. Regenerate the static output and inspect all HTML entrypoints and JS imports. Review classic script and site-brand.css build warnings separately.
- PR #560 remains draft/open. Do not claim full CI success.


## 2026-12-30: final result for run 52714005613

- The full run completed with failure only in browser-smoke's strict generated-assets cleanliness gate.
- The Python/unit/E2E test job succeeded; official-sources, api-runtime, OCR integration and cross-browser also succeeded.
- This means the new evidence-ledger tests are executed and passing on the current head, but the full workflow is not green.
- Next work is deterministic asset regeneration and verification, not weakening the gate.
