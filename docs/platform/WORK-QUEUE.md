# Active work queue

**Updated:** 2026-12-30 UTC  
**Rule:** one active integration slice at a time. Refresh repository state and this queue before each run. Do not treat planned work as implemented.

## Reconciliación verificada — 2026-12-30

Esta sección prevalece sobre las filas históricas que siguen debajo cuando describen estados anteriores.

| Elemento | Estado actual verificado | Acción siguiente |
|---|---|---|
| Main | `39ec83e182591eab19daf979f58acc5b7b297ef3` | Mantenerlo como baseline hasta nuevo cambio verificado. |
| PR #564 | Abierto, draft; head `96406cb3bd33fbef6a9b878271ed335ea0f13174` | CI #52707800021 completo: seis jobs exitosos. No hay aprobación de revisión registrada; no fusionar sin revisión explícita. |
| PR #560 | Abierto, draft; head `1444f5b418d4ffb7ccbffffd2b951bcb6c539f32`; 5 commits detrás | Run #52622469412 terminó `action_required`, sin jobs visibles. Rebase/rebuild, revisar las 73 notas añadidas y validar semántica; `certified: false` debe conservarse. |
| PR #540 | Abierto; head `8cd621a886139e7659f50be098c84440125cddfe`; 5 commits detrás | Run #52500637254 falló al comparar los assets publicados con el build bloqueado; resolver la regeneración exacta y ejecutar CI completo. |
| PRs #549, #556, #557, #563 | Integrados | No repetir su trabajo: extra API, merge primitive de ledger, OCR local opt-in y prefill de revisión ya están en main. |
| Ledger DOF | Persistencia temporal mediante artefactos del pipeline principal, retención 90 días, restore del último artefacto válido y validación de hash chain | Diseñar archivo permanente/recovery más allá de Actions antes de llamarlo almacenamiento durable a largo plazo. |
| Pipeline oficial | Run #52699648559 falló en descubrimiento DOF; `publish` y `pages` se omitieron | Investigar el fallo de fuente; conservar última release verificada. |

**Hallazgos adicionales para #560:** corregir extracción de origen con “del”; evitar concatenar orígenes de procedimientos distintos; distinguir una modificación RGCE multi-anexo de un cambio exclusivo del Anexo 10; preservar la doble naturaleza TIGIE/PROSEC o marcarla como mixta. Añadir tests unitarios con las notas 5791119, 5780168, 5608676 y 5785818, regenerar el dataset desde capturas verificadas y repetir auditoría semántica.

**Reglas:** no abrir PRs nuevos ni duplicar ramas; no fusionar PRs pendientes por inferencia; no relajar gates; no activar fuentes, publicación jurídica ni releases manuales sin evidencia y autorización explícita. Los artefactos y controles técnicos no equivalen a certificación jurídica.


## Current blockers and PRs

| Item | Current state | Next action |
|---|---|---|
| Optional local PDF OCR | Draft PR #557, branch `feat/optional-pdf-ocr-fallback-20261229`. Unit tests, API runtime and browser jobs pass; the first run's only failure is the separate SNICE URL probe (HTTP 502). A dedicated `ocr-integration` CI job installs Tesseract Spanish/English and runs both a synthetic image-only PDF and a rasterized page of an existing official tariff-decree fixture through real PyMuPDF OCR. The general test job now skips these integration cases when Tesseract is absent; fresh CI pending. | Verify the new integration job and record its runtime/quality. Keep OCR opt-in, local, shadow-only; no legal classification, release, or scheduled processing. Review PyMuPDF AGPL/commercial licensing before any hosted service. |
| Python package base/API split | Existing draft PR #549 (`fix/fastapi-como-extra`) moves FastAPI out of the base install. Required `test`, `api-runtime` and `official-sources` passed on head `e6dc34b`; browser jobs exposed missing ASGI runtime after the split. | Install the `[api]` extra in browser jobs that launch Uvicorn; verify all relevant jobs on the corrected head. Do not merge or publish without owner approval. |
| Legal automation | #555: blocked-instrument accounting, all 5 CI jobs green, draft only. Next slice #556: append-only durable-ledger merge primitive and negative tests; workflow persistence is not enabled until a dedicated ledger branch/ruleset and isolated writer job exist. #362-365 are closed/stale; continue on fresh branches from current main. | Continue DOF durable persistence, then deterministic operations, field reconciliation and transactional replay. No merge or publication without explicit authorization. |
| Legal automation | Shadow-only and incomplete. `main` includes #429 plus #440/#441. Draft PRs #362-365 are closed and 156 commits behind; do not reopen stale branches. New narrow draft PR #555 records explicit blocked instrument dispositions and keeps coverage failed; its first CI run exposed a mypy Optional-type error, with a minimal fix pending. | Continue one evidence-backed slice from current `main`; preserve the publication boundary and independent legal review. |
| Next-stage plan (NotebookLM) | Closed. Merged on green CI under the owner's Allow card: #461, #462, #463, #464, #466, #467, #468. PR 6 (duckdb-wasm) declined on the owner's choice: `/data` already computes in the browser. | TLC preference matrix and SAT classification criteria (RGCE Anexo 6) only from verified official sources (not reachable from the agent container). No unverified fee is shown. |
| IMMEX 4.0 and Regla 8.ª | **Proposal, not in force.** SNICE's DOF history (checked 2026-12-20, entries up to 2026-12-15) has no IMMEX 4.0 or Regla 8.ª instrument; the last change to the Economía rules Acuerdo is 2026-11-24; the 3 December change cited by sector presentations does not appear. Secondary sources disagree: temporary Regla 8.ª deadline 13 or 15 days, evaluations half-yearly or quarterly. The owner reports that SAT's compiled Anexo 22 (through the Tercera RMRGCE, 2026-11-23) lacks the announced Regla 8.ª identifier; not checked here because the SAT host is not reachable. | Encode no deadline, evaluation period, sector list or Anexo 22 key until the DOF publishes the instrument; then capture it with evidence. The SIDOF monitor already flags `regla octava`. |
| Interactive trade maps `/maps` (federal and world) | Live since #444 and #445: shareable links and CSV download. `trade-maps-freshness.yml` checks every Monday whether INEGI, Economía or the World Bank published a newer period; the watchdog alerts when one did | Refresh by hand with `npm run build:trade-maps` and open a PR when the alert fires. Automatic refresh PRs would need write permission (owner decision). |
| Incomplete DOF discovery on /trust | PR #457 merged as `e10255d`. Branch `j/intelligent-gates-zzooj5` (base `e10255d`, head `c160216`): the monitor confirms untitled notes against the DOF index | Confirm on the next monitor run on main. |
| Certification negative tests | PR #455 merged as `9990ff2` (bundle 92%, consumer 98.0%); branch `j/intelligent-gates-zzooj5` (base `9990ff2`, head `e4587b3`): amendment-provenance cases, `bundle.py` 95% | Remaining lines are unreachable and documented. |
| Source monitor cadence | PR #450 (base `a94bfe9`, head `ed3bd3f` (the code change; later commits on the PR touch only these notes)): `source-monitor.yml` once a day at 13:17 UTC instead of every 30 min, at the owner's request; stale after 48 h | After merge, confirm the first daily run passes. |
| Source registry reader map | **Merged** 2026-12-21 as `a94bfe9` (#447): `docs/platform/source-registry-consumers.md`, kept in step by a test; the monitor reads pages through the validating loader | None. |
| PR #434 frontend audit fixes | **Merged** 2026-12-20 as `f61c148` (squash) at the owner's explicit request; CI green; production verified (enforced CSP, 0 violations on 21 routes, `/release-analytics` verdict verified) | None; follow-ups below. |
| PR #432 portable handoff | **Merged** 2026-12-20 as `fc269a3` after CI green | None. |
| PR #433 Source Registry v2 | **Merged** 2026-12-20 as `b6a58a0`; isolated contract, not wired into runtime | Official fixtures and compatibility adapter; no runtime activation. |
| PR #431 platform architecture | **Merged** 2026-12-20 as `7d5e1fd`; documentation only | Keep documents in sync with code. |
| PR #429 legal shadow work | **Merged** 2026-12-20 as `74692d6`. Reviewed as shadow-only: `release_gate_passed` and `publishable` hard-coded false; evidence capture flags require `--dry-run`; no workflow changes | Close the certification gaps listed in `docs/roadmap/legal-automation-04-certification.md` before any gate is enabled. |
| PR #435 OpenAPI contract and DOF feed | **Merged** 2026-12-20 as `58cb2a6`. `/feeds/dof-changes.xml` live; `/data/v1/openapi.json` live after the 05:31 UTC pipeline run, and all 11 published file families validate against it with `jsonschema` 2020-12 | None. |
| DOF candidates and automation status | **Merged** 2026-12-20 as `3351a10` (#436): `/changes` lists open `dof-candidate` issues pending review; `/trust` shows the newest scheduled run of each job | None. |
| Automation watchdog | **Merged** 2026-12-20 as `1d8d52f` (#438). `automation-watchdog.yml` every 3 h keeps one `automation-alert` issue per job (failed or stalled → open; pass → close), reading the newest automatic run (scheduled or chained after the pipeline). The owner approved `issues: write` on 2026-12-20; it is held by this one job instead of the five canaries | None. Verified 2026-12-20: a non-dry dispatch (`50607173605`) and the first scheduled runs (15:16 and 19:23 UTC) passed with no alert issue opened; the open/update/close write paths were exercised end to end against a local fake of the GitHub API. |
| Open draft backlog (2026-12-20) | **Merged** after CI, Codex findings fixed and resolved: #422 canaries after the pipeline (`dac9ba8`), #426 degraded DOF discovery in summaries (`8224a2e`), #437 crash-safe ledger append (`b70f9bf`), #424 public API delivery alert (`a5dc6a1`), #404 offline rollback rehearsal (`fcf709c`), #411 latest data release beside package releases (`8e073ea`), #413 estimator IGI provenance (`bbe9718`), #421 PyPI bytes against the approved build (`e0da479`), #417 PyPI/Vercel hash parity (`f5b7015`). **Closed as superseded** by #429: #392, #393, #414 (every file identical to or older than `main`; branches kept) | None. Verified on the first scheduled pipeline after the merges (`50621247050`, 2026-12-20): `data-2026.12.20` published, `meta.json` carries both release hashes, and the chained canaries and `pypi-freshness` (with PyPI/Vercel hash parity) passed. |
| Legal roadmap status and `no_change` review disposition | **Merged** 2026-12-20: #440 (`bd71a3e`, roadmap phases 02-04 reflect the merged shadow work) and #441 (`52b45d8`, an instrument reviewed with no tariff operations is recorded as `disposition: "no_change"`; operations found for such a note are still reported as a difference). Shadow-only | None. |
| Public status panels under the anonymous GitHub limit | `/trust` and `/changes` read the public GitHub API from the visitor's browser (60 requests/hour per IP). A refused request showed "Sin datos" while the summary still said no job needed attention. Fixed on branch `j/intelligent-gates-zzooj5`: refused requests show "No disponible" and the summary says how many jobs could not be checked; successful answers are reused for 10 minutes per browser session | A server-side status snapshot would remove the browser dependency on the GitHub API entirely; it needs a workflow that can write a public file, so it waits for an owner decision. |
| Legal automatic publication | Blocked | Do not enable. Missing full evidence, independent legal review, replay, semantic reconciliation and universal gate proof. |
| Dependabot `react-router-dom` 7.18.8 | Open PR #540. `test`, `api-runtime`, `official-sources` and `cross-browser` pass; `browser-smoke` fails at `Verify published frontend assets match the locked build` because the generated frontend assets are not committed. | Regenerate and review all frontend assets from the exact PR lockfile, then require all five CI jobs. Do not merge or relax the check. |
| National source catalogue | P1 contract merged in #433 (`b6a58a0`); not wired into runtime | Add official inventory only with source evidence and a compatibility adapter. |
| RGCE 2026 freshness | Metadata gap identified from SAT index | Capture and reconcile the actual DOF publications and transitories before changing legal data. |

## P0: baseline and characterization

**Status:** in progress / partially documented. First tree inventory observed 20 source-module files, 10 source-test files, 10 GitHub Actions workflows, and separate legal/data/API/site surfaces; this is not yet a complete producer-consumer map.  
**Acceptance:**
- [x] Inventory every producer and consumer of the operational source registry: `docs/platform/source-registry-consumers.md`, kept in step by `tests/sources/test_registry_consumers.py`.
- [ ] Inventory legal instrument ledgers, manifests, DuckDB, public API, static pages, workflows and release consumers.
- [x] Map test coverage to each critical boundary: `docs/platform/test-coverage-boundaries.md` (measured 2026-12-21, total 90.3%); untested fail-closed checks in the registry, build gate and release verification now have tests.
- [ ] Characterize registry behavior and preserve existing runtime contract.
- [ ] Refresh main/PR/workflow state and record evidence.

**First investigation targets:** `src/arancel_mx/sources/registry.py`, `source_registry.json`, `legal_instruments.json`, `tests/sources/test_registry.py`, `.github/workflows/official-data-pipeline.yml`, `production-certification.yml`, package/API/site build scripts.

## P1: national Source Registry v2

**Status:** first contract slice merged in #433 (`b6a58a0`), isolated from the runtime; remaining acceptance work is open.  
**Scope:** new independent schema and catalogue. Do not replace or broaden `src/arancel_mx/sources/source_registry.json`.

**Acceptance:**
- [x] Versioned JSON Schema with strict required fields and rejection of unknown/invalid roles (#433, merged with CI green).
- [x] Stable ID fields for authority, source, collection and channel (#433; catalog migration still pending).
- [ ] Explicit legal/operational/statistical/discovery roles and authority-by-domain.
- [ ] Canonical URLs, HTTPS host allowlists, media types, expected universe, discovery method, cadence, terms/license, retention, fallback and coverage metadata.
- [x] Offline validator with actionable diagnostics and deterministic output (#433; runs in CI).
- [ ] Verified source fixtures for DOF, SNICE, SAT, Cámara de Diputados, VUCEM, INEGI and one sectoral authority. Do not label synthetic placeholders as official.
- [ ] Compatibility adapter mapping existing operational registry entries without changing their semantics.
- [x] Negative tests for duplicate IDs, invalid host/scheme, invalid role, malformed cadence, unknown fields and missing fallback (#433; runs in CI).
- [x] Add explicit negative tests for malformed nested JSON types and complete JSON Schema/validator parity (branch `claude/code-run-hm2y7y`, draft PR: 33 malformed-type cases plus structural parity of required fields, enums, ID patterns, closed objects and unique arrays; seven validator gaps closed).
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
- [ ] Versioned OpenAPI, stable HTML pages, search, feeds and bulk. (Static `/data/v1/openapi.json` and the DOF changes Atom feed are live since #435; DOF detections pending review are shown on `/changes`; effects API and bulk downloads pending.)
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
- [ ] Draft PR only; no merge/deploy/publication unless the owner explicitly asks for that merge.


## Documentation audit completed (2026-12-19)

- [x] Inventory all 83 Markdown files on main SHA `a8904e87c4b50b067a87ab96ea3bcfcaeb5cc71b`.
- [x] Review claims about product scope, source authority, workflow jobs, `no_change`, Pages, technical attestation and legal certification.
- [x] Correct the primary documentation on draft PR [#431](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/431).
- [ ] Wait for PR #431 CI to complete on its latest SHA.
- [x] Run automated relative-link/anchor validation: 83 files, 0 broken links or anchors (2026-12-20, scratch script; Markdown lint not run).
- [ ] Keep dated ADRs, RFCs, inventories and plans historical; do not rewrite them as current runtime facts.

Audit report: `docs/platform/MARKDOWN-AUDIT.md` on PR #431 branch. Refresh PR state and SHA before continuing.


## Product/frontend audit added (2026-12-19)

- [x] Cross-check the supplied site audit against maintained frontend source.
- [x] Confirm A-01: `/release-analytics` maps to generic `MarketingPage`, not an independent analytics surface.
- [x] Confirm A-02: all eight documentation cards share one generic description in `DocumentationPage`.
- [x] Confirm A-03: glossary heading declares ANAM consultation date 2026-08-19; count 189 source entries. Currency of individual definitions remains unverified.
- [x] Record evidence, confidence, severity, acceptance tests and browser limitations in `docs/platform/PRODUCT-AUDIT-2026-12-19.md` on PR #431.
- [x] Implement A-02 descriptions and route-level regression tests (merged in #434, `f61c148`).
- [x] Implement A-01 analytics from verified published diff reports only, with positive, empty, unavailable, tampered (SHA-256), count-mismatch, missing-manifest and external-path tests (merged in #434).
- [ ] Compare all 189 glossary entries against an archived official ANAM snapshot. Tooling done (`scripts/audit_glossary.py`, same branch): inventory shows 189 entries, 0 duplicates, 0 empty, no per-entry source, 15 definitions citing an instrument or date (e.g. PITEX, ECEX). Blocked: `www.anam.gob.mx` is not reachable from the agent environment, so no dated official capture exists yet.
- [x] Browser checks: Chromium route sweep (21 routes x desktop/phone) fixed overflow; axe-core 4.14.1 on 21 routes x light/dark found and fixed WCAG AA contrast and a label-in-name issue (0 violations on preview and production); Firefox/WebKit covered by CI `cross-browser`. Not run: offline and download checks.
- [ ] Two Ctrl+K palette E2E tests (`explorer.spec.mjs:777`, `:791`) and two in `nom-palette.spec.mjs` fail locally on `main` too with Chromium 1243 (pinned Playwright wants 1255); they pass in CI. Environmental until reproduced in CI.
- [x] Content-Security-Policy: staged Report-Only, verified on a preview (0 violations, control reported), then enforced; live in production since `f61c148`.
- [x] Main JS bundle reduced from 534 kB to 463 kB (173 to 147 kB gzip) by lazy-loading trade-context charts.

Latest PR #431 head after audit report and index updates: `09c88c5e38a44432fe9d1d251f14c6c174c574df`. CI run #50536936803 was queued at first lookup; jobs then appeared in progress/queued. Refresh exact SHA and jobs before declaring CI complete.


### Latest product audit and documentation CI state (2026-12-19)

- Product audit report: PR #431, `docs/platform/PRODUCT-AUDIT-2026-12-19.md`.
- PR #431 latest observed head: `e37dc946bee02d96d2918f2205d425982e27ac6e`.
- Prior CI run #50536936803: `api-runtime` failed because a test still expected the obsolete hosted-`/v1` retirement date `2027-01-31` and mismatched case for `Deprecation`; 91 passed, 1 failed.
- Corrected the test to require `2026-11-20` and lowercase `deprecation`. This correction is committed, but no new GitHub Actions run had appeared for the exact latest SHA at the latest lookup. Vercel check is failing with build-rate-limit, not an application build log.
- Do not call PR #431 green. Wait for CI on the latest SHA or diagnose why the workflow did not trigger.


## Trade-measure semantic parser correction (#560, 2026-12-30)

- [x] Fix origin extraction for `originarias del ...` and prevent two separate investigation clauses from being collapsed into one origin.
- [x] Preserve mixed antidumping/antisubsidy procedure labels and suppress a misleading single-origin value when scopes differ.
- [x] Distinguish RGCE Annex 10-only amendments from multi-annex amendments that happen to include Annex 10.
- [x] Preserve TIGIE + PROSEC + quota/multi-decree titles as multi-instrument amendments rather than selecting the first keyword.
- [x] Render secondary subject labels and bilingual scope warnings in the record-page component.
- [x] Add focused parser and E2E regression cases; update eight affected records in the generated JSON while preserving source hashes and fraction mappings.
- [ ] Obtain a complete CI run for the exact latest #560 head `d90cfe420b1121e8e86d5bfba97a18727b25662b`. Run 52711238856 was for an intermediate head and was cancelled; do not count it as validation.
- [ ] Run `scripts.build_trade_measures` from a clean environment against retained daily captures; compare output, counts, hashes and `byFraction` with the branch artifact.
- [ ] Expand semantic audit to all 103 titles: multiple instruments, multiple investigations, origins, dates/stages, RGCE annex lists, quotas and cross-references. Add source-backed fixtures for every new parser rule.
- [ ] Verify each high-impact classification against the original DOF publication and relevant transitory provisions. A title-level category is discovery metadata, not a legal determination.
- [ ] Keep #560 draft. No merge, release, deployment or legal publication without separate explicit authorization and completed gates.

## #560: CI final head y reconciliación de frontend (2026-12-30)

- [x] Ejecutar CI sobre el SHA final d90cfe420b1121e8e86d5bfba97a18727b25662b.
- [x] Confirmar 4 jobs exitosos: OCR integration, official sources, API runtime y cross-browser.
- [x] Identificar fallo concreto en browser-smoke: build limpio genera nuevos assets estáticos que no coinciden con los assets rastreados.
- [ ] Esperar a que termine el job test; registrar su conclusión y resumen real.
- [ ] Reconciliar los 5 commits de divergencia con main sin descartar cambios de #560.
- [ ] Con Node 22 y lockfile: npm ci; npm run build:frontend; comprobar git status --porcelain -- src/arancel_mx/api/static/site.
- [ ] Inspeccionar cada archivo generado: altas, bajas, HTML entrypoints, hashes, imports entre chunks, CSS, JSON y rutas.
- [ ] Commit de assets reproducidos en la rama existente #560; no crear otro PR.
- [ ] Repetir CI hasta que todos los jobs requeridos estén completos y exitosos. No relajar el gate.
- [ ] Repetir tests de parser, E2E y auditoría estructural después de la regeneración.
- [ ] Mantener #560 draft; no merge, deploy ni publicación jurídica.


## DOF 5780168: scope and evidence granularity

- [x] Read the official DOF publication directly and compare the text with the current 5780168 record.
- [x] Confirm the record currently aggregates 35 tariff fractions without paragraph-level provenance.
- [x] Record that the official resolution distinguishes antidumping and antisubsidy modalities, product exclusions, customs regimes and Rule Eight/Chapter 98.
- [ ] Introduce per-mention evidence records: publication_id, paragraph locator, exact text span, tariff code, modality, product scope, origin, customs regime, Rule Eight flag and mention/applicability relation.
- [ ] Preserve source-specific fraction groups instead of one undifferentiated array.
- [ ] Extract product descriptions and explicit exclusions as structured conditions, with source locators.
- [ ] Model "o por cualquier otra" as a source-backed open-ended scope clause, not as an automatically expanded list or a blanket applicability assertion.
- [ ] Add negative tests: a cited tariff code alone must never become an applies_to relation; an unresolved catch-all clause must not expand into tariff lines.
- [ ] Add record-level evidence UI that shows paragraph and original DOF link for every relationship.
- [ ] Keep all unresolved scope conditions out of compliance conclusions until independently reviewed.

## #560: etiqueta de remedios comerciales

- [x] Reemplazar el tipo engañoso `countervailing_duty` por `trade_remedy` en 60 registros de procedimientos y avisos.
- [x] Cambiar la etiqueta UI a «Remedio comercial» / «Trade remedy» y mantener visibles procedimiento y etapa.
- [x] Añadir regresión E2E: 60 registros neutrales, todos con procedimiento y cero usos del tipo anterior.
- [x] Verificar integridad estructural y el índice inverso después del cambio.
- [ ] Validar ejecución de tests y CI en el nuevo head 792faf249f3fa8c1180aa204d18cd74dcf1ddea4.
- [ ] Auditar si la distinción entre investigación, examen de vigencia, revisión, resolución final y aviso necesita subtipos estructurados separados, sin inferir imposición o vigencia de una cuota a partir del título.

## DOF 5780168: NICO, producto y exclusiones expresas

- [x] Detectar en lectura directa que el punto 42(c) enumera exclusiones específicas por fracción + NICO.
- [x] Detectar exclusiones de producto por propiedades del acero y exclusiones de operaciones bajo Regla Octava.
- [x] Confirmar que el registro actual solo guarda códigos de 8 dígitos y no modela NICO ni exclusiones.
- [ ] Añadir nivel de código 10 dígitos (fracción + NICO) sin perder compatibilidad con el nivel de 8 dígitos.
- [ ] Crear relaciones positivas y negativas por alcance: included, excluded, mentioned, unresolved.
- [ ] Modelar condiciones de producto: espesor, tipo de acero, aleación, revestimiento, forma/presentación y características materiales.
- [ ] Modelar condiciones de régimen y Regla Octava con evidencia y localizador.
- [ ] Añadir pruebas que comprueben que una exclusión NICO no se propaga a todos los NICO de la fracción ni que una mención general anula una exclusión específica.
- [ ] Añadir pruebas para la cláusula «o por cualquier otra»: no expandir a fracciones no listadas sin interpretación y evidencia explícita.
- [ ] Mostrar al usuario por qué una coincidencia se considera mención, inclusión, exclusión o pendiente; nunca mostrar una mención como una medida aplicable.

## 2026-12-30: latest observed #560 head update

- A follow-up commit `562c4eecdd42587e0a6f1286f40b7014f134577f` was observed after the trade-remedy relabeling. Its diff updates the E2E expectation for note 5797809 to `trade_remedy` and asserts its stage is `final`.
- Latest PR head is now `562c4eecdd42587e0a6f1286f40b7014f134577f`; new CI run `52712777386` was queued at last inspection. Earlier run `52712552169` had browser-smoke fail on static-asset drift; other jobs were not all complete. Re-check the new run before claiming validation.
- Latest structural read still shows 103 measures, 60 `trade_remedy`, zero old `countervailing_duty`, and `certified: false`.

## #560 follow-up after DOF scope review

- [x] Confirm 5780168 is an initiation, not a final duty imposition; retain `trade_remedy` + `stage= inicio`.
- [x] Fix the contradictory E2E expected kind for final antidumping note 5797809; expect `trade_remedy` and stage `final`.
- [x] Add unit test for mixed antidumping/antisubsidy initiation semantics.
- [ ] Obtain full CI on latest head `2780ad5c9b7974016d3e6d627940bba45e1b64b0`.
- [ ] Reconcile branch with main (last observed 5 commits behind).
- [ ] Regenerate static assets with locked Node/npm build and inspect complete diff.
- [ ] Add per-paragraph evidence scopes for note 5780168 and tests preventing mentions from being interpreted as applicability.

### Latest moving head / CI 52712845119

- Latest PR head at 2026-12-30 08:34Z: `2780ad5c9b7974016d3e6d627940bba45e1b64b0`, title “Test mixed trade remedy initiation stage semantics”. It adds a unit regression for the mixed antidumping/antisubsidy initiation in note 5780168.
- CI run `52712845119` is in progress; browser-smoke has already failed again on the generated static asset consistency gate. At last inspection, OCR integration, test, cross-browser, API runtime and official-sources were still running.
- Branch comparison: 15 commits ahead, 5 behind main. PR #560 remains draft, 41 changed files, not merged. Do not infer the other jobs' results until completed.

## #560: latest scope-evidence increment (2026-12-30)

- [x] Add a separate source-backed evidence ledger for DOF note 5780168.
- [x] Separate 35 aggregate mentions from 29 explicit point-776 codes (14 TIGIE + 15 Rule Eight).
- [x] Record four tariff fractions expressly outside the investigation in point 43.
- [x] Record NICO-only exclusions from point 42(c), including exclusions under 7225.50.91 without excluding the whole fraction.
- [x] Preserve the “o por cualquier otra” clause without expanding it into unlisted codes.
- [x] Add E2E assertions for the evidence ledger and non-inference rules.
- [ ] Run the new E2E assertions and full CI on head f255535756aaf81b513a889d947362d9ff9ea081 via workflow_dispatch; current connector did not return a run for this head.
- [ ] Render the curated evidence ledger in the UI with paragraph links, separate included/excluded/mentioned/unresolved relations and clear non-certification language.
- [ ] Extend the evidence model to preserve the exact NICO, product description, material conditions, customs regime and Rule Eight relation per source paragraph.
- [ ] Add negative tests: fraction mention does not imply applicability; NICO exclusion does not spread to all NICO; catch-all clause does not auto-expand.
- [ ] Reconcile #560 with the five newer main commits (CI, OCR, DOF ledger, legal-shadow, release publish) without force-push or loss of work.
- [ ] Rebuild static frontend under Node 22 with npm ci; inspect all generated changes and rerun the strict asset gate.
- [ ] Keep #560 draft. No merge, release, deployment, certification or new PR.

## #560: reconcile with main and validate current head

- [x] Integrate five newer main commits into bot/trade-measures with merge commit 587a22c74b2ba08c2edc8bb28b04036670c16476.
- [x] Verify no overlapping changed file paths between main and #560 from the common merge base.
- [x] Confirm feature branch is 17 commits ahead and 0 behind main.
- [ ] Run full CI on merge head 587a22c74b2ba08c2edc8bb28b04036670c16476; no run was returned by the connector.
- [ ] Resolve static-asset drift with Node 22 and locked npm dependencies; inspect full generated diff and keep strict gate.
- [ ] Execute new E2E test for paragraph-level evidence ledger and the complete test suite.
- [ ] Render the evidence ledger in the frontend with paragraph-level citations and explicit relation labels.
- [ ] Replay the builder against retained daily DOF captures and compare full output, including byFraction.
- [ ] Keep #560 draft. No merge into main, release, deployment or certification.

## #560: Rule Eight exclusions follow-up

- [x] Add paragraph 42(e) locator to the evidence ledger for note 5780168.
- [x] Preserve 11 description terms that exclude certain Rule Eight operations.
- [x] Add E2E assertions for the Rule Eight exclusions.
- [ ] Execute E2E and full CI on current head 7d8a53f78488a01c49453e1d46dd4e830db8d2c3.
- [ ] Render the evidence ledger in the UI.
- [ ] Resolve static asset drift and verify strict build cleanliness.
- [ ] Keep PR #560 draft; no merge into main, deploy, release or certification.


## #560: latest verification and deletion audit (2026-12-30)

- [x] Recheck live main, feature and docs refs.
- [x] Audit PR file statuses: no source component, test file or trade-measures source dataset deleted; one old content-hashed JS bundle is replaced by its newer bundle.
- [x] Inspect browser-smoke logs: Node 22.24.0/npm 10.9.9, npm ci succeeds, Vite build succeeds, strict static-output cleanliness check fails.
- [x] Refresh PR #560 description with CI run 52714005613.
- [ ] Wait for Python test job in run 52714005613 and inspect its final result.
- [ ] Regenerate static assets locally with locked Node/npm; inspect all generated file changes and verify every HTML/JS/CSS reference.
- [ ] Investigate classic-script and missing site-brand.css build warnings.
- [ ] Render paragraph-level scope evidence in the UI only after the static build is clean.
- [ ] Keep PR #560 draft; no merge, release, deployment or certification.


## #560: CI run 52714005613 final status

- [x] Test job passed, including the new evidence-ledger E2E assertions.
- [x] Official source checks passed.
- [x] API runtime passed.
- [x] OCR integration passed.
- [x] Cross-browser passed.
- [ ] Browser smoke asset consistency gate: still failing because build output differs from committed static output.
- [ ] Regenerate and review static assets using Node 22.24.0 / npm 10.9.9 and locked npm dependencies.
- [ ] Verify all generated HTML references, JS imports, CSS links, and stale/orphan asset cleanup.
- [ ] Keep PR #560 draft; no merge, release, deployment or certification.
