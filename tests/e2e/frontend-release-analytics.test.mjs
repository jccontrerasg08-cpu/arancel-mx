import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';

import { auditRelease, loadReleaseAnalytics, sha256Hex, summarizeChanges, verdict } from '../../frontend/src/release-analytics.js';

const from = '2026.08.15';
const to = '2026.11.20';
const path = `diffs/${from}--${to}.json`;
const changes = [
  { code: '01012101', level: 'fraccion8', event: 'igi_changed', old_value: '0', new_value: '10' },
  { code: '0101210101', level: 'nico10', event: 'row_added', old_value: null, new_value: 'Reproductores' },
  { code: '85171301', level: 'fraccion8', event: 'row_removed', old_value: 'Teléfonos', new_value: null },
];

const dump = (value) => `${JSON.stringify(value)}\n`;
const sha = (text) => createHash('sha256').update(text).digest('hex');

function tree({ reportChanges = changes, indexChanges = reportChanges.length, byEvent, metaVersion = to, verified = true, tamperReport = false, index: indexOverride, omit = [] } = {}) {
  const counted = {};
  for (const change of reportChanges) counted[change.event] = (counted[change.event] || 0) + 1;
  const report = {
    policy_version: 'release-diff-v1',
    comparison_status: 'verified_snapshots',
    from: { dataset_version: from, release_verified: true, github_digest_state: 'verified' },
    to: { dataset_version: to, release_verified: verified, github_digest_state: 'verified' },
    counts: { rows_from: 100, rows_to: 101, changes: reportChanges.length, by_event: byEvent || counted, by_level: { fraccion8: reportChanges.filter((c) => c.level === 'fraccion8').length, nico10: reportChanges.filter((c) => c.level === 'nico10').length } },
    changes: reportChanges,
    auxiliary: { nom: { status: 'not_compared', reason: 'view not present', changes: [] }, national_notes: { status: 'compared', changes: [{}] } },
  };
  const index = indexOverride || {
    policy_version: 'release-diff-pages-v1',
    to,
    latest: path,
    diffs: [{ from, to, path, comparison_status: 'verified_snapshots', changes: indexChanges, by_event: counted, auxiliary: { nom: { status: 'not_compared', changes: 0 }, national_notes: { status: 'compared', changes: 1 } } }],
  };
  const files = { 'meta.json': dump({ dataset_tag: `data-${metaVersion}`, dataset_version: metaVersion, release_verified: true, structural_valid: true, schema_version: '2' }) };
  files['diffs/index.json'] = dump(index);
  files[path] = dump(report);
  const manifestFiles = Object.fromEntries(Object.entries(files).filter(([name]) => name !== 'meta.json').map(([name, text]) => [name, { bytes: text.length, sha256: sha(text) }]));
  if (tamperReport) files[path] = dump({ ...report, note: 'edited after publication' });
  files['manifest.json'] = dump({ dataset_tag: `data-${metaVersion}`, dataset_version: metaVersion, generated_at: '2026-11-20T00:00:00+00:00', files: manifestFiles });
  for (const name of omit) delete files[name];
  return files;
}

function serve(files) {
  const urls = [];
  const fetchImpl = async (url) => {
    urls.push(url);
    const name = url.replace('/data/v1/', '');
    return Object.hasOwn(files, name) ? new Response(files[name]) : new Response(null, { status: 404 });
  };
  return { fetchImpl, urls };
}

const failed = (result) => result.checks.filter((check) => check.status === 'fail').map((check) => check.id).sort();

test('sha256Hex matches node crypto', async () => {
  assert.equal(await sha256Hex(new TextEncoder().encode('abc')), sha('abc'));
});

test('a consistent published pair is verified and summarized from the change list', async () => {
  const result = await loadReleaseAnalytics('/data/v1', serve(tree()));
  assert.deepEqual(failed(result), []);
  assert.equal(result.verdict, 'verified');
  assert.equal(result.summary.total, 3);
  assert.deepEqual(result.summary.byKind, { data: 1, coverage: 2 });
  assert.deepEqual(result.summary.byChapter, [{ chapter: '01', count: 2 }, { chapter: '85', count: 1 }]);
  assert.deepEqual(result.summary.rows, { from: 100, to: 101, delta: 1 });
  assert.equal(result.summary.auxiliary.find((row) => row.table === 'nom').reason, 'view not present');
  for (const id of ['manifest_index_sha256', 'manifest_report_sha256', 'declared_by_event', 'declared_by_level', 'declared_auxiliary']) {
    assert.equal(result.checks.find((check) => check.id === id)?.status, 'pass', id);
  }
});

test('a verified empty comparison stays verified with zero changes', async () => {
  const result = await loadReleaseAnalytics('/data/v1', serve(tree({ reportChanges: [] })));
  assert.equal(result.verdict, 'verified');
  assert.equal(result.summary.total, 0);
});

test('an unpublished index and an index without a pair are empty states, not failures', async () => {
  const missing = await loadReleaseAnalytics('/data/v1', serve(tree({ omit: ['diffs/index.json'] })));
  assert.equal(missing.verdict, 'empty');
  assert.equal(missing.summary, null);
  const none = await loadReleaseAnalytics('/data/v1', serve(tree({ index: { policy_version: 'release-diff-pages-v1', to, latest: null, diffs: [], reason: 'no earlier published release' } })));
  assert.equal(none.verdict, 'empty');
  assert.equal(none.index.reason, 'no earlier published release');
});

test('a report whose bytes differ from the manifest is inconsistent and withholds figures', async () => {
  const result = await loadReleaseAnalytics('/data/v1', serve(tree({ tamperReport: true })));
  assert.deepEqual(failed(result), ['manifest_report_sha256']);
  assert.equal(result.verdict, 'inconsistent');
  assert.equal(result.summary, null);
});

test('declared counts that disagree with the artifact are reported', async () => {
  const result = await loadReleaseAnalytics('/data/v1', serve(tree({ byEvent: { igi_changed: 3 } })));
  assert.ok(failed(result).includes('declared_by_event'));
  const count = await loadReleaseAnalytics('/data/v1', serve(tree({ indexChanges: 99 })));
  assert.ok(failed(count).includes('report_count_mismatch'));
});

test('a comparison that does not end at the published release, or with an unverified side, fails', async () => {
  assert.ok(failed(await loadReleaseAnalytics('/data/v1', serve(tree({ metaVersion: '2026.12.01' })))).includes('index_target_current'));
  assert.ok(failed(await loadReleaseAnalytics('/data/v1', serve(tree({ verified: false })))).includes('report_side_unverified'));
});

test('a missing report or manifest entry is a failure, and external paths are never requested', async () => {
  const noReport = await loadReleaseAnalytics('/data/v1', serve(tree({ omit: [path] })));
  assert.ok(failed(noReport).includes('report_published'));
  const external = tree({ index: { policy_version: 'release-diff-pages-v1', to, latest: 'https://example.invalid/x.json', diffs: [{ from, to, path: 'https://example.invalid/x.json', comparison_status: 'verified_snapshots', changes: 0 }] } });
  const served = serve(external);
  const result = await loadReleaseAnalytics('/data/v1', served);
  assert.ok(failed(result).includes('index_path_invalid'));
  assert.ok(served.urls.every((url) => url.startsWith('/data/v1/')));
});

test('an unreadable meta.json is an error, a missing manifest fails closed', async () => {
  await assert.rejects(loadReleaseAnalytics('/data/v1', serve(tree({ omit: ['meta.json'] }))));
  const result = await loadReleaseAnalytics('/data/v1', serve(tree({ omit: ['manifest.json'] })));
  assert.equal(result.manifest, null);
  assert.equal(result.checks.find((check) => check.id === 'manifest_report_sha256').status, 'skip');
  assert.ok(failed(result).includes('manifest_published'));
  assert.equal(result.verdict, 'inconsistent');
});

test('pure helpers tolerate absent inputs', () => {
  assert.equal(summarizeChanges(null).total, 0);
  assert.equal(verdict({ checks: [], index: null, indexStatus: 'missing' }), 'empty');
  assert.deepEqual(auditRelease({ meta: null, manifest: null, index: null }).map((check) => check.status), ['skip', 'skip', 'fail', 'skip', 'skip']);
});
