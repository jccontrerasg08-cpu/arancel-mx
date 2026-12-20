// Release analytics: audits the published release and its precomputed comparison against the static manifest.
// Pure functions plus one loader so the node tests can exercise every failure mode without a browser.
//
// What it can and cannot claim:
// - The static API publishes exactly one comparison: the current release against the release right before it
//   (src/arancel_mx/diff_pages.py). Any other pair needs `arancel-mx data diff`, so the page says so instead of
//   inventing a selector for pairs that do not exist.
// - Every figure shown is counted from the published report itself; declared counts are only compared with it.
// - A passing audit means the artifacts are internally consistent and match their manifest. It is not a legal
//   certification and says nothing about whether the DOF instruments behind the release are complete.

import { indexProblems, RELEASE_DIFF_EVENTS, reportProblems } from './release-diff.js';

export const LEVELS = ['hs2', 'hs4', 'hs6', 'fraccion8', 'nico10'];

// Data changes alter the content of a record that exists on both sides; coverage changes alter which records exist.
export const EVENT_KIND = {
  row_added: 'coverage',
  row_removed: 'coverage',
  description_changed: 'data',
  igi_changed: 'data',
  ige_changed: 'data',
  unit_changed: 'data',
  hierarchy_changed: 'data',
};

// Bilingual labels of every check id this module can emit.
export const CHECK_LABELS = {
  meta_release_verified: ['La release actual está verificada (meta.json)', 'The current release is verified (meta.json)'],
  meta_structural_valid: ['La release actual pasó la validación estructural', 'The current release passed structural validation'],
  manifest_published: ['El manifiesto de la release está publicado y es legible', 'The release manifest is published and readable'],
  manifest_identity: ['El manifiesto corresponde a la misma release que meta.json', 'The manifest belongs to the same release as meta.json'],
  index_published: ['El índice de comparaciones es JSON legible', 'The comparison index is readable JSON'],
  report_published: ['El reporte de comparación está publicado y es JSON legible', 'The comparison report is published and readable JSON'],
  index_target_current: ['La comparación termina en la release publicada', 'The comparison ends at the published release'],
  index_unsupported: ['El índice usa la política release-diff-pages-v1', 'The index uses the release-diff-pages-v1 policy'],
  index_latest_missing: ['El índice apunta a una comparación existente', 'The index points to an existing comparison'],
  index_pair_invalid: ['El par de versiones es válido y ordenado', 'The version pair is valid and ordered'],
  index_target_mismatch: ['La entrada del índice coincide con su destino', 'The index entry matches its target'],
  index_path_invalid: ['La ruta del reporte es la esperada', 'The report path is the expected one'],
  index_not_verified: ['El índice declara instantáneas verificadas', 'The index declares verified snapshots'],
  report_unsupported: ['El reporte usa la política release-diff-v1', 'The report uses the release-diff-v1 policy'],
  report_not_verified: ['El reporte declara instantáneas verificadas', 'The report declares verified snapshots'],
  report_identity_mismatch: ['Las versiones del reporte coinciden con el índice', 'The report versions match the index'],
  report_side_unverified: ['Ambas releases comparadas están verificadas', 'Both compared releases are verified'],
  report_changes_missing: ['El reporte contiene la lista de cambios', 'The report contains the list of changes'],
  report_count_mismatch: ['El total de cambios coincide en índice, conteo y lista', 'The change total matches in index, counts and list'],
  report_change_malformed: ['Cada cambio tiene código, tipo y valores válidos', 'Every change has a valid code, type and values'],
  manifest_lists_index: ['El manifiesto registra el índice de comparaciones', 'The manifest records the comparison index'],
  manifest_index_sha256: ['El SHA-256 del índice coincide con el manifiesto', 'The index SHA-256 matches the manifest'],
  manifest_lists_report: ['El manifiesto registra el reporte de comparación', 'The manifest records the comparison report'],
  manifest_report_sha256: ['El SHA-256 del reporte coincide con el manifiesto', 'The report SHA-256 matches the manifest'],
  declared_by_event: ['Los conteos por tipo declarados coinciden con los cambios', 'The declared counts by type match the changes'],
  declared_by_level: ['Los conteos por nivel declarados coinciden con los cambios', 'The declared counts by level match the changes'],
  declared_auxiliary: ['El índice describe igual las tablas auxiliares que el reporte', 'The index describes the auxiliary tables like the report'],
};

const tally = (items, key) => {
  const counts = {};
  for (const item of items) counts[key(item)] = (counts[key(item)] || 0) + 1;
  return counts;
};

// Declared maps may list zero counts for absent keys; only non-zero entries must match.
const sameCounts = (declared, computed) => {
  if (!declared || typeof declared !== 'object') return false;
  const keys = new Set([...Object.keys(declared), ...Object.keys(computed)]);
  return [...keys].every((key) => (declared[key] || 0) === (computed[key] || 0));
};

export async function sha256Hex(bytes) {
  const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** Aggregates computed from the report's own change list (never from declared counts). */
export function summarizeChanges(report) {
  const changes = Array.isArray(report?.changes) ? report.changes : [];
  const byEvent = tally(changes, (change) => change.event);
  const byLevel = tally(changes.filter((change) => change.level), (change) => change.level);
  const byChapter = Object.entries(tally(changes, (change) => String(change.code).slice(0, 2)))
    .map(([chapter, count]) => ({ chapter, count }))
    .sort((a, b) => b.count - a.count || a.chapter.localeCompare(b.chapter));
  const byKind = { data: 0, coverage: 0 };
  for (const change of changes) byKind[EVENT_KIND[change.event] || 'data'] += 1;
  const counts = report?.counts || {};
  const rows = Number.isInteger(counts.rows_from) && Number.isInteger(counts.rows_to)
    ? { from: counts.rows_from, to: counts.rows_to, delta: counts.rows_to - counts.rows_from }
    : null;
  const auxiliary = Object.entries(report?.auxiliary || {}).map(([table, result]) => ({
    table,
    status: result?.status === 'compared' ? 'compared' : 'not_compared',
    changes: Array.isArray(result?.changes) ? result.changes.length : 0,
    reason: typeof result?.reason === 'string' ? result.reason : '',
  }));
  const provenance = ['from', 'to'].map((side) => ({
    side,
    version: report?.[side]?.dataset_version ?? null,
    verified: report?.[side]?.release_verified === true,
    digest: report?.[side]?.github_digest_state ?? null,
  }));
  return { total: changes.length, byEvent, byLevel, byChapter, byKind, rows, auxiliary, provenance };
}

/**
 * Every check that can be evaluated from what was fetched. Each entry is `{ id, status }` with status
 * pass, fail or skip (skip: an earlier failure made the check meaningless, e.g. no report to hash).
 */
export function auditRelease({ meta, manifest, index, indexStatus = index ? 'ok' : 'missing', entry, report, reportStatus = report ? 'ok' : 'not_requested', indexSha, reportSha }) {
  const checks = [];
  const add = (id, ok) => checks.push({ id, status: ok === null ? 'skip' : ok ? 'pass' : 'fail' });

  add('meta_release_verified', meta ? meta.release_verified === true : null);
  add('meta_structural_valid', meta ? meta.structural_valid === true : null);
  // Without the manifest no artifact can be checked against its SHA-256, so its absence fails closed.
  add('manifest_published', Boolean(manifest));
  add('manifest_identity', meta && manifest ? manifest.dataset_version === meta.dataset_version && manifest.dataset_tag === meta.dataset_tag : null);
  // An unpublished index (404) is an empty state, not a failure; an unreadable one is a failure.
  add('index_published', indexStatus === 'missing' ? null : Boolean(index));
  if (!index) return checks;

  const files = manifest?.files || {};
  add('manifest_lists_index', manifest ? Boolean(files['diffs/index.json']) : null);
  add('manifest_index_sha256', files['diffs/index.json'] && indexSha ? files['diffs/index.json'].sha256 === indexSha : null);
  add('index_target_current', meta ? index.to === meta.dataset_version : null);
  if (index.latest === null && Array.isArray(index.diffs) && index.diffs.length === 0) return checks;

  const pairProblems = new Set(indexProblems(index));
  for (const id of ['index_unsupported', 'index_latest_missing', 'index_pair_invalid', 'index_target_mismatch', 'index_path_invalid', 'index_not_verified']) {
    add(id, !pairProblems.has(id));
  }
  if (!entry) return checks;

  add('manifest_lists_report', manifest ? Boolean(files[entry.path]) : null);
  add('manifest_report_sha256', files[entry.path] && reportSha ? files[entry.path].sha256 === reportSha : null);
  add('report_published', reportStatus === 'not_requested' ? null : Boolean(report));
  if (!report) return checks;

  const problems = new Set(reportProblems(entry, report));
  for (const id of ['report_unsupported', 'report_not_verified', 'report_identity_mismatch', 'report_side_unverified', 'report_changes_missing', 'report_count_mismatch', 'report_change_malformed']) {
    add(id, !problems.has(id));
  }
  if (!Array.isArray(report.changes)) return checks;

  const summary = summarizeChanges(report);
  add('declared_by_event', report.counts?.by_event || entry.by_event
    ? [report.counts?.by_event, entry.by_event].filter(Boolean).every((declared) => sameCounts(declared, summary.byEvent))
    : null);
  const levelled = report.changes.every((change) => typeof change.level === 'string');
  add('declared_by_level', report.counts?.by_level && levelled ? sameCounts(report.counts.by_level, summary.byLevel) : null);
  add('declared_auxiliary', entry.auxiliary && report.auxiliary
    ? summary.auxiliary.every(({ table, status, changes }) => entry.auxiliary[table]?.status === (report.auxiliary[table]?.status) && entry.auxiliary[table]?.changes === changes && (status === 'compared' || changes === 0))
      && Object.keys(entry.auxiliary).every((table) => Object.hasOwn(report.auxiliary, table))
    : null);
  return checks;
}

async function fetchJson(base, file, { signal, fetchImpl }) {
  const response = await fetchImpl(`${base}/${file}`, { signal });
  if (response.status === 404) return { status: 'missing' };
  if (!response.ok) throw new Error(`${file} request failed (${response.status})`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  let body;
  try {
    body = JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    return { status: 'malformed' };
  }
  return { status: 'ok', body, bytes };
}

/**
 * Fetch meta.json, manifest.json, the diff index and its report, then audit them.
 * Returns `{ kind: 'ready', ... }` even when checks fail, so the page can show which check failed; it throws only
 * when the release identity itself (meta.json) cannot be read.
 */
export async function loadReleaseAnalytics(base, { signal, fetchImpl = fetch } = {}) {
  const options = { signal, fetchImpl };
  const [meta, manifest, index] = await Promise.all([
    fetchJson(base, 'meta.json', options),
    fetchJson(base, 'manifest.json', options).catch(() => ({ status: 'error' })),
    fetchJson(base, 'diffs/index.json', options),
  ]);
  if (meta.status !== 'ok') throw new Error('Release metadata unavailable');

  const result = {
    kind: 'ready',
    meta: meta.body,
    manifest: manifest.status === 'ok' ? manifest.body : null,
    manifestStatus: manifest.status,
    index: index.status === 'ok' ? index.body : null,
    indexStatus: index.status,
    entry: null,
    report: null,
    reportStatus: 'not_requested',
  };
  const indexSha = index.status === 'ok' ? await sha256Hex(index.bytes) : null;
  let reportSha = null;

  const published = result.index;
  if (published && !(published.latest === null && Array.isArray(published.diffs) && published.diffs.length === 0)) {
    const entry = Array.isArray(published.diffs) ? published.diffs.find((item) => item?.path === published.latest) : null;
    // The path is only requested when it is the expected relative file, never an arbitrary URL.
    if (entry && indexProblems(published).length === 0) {
      result.entry = entry;
      const report = await fetchJson(base, entry.path, options);
      result.reportStatus = report.status;
      if (report.status === 'ok') {
        result.report = report.body;
        reportSha = await sha256Hex(report.bytes);
      }
    }
  }

  result.checks = auditRelease({ ...result, indexSha, reportSha });
  result.summary = result.report && result.checks.every((check) => check.status !== 'fail') ? summarizeChanges(result.report) : null;
  result.verdict = verdict(result);
  return result;
}

/** One word for the whole page: verified, empty (no comparison published), inconsistent. */
export function verdict({ checks, index, indexStatus }) {
  if (checks.some((check) => check.status === 'fail')) return 'inconsistent';
  if (indexStatus === 'missing' || !index || (index.latest === null && index.diffs?.length === 0)) return 'empty';
  return 'verified';
}

export { RELEASE_DIFF_EVENTS };
