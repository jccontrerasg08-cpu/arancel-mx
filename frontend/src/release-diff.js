const VERSION = /^\d{4}\.\d{2}\.\d{2}(?:\.r(?!0000)\d{4})?$/u;
const CODE = /^(?:\d{2}){1,5}$/u;
const VERIFIED = 'verified_snapshots';

export const RELEASE_DIFF_EVENTS = {
  row_added: ['Alta', 'Added'],
  row_removed: ['Baja', 'Removed'],
  description_changed: ['Descripción', 'Description'],
  igi_changed: ['IGI', 'Import duty'],
  ige_changed: ['IGE', 'Export duty'],
  unit_changed: ['Unidad de medida', 'Unit of measure'],
  hierarchy_changed: ['Jerarquía', 'Hierarchy'],
};

const isValue = (value) => value === null || typeof value === 'string' || Number.isFinite(value);

export const isReleaseVersion = (value) => typeof value === 'string' && VERSION.test(value);

// Validation is expressed as lists of problem ids so the data page (which only needs pass/fail) and the release
// analytics page (which shows every failed check) share one definition of a consistent published comparison.

/** Problems of the published index entry; an empty list means the pair may be requested. */
export function indexProblems(index) {
  if (index?.policy_version !== 'release-diff-pages-v1' || !Array.isArray(index.diffs)) return ['index_unsupported'];
  const entry = index.diffs.find((item) => item?.path === index.latest);
  const { from, to, path } = entry || {};
  const problems = [];
  if (!entry) problems.push('index_latest_missing');
  if (!isReleaseVersion(from) || !isReleaseVersion(to) || from >= to) problems.push('index_pair_invalid');
  if (to !== index.to) problems.push('index_target_mismatch');
  if (path !== `diffs/${from}--${to}.json`) problems.push('index_path_invalid');
  if (entry?.comparison_status !== VERIFIED) problems.push('index_not_verified');
  return problems;
}

/** Problems of a published report against its index entry; an empty list means it can be shown as verified. */
export function reportProblems(entry, report) {
  if (report?.policy_version !== 'release-diff-v1') return ['report_unsupported'];
  const problems = [];
  if (report.comparison_status !== VERIFIED) problems.push('report_not_verified');
  if (report.from?.dataset_version !== entry.from || report.to?.dataset_version !== entry.to) problems.push('report_identity_mismatch');
  if (report.from?.release_verified !== true || report.to?.release_verified !== true) problems.push('report_side_unverified');
  if (!Array.isArray(report.changes)) return [...problems, 'report_changes_missing'];
  if (report.changes.length !== entry.changes || report.changes.length !== report.counts?.changes) problems.push('report_count_mismatch');
  if (report.changes.some((change) => typeof change?.code !== 'string' || !CODE.test(change.code)
      || !Object.hasOwn(RELEASE_DIFF_EVENTS, change.event) || !isValue(change.old_value) || !isValue(change.new_value))) {
    problems.push('report_change_malformed');
  }
  return problems;
}

export async function loadReleaseDiff(base, { signal, fetchImpl = fetch } = {}) {
  const indexResponse = await fetchImpl(`${base}/diffs/index.json`, { signal });
  if (indexResponse.status === 404) return { kind: 'unavailable' };
  if (!indexResponse.ok) throw new Error(`Release diff index request failed (${indexResponse.status})`);
  const index = await indexResponse.json();
  if (index?.policy_version !== 'release-diff-pages-v1' || !Array.isArray(index.diffs)) {
    throw new Error('Unsupported release diff index');
  }
  if (index.latest === null && index.diffs.length === 0) return { kind: 'unavailable' };
  if (indexProblems(index).length) throw new Error('Invalid published release pair');

  const entry = index.diffs.find((item) => item.path === index.latest);
  const { from, to, path } = entry;
  const response = await fetchImpl(`${base}/${path}`, { signal });
  if (!response.ok) throw new Error(`Release diff request failed (${response.status})`);
  const report = await response.json();
  if (reportProblems(entry, report).length) throw new Error('Inconsistent verified release report');
  return { kind: 'ready', from, to, path, report };
}
