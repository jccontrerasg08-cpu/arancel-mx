# Active work queue

**Updated:** 2026-12-19 UTC  
**Rule:** one active integration slice at a time. Refresh repository state and this queue before each run. Do not treat planned work as implemented.

## Current blockers and PRs

| Item | Current state | Next action |
|---|---|---|
| PR #433 Source Registry v2 | Open, draft; head `ccd73e78e1341c122c4763add63016795f1bb92b`; schema, stdlib validator, synthetic tests and contract docs | Verify CI and schema/validator parity; no runtime activation. |
| PR #432 portable handoff | Open, draft; head `2308457520aaa8635d53372009a1a68f886811c3` | Recheck CI/review; keep docs as portable instructions, not merged baseline. |
| PR #431 platform architecture | Open, draft, documentation-only; head `968befee6a2822683d75573afcc69d9099573078` | Recheck CI and review; keep draft until documentation is reviewed. |
| PR #429 legal shadow work | Open, draft; last observed head `66a515096e17e1702bd059051c52763ec79c2ef5` | Inspect actual diff and CI; maintain shadow-only boundary. |
| Legal automatic publication | Blocked | Do not enable. Missing full evidence, independent legal review, replay, semantic reconciliation and universal gate proof. |
| National source catalogue | P1 contract implemented in draft PR #433; not merged or wired into runtime | Validate CI and review; then add official inventory only with source evidence and compatibility adapter. |
| RGCE 2026 freshness | Metadata gap identified from SAT index | Capture and reconcile the actual DOF publications and transitories before changing legal data. |

## P0: baseline and characterization

**Status:** in progress / partially documented. First tree inventory observed 20 source-module files, 10 source-test files, 10 GitHub Actions workflows, and separate legal/data/API/site surfaces; this is not yet a complete producer-consumer map.  
**Acceptance:**
- [ ] Inventory every producer and consumer of the operational source registry (initial file-tree scan done; code-level call-site map pending).
- [ ] Inventory legal instrument ledgers, manifests, DuckDB, public API, static pages, workflows and release consumers.
- [ ] Map test coverage to each critical boundary.
- [ ] Characterize registry behavior and preserve existing runtime contract.
- [ ] Refresh main/PR/workflow state and record evidence.

**First investigation targets:** `src/arancel_mx/sources/registry.py`, `source_registry.json`, `legal_instruments.json`, `tests/sources/test_registry.py`, `.github/workflows/official-data-pipeline.yml`, `production-certification.yml`, package/API/site build scripts.

## P1: national Source Registry v2

**Status:** first contract slice implemented in draft PR #433; remaining acceptance work is open.  
**Scope:** new independent schema and catalogue. Do not replace or broaden `src/arancel_mx/sources/source_registry.json`.

**Acceptance:**
- [x] Versioned JSON Schema with strict required fields and rejection of unknown/invalid roles (PR #433; CI/review pending).
- [x] Stable ID fields for authority, source, collection and channel (PR #433; catalog migration still pending).
- [ ] Explicit legal/operational/statistical/discovery roles and authority-by-domain.
- [ ] Canonical URLs, HTTPS host allowlists, media types, expected universe, discovery method, cadence, terms/license, retention, fallback and coverage metadata.
- [x] Offline validator with actionable diagnostics and deterministic output (PR #433; execution pending).
- [ ] Verified source fixtures for DOF, SNICE, SAT, Cámara de Diputados, VUCEM, INEGI and one sectoral authority. Do not label synthetic placeholders as official.
- [ ] Compatibility adapter mapping existing operational registry entries without changing their semantics.
- [x] Negative tests for duplicate IDs, invalid host/scheme, invalid role, malformed cadence, unknown fields and missing fallback (PR #433; execution pending).
- [ ] Add explicit negative tests for malformed nested JSON types and complete JSON Schema/validator parity.
- [ ] No new source connector or publication activation.

## P2: durable evidence

- [ ] Capture original bytes plus retrieval metadata.
- [ ] Content-addressed storage and append-only ledger.
- [ ] Idempotent capture and bounded retry/timeout/size.
- [ ] Offline replay with byte-identical digest.
- [ ] Failure classification: unavailable, absent, changed schema, incomplete, blocked.

## P3-P4: legal corpus and effects

- [ ] Instrument/publication/version/provision model with stable identifiers and locators.
- [ ] DOF discovery universe and completeness accounting.
- [ ] Preserve PDF/HTML originals and transitories.
- [ ] Typed operations: amend, add, repeal, abrogate, substitute, correction, effective-date condition.
- [ ] Bitemporal valid time and knowledge time.
- [ ] Unknown/ambiguous operations quarantined; affected projection blocked.

## P5-P9: domain and public platform

- [ ] First RRNA/NOM collection vertical slice.
- [ ] Treaties/origin and quotas.
- [ ] IMMEX/PROSEC/Drawback and public VUCEM procedure metadata.
- [ ] Versioned OpenAPI, stable HTML pages, search, feeds and bulk.
- [ ] INEGI/Banxico series with units, methods and revisions, separate from law.

## P10-P11: certification and expansion

- [ ] Independent authenticated legal review.
- [ ] Pinned baseline, clean replay and semantic reconciliation.
- [ ] Provenance-bound certificate.
- [ ] Universal fail-closed gates on built/no_change/Pages/API/release.
- [ ] Negative tests, canary, rollback and recovery.
- [ ] Expand one collection at a time with explicit coverage statement and SLA.

## Per-slice checklist

- [ ] Refresh base SHA and inspect concurrent work.
- [ ] State acceptance criteria and invariants.
- [ ] Add/adjust tests before or with implementation.
- [ ] Run focused tests, then broader relevant checks.
- [ ] Inspect complete diff and compatibility/security impact.
- [ ] Record exact commands, exit codes and CI links.
- [ ] Update handoff and append log.
- [ ] Draft PR only; no merge/deploy/publication.


## Documentation audit completed (2026-12-19)

- [x] Inventory all 83 Markdown files on main SHA `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- [x] Review claims about product scope, source authority, workflow jobs, `no_change`, Pages, technical attestation and legal certification.
- [x] Correct the primary documentation on draft PR [#431](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/431).
- [ ] Wait for PR #431 CI to complete on its latest SHA.
- [ ] Run automated relative-link/heading validation and Markdown lint; the content audit did not claim these tools were run.
- [ ] Keep dated ADRs, RFCs, inventories and plans historical; do not rewrite them as current runtime facts.

Audit report: `docs/platform/MARKDOWN-AUDIT.md` on PR #431 branch. Refresh PR state and SHA before continuing.


## Product/frontend audit added (2026-12-19)

- [x] Cross-check the supplied site audit against maintained frontend source.
- [x] Confirm A-01: `/release-analytics` maps to generic `MarketingPage`, not an independent analytics surface.
- [x] Confirm A-02: all eight documentation cards share one generic description in `DocumentationPage`.
- [x] Confirm A-03: glossary heading declares ANAM consultation date 2026-08-19; count 189 source entries. Currency of individual definitions remains unverified.
- [x] Record evidence, confidence, severity, acceptance tests and browser limitations in `docs/platform/PRODUCT-AUDIT-2026-12-19.md` on PR #431.
- [ ] Implement A-02 descriptions and route-level regression tests in a focused frontend change.
- [ ] Implement A-01 analytics from verified published diff reports only; add positive, empty, unavailable and malformed-data tests.
- [ ] Compare all 189 glossary entries against an archived official ANAM snapshot; preserve per-entry provenance and human-review semantic differences.
- [ ] Complete browser E2E, responsive, accessibility, console, offline and download checks when a browser runtime is available; do not spend or recharge TinyFish automatically.

Latest PR #431 head after audit report and index updates: `09c88c5e38a44432fe9d1d251f14c6c174c574df`. CI run #50536936803 was queued at first lookup; jobs then appeared in progress/queued. Refresh exact SHA and jobs before declaring CI complete.


### Latest product audit and documentation CI state (2026-12-19)

- Product audit report: PR #431, `docs/platform/PRODUCT-AUDIT-2026-12-19.md`.
- PR #431 latest observed head: `e37dc946bee02d96d2918f2205d425982e27ac6e`.
- Prior CI run #50536936803: `api-runtime` failed because a test still expected the obsolete hosted-`/v1` retirement date `2027-01-31` and mismatched case for `Deprecation`; 91 passed, 1 failed.
- Corrected the test to require `2026-11-20` and lowercase `deprecation`. This correction is committed, but no new GitHub Actions run had appeared for the exact latest SHA at the latest lookup. Vercel check is failing with build-rate-limit, not an application build log.
- Do not call PR #431 green. Wait for CI on the latest SHA or diagnose why the workflow did not trigger.
