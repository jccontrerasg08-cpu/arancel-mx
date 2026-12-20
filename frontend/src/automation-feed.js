// Read-only views of the repository's own automation, from the public GitHub API:
//  - DOF candidates: publications the daily DOF watch detected and opened as issues, still waiting for
//    human review. Like a "public inspection" desk, they show what is coming, not what is in force.
//  - Scheduled job status: the latest automatic run of each canary and of the data pipeline, so a stalled or
//    failing job is visible on the site and not only in the Actions tab.
// Nothing here is a legal source: candidates are unreviewed detections, and a green job is technical.

export const REPOSITORY = 'jccontrerasg08-cpu/arancel-mx';
const API = `https://api.github.com/repos/${REPOSITORY}`;
const WATCHER = 'github-actions[bot]';
const CANDIDATE_LABEL = 'dof-candidate';
const TITLE = /^DOF (\d{4}-\d{2}-\d{2}): (.+)$/su;
const NOTE_MARKER = /<!-- arancel-mx-dof-note:(\d{1,12}) -->/u;
const HOUR = 3_600_000;

// Scheduled jobs shown on /trust. `staleAfter` (hours) is generous: GitHub delays and drops scheduled
// runs, so only a gap well beyond the cadence is reported as stalled.
export const WATCHED_WORKFLOWS = [
  { file: 'official-data-pipeline.yml', es: 'Pipeline de datos oficiales', en: 'Official data pipeline', cadence: ['4 veces al día', '4 times a day'], staleAfter: 24 },
  { file: 'source-monitor.yml', es: 'Monitor de fuentes', en: 'Source monitor', cadence: ['cada 30 min', 'every 30 min'], staleAfter: 12 },
  { file: 'published-bundle-canary.yml', es: 'Canario de la release publicada', en: 'Published release canary', cadence: ['diario', 'daily'], staleAfter: 48 },
  { file: 'nom-annex-canary.yml', es: 'Canario del Anexo NOM e IMMEX', en: 'NOM and IMMEX annex canary', cadence: ['diario', 'daily'], staleAfter: 48 },
  { file: 'pypi-freshness.yml', es: 'Frescura del paquete en PyPI', en: 'PyPI package freshness', cadence: ['diario', 'daily'], staleAfter: 48 },
  { file: 'lighthouse-weekly.yml', es: 'Auditoría Lighthouse', en: 'Lighthouse audit', cadence: ['semanal', 'weekly'], staleAfter: 24 * 9 },
  // The watchdog opens and closes the alert issues for the jobs above; listing it shows when it stops itself.
  { file: 'automation-watchdog.yml', es: 'Vigilante de la automatización', en: 'Automation watchdog', cadence: ['cada 3 h', 'every 3 h'], staleAfter: 9 },
];

const issueUrl = (number) => `https://github.com/${REPOSITORY}/issues/${number}`;
const runsUrl = (file) => `https://github.com/${REPOSITORY}/actions/workflows/${file}`;

// Keep only issues the watcher itself opened with the candidate label, so a hand-made issue with a
// look-alike title never appears as a detection. Links are rebuilt from numbers, not taken from bodies.
export function parseDofCandidates(issues) {
  if (!Array.isArray(issues)) return [];
  const candidates = [];
  for (const issue of issues) {
    if (!issue || issue.pull_request || issue.state !== 'open') continue;
    if (issue.user?.login !== WATCHER) continue;
    if (!(issue.labels || []).some((label) => (typeof label === 'string' ? label : label?.name) === CANDIDATE_LABEL)) continue;
    const title = TITLE.exec(String(issue.title || '').trim());
    if (!title || !Number.isInteger(issue.number) || Number.isNaN(Date.parse(`${title[1]}T00:00:00Z`))) continue;
    const note = NOTE_MARKER.exec(String(issue.body || ''))?.[1] ?? null;
    candidates.push({
      number: issue.number,
      date: title[1],
      title: title[2].trim(),
      issueUrl: issueUrl(issue.number),
      sidofUrl: note ? `https://sidof.segob.gob.mx/notas/${note}` : null,
      openedAt: issue.created_at || null,
    });
  }
  return candidates.sort((a, b) => b.date.localeCompare(a.date) || b.number - a.number);
}

// Classify the newest run of one workflow: ok, failed, running, stale (no recent run) or unknown.
export function workflowState(workflow, run, now = Date.now()) {
  if (!run) return { ...workflow, state: 'unknown', url: runsUrl(workflow.file) };
  const createdAt = run.created_at || null;
  const ageHours = createdAt ? (now - Date.parse(createdAt)) / HOUR : Number.POSITIVE_INFINITY;
  let state;
  if (run.status !== 'completed') state = 'running';
  else if (run.conclusion === 'success') state = 'ok';
  else if (['failure', 'timed_out', 'startup_failure'].includes(run.conclusion)) state = 'failed';
  else state = 'unknown';
  // Unfinished runs too: every job times out within 30 minutes, so one still queued or running past the
  // threshold is stuck (for example waiting for a runner), not progressing.
  if (ageHours > workflow.staleAfter) state = 'stale';
  return { ...workflow, state, conclusion: run.conclusion ?? null, createdAt, url: runsUrl(workflow.file) };
}

async function getJson(fetchImpl, url, signal) {
  const response = await fetchImpl(url, { signal, headers: { Accept: 'application/vnd.github+json' } });
  if (!response.ok) throw new Error(`GitHub API ${response.status}`);
  return response.json();
}

export async function loadDofCandidates({ fetchImpl = globalThis.fetch, signal } = {}) {
  const issues = await getJson(fetchImpl, `${API}/issues?state=open&labels=${CANDIDATE_LABEL}&per_page=50&sort=created&direction=desc`, signal);
  return parseDofCandidates(issues);
}

// One request per job keeps each answer to the newest scheduled run on main. Manual runs are left out
// so a dispatched success cannot hide a failed schedule or a schedule GitHub stopped running. A failed
// request leaves that row as unknown instead of hiding the panel.
// Runs GitHub started on its own: the schedule, or a chain after another workflow (the canaries also run
// after each successful data pipeline). Manual runs never count, and a skipped chained run is no result.
// Same rule as scripts/automation_watchdog.py; one request per job keeps within the anonymous rate limit.
export function newestAutomaticRun(runs) {
  if (!Array.isArray(runs)) return undefined;
  return runs.find((run) => run && (run.event === 'schedule' || (run.event === 'workflow_run' && run.conclusion !== 'skipped')));
}

const runsOf = async (fetchImpl, file, query, signal) =>
  (await getJson(fetchImpl, `${API}/actions/workflows/${file}/runs?branch=main&${query}&exclude_pull_requests=true`, signal))?.workflow_runs;

// Usually one request. Only when the newest 20 runs are all manual does it ask for each automatic event.
async function latestAutomaticRun(fetchImpl, file, signal) {
  const run = newestAutomaticRun(await runsOf(fetchImpl, file, 'per_page=20', signal));
  if (run) return run;
  const found = await Promise.all(['schedule', 'workflow_run'].map(
    async (event) => newestAutomaticRun(await runsOf(fetchImpl, file, `event=${event}&per_page=20`, signal)),
  ));
  return found.filter(Boolean).sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || '')))[0];
}

export async function loadWorkflowStatus({ fetchImpl = globalThis.fetch, signal, now = Date.now() } = {}) {
  const results = await Promise.allSettled(WATCHED_WORKFLOWS.map((workflow) => latestAutomaticRun(fetchImpl, workflow.file, signal)));
  if (results.every((result) => result.status === 'rejected')) throw results[0].reason;
  return WATCHED_WORKFLOWS.map((workflow, index) => {
    const result = results[index];
    return workflowState(workflow, result.status === 'fulfilled' ? result.value : undefined, now);
  });
}
