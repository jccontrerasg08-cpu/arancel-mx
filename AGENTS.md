# Repository-wide instructions for AI agents

These rules apply to every AI coding agent, automation, and human contributor working in this repository. Read this file and `docs/platform/AI-HANDOFF.md` before acting.

## Mission
Maintain `arancel-mx` as a reliable, reproducible Mexican LIGIE/NICO data product while incrementally building the broader national foreign-trade legislation and data platform described in `docs/platform/`. Do not confuse the current tariff product with the proposed national platform.

## Required operating loop
1. Refresh the actual repository state: default branch SHA, working branch, open PRs, diffs, CI/checks, workflow runs, release/deployment status where available.
2. Read project documentation and local instructions for touched paths. Never rely only on chat history, stale task summaries, or previous agent claims.
3. Choose one bounded work item from `docs/platform/WORK-QUEUE.md`. State acceptance criteria, invariants, risk, and verification before editing.
4. Characterize current behavior. Make the smallest coherent change and add regression tests.
5. Run focused offline tests first, then broader relevant tests and CI. Record exact commands and outcomes. Never report a test as passed unless it ran and exited successfully.
6. Inspect the complete diff for unrelated changes, secrets, personal data, license issues, security flaws, and compatibility regressions.
7. Update the handoff and queue, and put in the PR description the date/time UTC, base/head SHA, changes, evidence, unresolved risks, and one next action. User-visible changes also go in `CHANGELOG.md`.
8. Use a dedicated branch and draft PR. Reuse an existing PR when appropriate. Avoid duplicate PRs and keep no more than 2-3 active work PRs.

## Non-negotiable safety boundaries
- Never commit directly to `main`, force-push, rewrite history, or overwrite another contributor's work.
- Never merge, publish a release/package/dataset, deploy, change production settings, secrets, permissions, domains, billing, or infrastructure unless separately and explicitly authorized.
- Keep legal-change publication fail-closed for both `built` and `no_change`, and at every Pages, API, and release promotion boundary.
- Never infer legal validity, effective dates, baselines, source coverage, extraction completeness, or absence of a measure from an empty search result.
- Treat ambiguous or unsupported legal operations as `UNKNOWN`/quarantined. Do not let an LLM act as legal authority or tariff classifier.
- Do not activate a new source merely because it appears in a registry. Require authority/role, terms and redistribution review, fixture, coverage definition, extraction validation, reconciliation, and approval.
- Preserve the last known-good public release when sources fail.
- Publish a package version only with its `pkg-vX.Y.Z` tag. Never create a GitHub Release for a `pkg-v*` tag: GitHub Releases are reserved for `data-*`, and the README's `releases/latest/download/...` links break (HTTP 404) when an empty release becomes the latest one.
- Do not expose secrets, tokens, credentials, PII, customer files, private logs, or case records. Never commit real personal or confidential data.
- Respect official-source terms, licensing, robots/rate limits, and host allowlists. Network fetches must be bounded and safe.

## Engineering preferences
- Prefer GitHub-first/static-first and existing project patterns. Add infrastructure only after measuring a concrete need.
- Keep the existing LIGIE/NICO registry contract compatible. The operational `src/arancel_mx/sources/source_registry.json` is not the national source catalogue.
- Prefer deterministic parsers, typed operations, immutable originals, content hashes, append-only evidence, reproducible replay, and explicit coverage states.
- No broad refactors, speculative abstractions, redundant workflows, or dependency additions without a demonstrated requirement.
- Read `CONTRIBUTING.md`, `SECURITY.md`, relevant tests, and the applicable docs before modifying code.

## Definition of verified
A claim is verified only when supported by current repository data, a successful command/check, an official source capture, or a reviewed artifact. Clearly label everything else as proposed, inferred, pending, blocked, or unverified.

## Required completion report
Report: outcome; branch/PR/commit; files changed; tests and exact results; CI status; risks/blockers; what was deliberately not changed; next action. Never claim nationwide coverage or legal correctness without collection-level evidence and independent review.
