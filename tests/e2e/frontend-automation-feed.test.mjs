import assert from 'node:assert/strict';
import test from 'node:test';

import { CACHE_TTL_MS, loadDofCandidates, loadWorkflowStatus, matchingWarning, newestAutomaticRun, parseDofCandidates, WATCHED_WORKFLOWS, workflowState } from '../../frontend/src/automation-feed.js';

const issue = (overrides = {}) => ({
  number: 336,
  state: 'open',
  title: 'DOF 2026-11-24: Acuerdo que modifica al diverso de NICO.',
  body: 'tabla\n<!-- arancel-mx-dof-note:5804791 -->',
  user: { login: 'github-actions[bot]' },
  labels: [{ name: 'dof-candidate' }],
  created_at: '2026-11-24T12:00:00Z',
  ...overrides,
});

test('parses watcher issues into candidates, newest first, with links rebuilt from numbers', () => {
  const candidates = parseDofCandidates([
    issue(),
    issue({ number: 418, title: 'DOF 2026-12-15: Acuerdo de hidrocarburos', body: '<!-- arancel-mx-dof-note:12 -->' }),
  ]);
  assert.deepEqual(candidates.map((item) => item.number), [418, 336]);
  assert.deepEqual(candidates[1], {
    number: 336,
    date: '2026-11-24',
    title: 'Acuerdo que modifica al diverso de NICO.',
    issueUrl: 'https://github.com/jccontrerasg08-cpu/arancel-mx/issues/336',
    sidofUrl: 'https://sidof.segob.gob.mx/notas/5804791',
    openedAt: '2026-11-24T12:00:00Z',
  });
});

test('ignores anything the watcher did not open as an open, labelled candidate', () => {
  const rejected = [
    issue({ user: { login: 'someone' } }),
    issue({ labels: [{ name: 'bug' }] }),
    issue({ pull_request: {} }),
    issue({ state: 'closed' }),
    issue({ title: 'Acuerdo sin fecha' }),
    issue({ title: 'DOF 2026-13-45: fecha imposible' }),
    issue({ number: '7' }),
    null,
  ];
  assert.deepEqual(parseDofCandidates(rejected), []);
  assert.deepEqual(parseDofCandidates({ message: 'rate limited' }), []);
  assert.equal(parseDofCandidates([issue({ body: 'no marker [x](https://evil.example)' })])[0].sidofUrl, null);
  assert.equal(parseDofCandidates([issue({ labels: ['dof-candidate'] })]).length, 1);
});

const workflow = WATCHED_WORKFLOWS[0];
const now = Date.parse('2026-12-20T12:00:00Z');

test('classifies the newest run of a job', () => {
  const run = (overrides) => ({ status: 'completed', conclusion: 'success', created_at: '2026-12-20T06:00:00Z', ...overrides });
  assert.equal(workflowState(workflow, run(), now).state, 'ok');
  assert.equal(workflowState(workflow, run({ conclusion: 'failure' }), now).state, 'failed');
  assert.equal(workflowState(workflow, run({ conclusion: 'timed_out' }), now).state, 'failed');
  assert.equal(workflowState(workflow, run({ conclusion: 'cancelled' }), now).state, 'unknown');
  assert.equal(workflowState(workflow, run({ status: 'in_progress', conclusion: null }), now).state, 'running');
  assert.equal(workflowState(workflow, run({ status: 'queued', conclusion: null, created_at: '2026-12-01T00:00:00Z' }), now).state, 'stale');
  assert.equal(workflowState(workflow, run({ created_at: '2026-12-18T00:00:00Z' }), now).state, 'stale');
  assert.equal(workflowState(workflow, undefined, now).state, 'unknown');
  assert.equal(workflowState(workflow, run(), now).url, 'https://github.com/jccontrerasg08-cpu/arancel-mx/actions/workflows/official-data-pipeline.yml');
});

const respond = (body, ok = true) => Promise.resolve({ ok, status: ok ? 200 : 403, json: () => Promise.resolve(body) });

test('loads candidates and job status from the public API, failing soft per job', async () => {
  const urls = [];
  const candidates = await loadDofCandidates({ fetchImpl: (url) => { urls.push(url); return respond([issue()]); } });
  assert.equal(candidates.length, 1);
  assert.match(urls[0], /\/issues\?state=open&labels=dof-candidate&/);

  const runUrls = [];
  const status = await loadWorkflowStatus({
    now,
    fetchImpl: (url) => (runUrls.push(url), url.includes('source-monitor')
      ? respond({}, false)
      : respond({ workflow_runs: [{ event: 'schedule', status: 'completed', conclusion: 'success', created_at: '2026-12-20T10:00:00Z' }] })),
  });
  assert.equal(status.length, WATCHED_WORKFLOWS.length);
  // One request per job, newest first; the event is filtered client-side.
  assert.ok(runUrls.every((url) => url.includes('branch=main&per_page=20&') && !url.includes('event=')), runUrls.join('\n'));
  assert.equal(runUrls.length, WATCHED_WORKFLOWS.length);
  assert.equal(status.find((item) => item.file === 'source-monitor.yml').state, 'unavailable');
  assert.equal(status.find((item) => item.file === 'official-data-pipeline.yml').state, 'ok');

  await assert.rejects(loadWorkflowStatus({ fetchImpl: () => respond({}, false) }), /GitHub API 403/);
  await assert.rejects(loadDofCandidates({ fetchImpl: () => respond({}, false) }), /GitHub API 403/);
});

test('every watched workflow exists in the repository', async () => {
  const { access } = await import('node:fs/promises');
  for (const item of WATCHED_WORKFLOWS) await access(new URL(`../../.github/workflows/${item.file}`, import.meta.url));
});

test('only automatic runs count: a manual success cannot hide a failed canary', () => {
  const run = (event, conclusion = 'success', id = 1) => ({ id, event, status: 'completed', conclusion });
  assert.equal(newestAutomaticRun([run('workflow_dispatch', 'success', 1), run('workflow_run', 'skipped', 2), run('workflow_run', 'failure', 3), run('schedule', 'success', 4)]).id, 3);
  assert.equal(newestAutomaticRun([run('workflow_dispatch'), run('schedule', 'failure', 5)]).id, 5);
  assert.equal(newestAutomaticRun([run('workflow_dispatch')]), undefined);
  assert.equal(newestAutomaticRun(null), undefined);
});

test('a window of manual runs falls back to each automatic event and keeps the newest', async () => {
  const urls = [];
  const [first] = await loadWorkflowStatus({
    now,
    fetchImpl: (url) => {
      urls.push(url);
      if (url.includes('event=schedule')) return respond({ workflow_runs: [{ event: 'schedule', status: 'completed', conclusion: 'success', created_at: '2026-12-20T09:00:00Z' }] });
      if (url.includes('event=workflow_run')) return respond({ workflow_runs: [{ event: 'workflow_run', status: 'completed', conclusion: 'failure', created_at: '2026-12-20T10:00:00Z' }] });
      return respond({ workflow_runs: Array.from({ length: 20 }, () => ({ event: 'workflow_dispatch', status: 'completed', conclusion: 'success' })) });
    },
  });
  assert.equal(first.state, 'failed');
  assert.equal(urls.filter((url) => url.includes('official-data-pipeline')).length, 3);
});

const memoryStore = () => {
  const data = new Map();
  return { data, getItem: (key) => data.get(key) ?? null, setItem: (key, value) => data.set(key, String(value)) };
};

test('successful answers are reused within the session; refusals are asked again', async () => {
  const store = memoryStore();
  let calls = 0;
  const fetchImpl = () => { calls += 1; return respond([issue()]); };
  await loadDofCandidates({ fetchImpl, store });
  await loadDofCandidates({ fetchImpl, store });
  assert.equal(calls, 1);

  let refusals = 0;
  const refuse = () => { refusals += 1; return respond({}, false); };
  const empty = memoryStore();
  await assert.rejects(loadDofCandidates({ fetchImpl: refuse, store: empty }), /GitHub API 403/);
  await assert.rejects(loadDofCandidates({ fetchImpl: refuse, store: empty }), /GitHub API 403/);
  assert.equal(refusals, 2);
  assert.equal(empty.data.size, 0);
});

test('a cached answer expires, and a corrupt or unusable store falls back to the network', async () => {
  const store = memoryStore();
  let calls = 0;
  const fetchImpl = () => { calls += 1; return respond([issue()]); };
  await loadDofCandidates({ fetchImpl, store });
  const [key] = store.data.keys();
  store.data.set(key, JSON.stringify({ at: Date.now() - CACHE_TTL_MS - 1, body: [] }));
  assert.equal((await loadDofCandidates({ fetchImpl, store })).length, 1);
  store.data.set(key, '{not json');
  assert.equal((await loadDofCandidates({ fetchImpl, store })).length, 1);
  const broken = { getItem: () => { throw new Error('SecurityError'); }, setItem: () => { throw new Error('QuotaExceeded'); } };
  assert.equal((await loadDofCandidates({ fetchImpl, store: broken })).length, 1);
  assert.equal(calls, 4);
});

const WARNING = 'DOF discovery is degraded: 17 untitled notes lack index-heading evidence.';
const monitorRun = { event: 'schedule', status: 'completed', conclusion: 'success', created_at: '2026-12-20T10:00:00Z', check_suite_id: 77 };

function monitorApi({ annotations = [], annotationsCount = annotations.length, refuse = '' } = {}) {
  const urls = [];
  const fetchImpl = (url) => {
    urls.push(url);
    if (refuse && url.includes(refuse)) return respond({}, false);
    if (url.includes('/check-suites/77/check-runs')) return respond({ check_runs: [{ id: 501, output: { annotations_count: annotationsCount } }] });
    if (url.includes('/check-runs/501/annotations')) return respond(annotations);
    if (url.includes('source-monitor')) return respond({ workflow_runs: [monitorRun] });
    return respond({ workflow_runs: [{ event: 'schedule', status: 'completed', conclusion: 'success', created_at: '2026-12-20T10:00:00Z' }] });
  };
  return { urls, fetchImpl };
}

const monitorRow = (status) => status.find((item) => item.file === 'source-monitor.yml');

test('a green monitor run that warned about incomplete DOF discovery is shown as degraded', async () => {
  const api = monitorApi({ annotations: [{ annotation_level: 'warning', message: WARNING }] });
  const row = monitorRow(await loadWorkflowStatus({ now, fetchImpl: api.fetchImpl, store: null }));
  assert.equal(row.state, 'degraded');
  assert.equal(row.warning, WARNING);
  assert.equal(api.urls.filter((url) => url.includes('/check-')).length, 2);
});

test('a monitor run without that warning stays passing, asking for annotations only when there are any', async () => {
  const clean = monitorApi();
  assert.equal(monitorRow(await loadWorkflowStatus({ now, fetchImpl: clean.fetchImpl, store: null })).state, 'ok');
  assert.ok(!clean.urls.some((url) => url.includes('/annotations')));

  const other = monitorApi({ annotations: [{ annotation_level: 'warning', message: 'Node.js 20 actions are deprecated.' }, { annotation_level: 'notice', message: WARNING }] });
  assert.equal(monitorRow(await loadWorkflowStatus({ now, fetchImpl: other.fetchImpl, store: null })).state, 'ok');
});

test('a monitor row whose warnings could not be read is unavailable, not passing', async () => {
  const refused = monitorApi({ annotations: [{ annotation_level: 'warning', message: WARNING }], refuse: '/annotations' });
  assert.equal(monitorRow(await loadWorkflowStatus({ now, fetchImpl: refused.fetchImpl, store: null })).state, 'unavailable');
});

test('only the source monitor is checked for warnings, and only on a green run', () => {
  assert.deepEqual(WATCHED_WORKFLOWS.filter((item) => item.degradedWarning).map((item) => item.file), ['source-monitor.yml']);
  const monitor = WATCHED_WORKFLOWS.find((item) => item.degradedWarning);
  assert.equal(workflowState(monitor, { ...monitorRun, conclusion: 'failure' }, now, WARNING).state, 'failed');
  assert.equal(workflowState(monitor, { ...monitorRun, created_at: '2026-12-01T00:00:00Z' }, now, WARNING).state, 'stale');
  assert.equal(matchingWarning({ message: 'not a list' }, 'DOF'), null);
});
