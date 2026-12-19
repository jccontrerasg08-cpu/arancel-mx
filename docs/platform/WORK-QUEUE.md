# Active work queue

**Updated:** 2026-12-19 UTC  
**Rule:** one active integration slice at a time. Refresh repository state and this queue before each run. Do not treat planned work as implemented.

## Current blockers and PRs

| Item | Current state | Next action |
|---|---|---|
| PR #431 platform architecture | Open, draft, documentation-only; last observed head `968befee6a2822683d75573afcc69d9099573078` | Recheck CI and review; keep draft until documentation is reviewed. |
| PR #429 legal shadow work | Open, draft; last observed head `66a515096e17e1702bd059051c52763ec79c2ef5` | Inspect actual diff and CI; maintain shadow-only boundary. |
| Legal automatic publication | Blocked | Do not enable. Missing full evidence, independent legal review, replay, semantic reconciliation and universal gate proof. |
| National source catalogue | Not implemented as runtime schema/catalog | Implement P1 independently of operational tariff registry. |
| RGCE 2026 freshness | Metadata gap identified from SAT index | Capture and reconcile the actual DOF publications and transitories before changing legal data. |

## P0: baseline and characterization

**Status:** in progress / partially documented.  
**Acceptance:**
- [ ] Inventory every producer and consumer of the operational source registry.
- [ ] Inventory legal instrument ledgers, manifests, DuckDB, public API, static pages, workflows and release consumers.
- [ ] Map test coverage to each critical boundary.
- [ ] Characterize registry behavior and preserve existing runtime contract.
- [ ] Refresh main/PR/workflow state and record evidence.

**First investigation targets:** `src/arancel_mx/sources/registry.py`, `source_registry.json`, `legal_instruments.json`, `tests/sources/test_registry.py`, `.github/workflows/official-data-pipeline.yml`, `production-certification.yml`, package/API/site build scripts.

## P1: national Source Registry v2

**Status:** not implemented.  
**Scope:** new independent schema and catalogue. Do not replace or broaden `src/arancel_mx/sources/source_registry.json`.

**Acceptance:**
- [ ] Versioned JSON Schema with strict required fields and rejection of unknown/invalid roles.
- [ ] Stable IDs for authority, source, collection and channel.
- [ ] Explicit legal/operational/statistical/discovery roles and authority-by-domain.
- [ ] Canonical URLs, HTTPS host allowlists, media types, expected universe, discovery method, cadence, terms/license, retention, fallback and coverage metadata.
- [ ] Offline validator with actionable diagnostics and deterministic output.
- [ ] Fixtures for DOF, SNICE, SAT, Cámara de Diputados, VUCEM, INEGI and one sectoral authority, clearly marked as illustrative unless verified.
- [ ] Compatibility adapter mapping existing operational registry entries without changing their semantics.
- [ ] Negative tests for duplicate IDs, invalid host/scheme, missing authority, invalid role, malformed cadence, unknown fields and incomplete license/coverage.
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
