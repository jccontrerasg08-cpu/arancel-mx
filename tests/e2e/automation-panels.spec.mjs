import { expect, test } from '@playwright/test';
import { WATCHED_WORKFLOWS } from '../../frontend/src/automation-feed.js';

// Counted from the list, so adding a watched job does not break these tests.
const JOBS = WATCHED_WORKFLOWS.length;

const candidate = {
  number: 336,
  state: 'open',
  title: 'DOF 2026-11-24: Acuerdo que modifica al diverso de NICO.',
  body: '<!-- arancel-mx-dof-note:5804791 -->',
  user: { login: 'github-actions[bot]' },
  labels: [{ name: 'dof-candidate' }],
  created_at: '2026-11-24T12:00:00Z',
};
const forged = { ...candidate, number: 999, title: 'DOF 2026-12-01: <img src=x onerror=alert(1)>', user: { login: 'someone' } };

test('the changes page lists DOF detections apart from the timeline, only from the watcher', async ({ page }) => {
  await page.route('https://api.github.com/repos/*/*/issues?**', (route) => route.fulfill({ json: [candidate, forged] }));
  await page.goto('/changes');
  const pending = page.getByTestId('dof-pending');
  await expect(pending.getByRole('heading', { name: 'Detectadas, pendientes de revisión' })).toBeVisible();
  await expect(pending.getByText('1 publicaciones pendientes de revisión. 1 son posteriores al inventario revisado el 2026-10-16.')).toBeVisible();
  await expect(pending.getByRole('link', { name: /Nota en el DOF/ })).toHaveAttribute('href', 'https://sidof.segob.gob.mx/notas/5804791');
  await expect(pending.getByRole('link', { name: /Aviso #336/ })).toHaveAttribute('href', 'https://github.com/jccontrerasg08-cpu/arancel-mx/issues/336');
  await expect(pending.getByText('onerror')).toHaveCount(0);
  await expect(page.getByTestId('dof-timeline').getByText('Acuerdo que modifica al diverso de NICO.')).toHaveCount(0);
});

test('the changes page still works when GitHub is unreachable', async ({ page }) => {
  await page.route('https://api.github.com/**', (route) => route.fulfill({ status: 403, json: { message: 'rate limited' } }));
  await page.goto('/changes');
  await expect(page.getByTestId('dof-timeline')).toBeVisible();
  await expect(page.getByTestId('dof-pending').getByRole('link', { name: /Verlos en GitHub/ })).toBeVisible();
});

test('the trust page shows each scheduled job in words', async ({ page }) => {
  const recent = new Date(Date.now() - 3_600_000).toISOString();
  await page.route('https://api.github.com/repos/*/*/actions/workflows/**', (route) => {
    const url = route.request().url();
    if (url.includes('source-monitor')) return route.fulfill({ status: 403, json: {} });
    const conclusion = url.includes('nom-annex-canary') ? 'failure' : 'success';
    return route.fulfill({ json: { workflow_runs: [{ event: 'schedule', status: 'completed', conclusion, created_at: recent }] } });
  });
  await page.route('https://api.github.com/repos/*/*/releases?**', (route) => route.fulfill({ json: [] }));
  await page.goto('/trust');
  const panel = page.getByTestId('automation-status');
  await expect(panel.getByText(/^1 tarea requiere atención\. Una tarea no se pudo consultar: GitHub limita/)).toBeVisible();
  await expect(panel.locator('li[data-state="failed"]')).toContainText('Canario del Anexo NOM e IMMEX');
  await expect(panel.locator('li[data-state="unavailable"]')).toContainText('Monitor de fuentes');
  await expect(panel.locator('li[data-state="unavailable"]')).toContainText('No disponible');
  await expect(panel.locator('li[data-state="ok"]')).toHaveCount(JOBS - 2); // one failed, one unavailable
  await expect(panel.locator('li[data-state="ok"]').last()).toContainText('Vigilante de la automatización');
});

test('the trust page does not claim all is well when GitHub refused some requests, and reuses answers', async ({ page }) => {
  const recent = new Date(Date.now() - 3_600_000).toISOString();
  let requests = 0;
  await page.route('https://api.github.com/repos/*/*/actions/workflows/**', (route) => {
    requests += 1;
    if (route.request().url().includes('pypi-freshness')) return route.fulfill({ status: 403, json: { message: 'rate limited' } });
    return route.fulfill({ json: { workflow_runs: [{ event: 'schedule', status: 'completed', conclusion: 'success', created_at: recent }] } });
  });
  await page.route('https://api.github.com/repos/*/*/releases?**', (route) => route.fulfill({ json: [] }));
  await page.goto('/trust');
  const panel = page.getByTestId('automation-status');
  await expect(panel.getByText(/^Ninguna de las tareas consultadas requiere atención\. Una tarea no se pudo consultar/)).toBeVisible();
  await expect(panel.getByText('Ninguna tarea requiere atención.')).toHaveCount(0);
  const first = requests;
  await page.reload();
  await expect(panel.locator('li[data-state="ok"]')).toHaveCount(JOBS - 1); // one refused
  // Only the refused request is asked again; the successful answers come from the session.
  expect(requests - first).toBe(1);
});

test('the trust page shows a green monitor run that warned about incomplete DOF discovery as incomplete', async ({ page }) => {
  const recent = new Date(Date.now() - 3_600_000).toISOString();
  await page.route('https://api.github.com/repos/*/*/actions/workflows/**', (route) => {
    const suite = route.request().url().includes('source-monitor') ? { check_suite_id: 77 } : {};
    return route.fulfill({ json: { workflow_runs: [{ event: 'schedule', status: 'completed', conclusion: 'success', created_at: recent, ...suite }] } });
  });
  await page.route('https://api.github.com/repos/*/*/check-suites/77/check-runs', (route) => route.fulfill({ json: { check_runs: [{ id: 501, output: { annotations_count: 1 } }] } }));
  await page.route('https://api.github.com/repos/*/*/check-runs/501/annotations', (route) => route.fulfill({ json: [{ annotation_level: 'warning', message: 'DOF discovery is degraded: 17 untitled notes lack index-heading evidence.' }] }));
  await page.route('https://api.github.com/repos/*/*/releases?**', (route) => route.fulfill({ json: [] }));
  await page.goto('/trust');
  const panel = page.getByTestId('automation-status');
  await expect(panel.getByText(/^1 tarea requiere atención\.$/)).toBeVisible();
  const row = panel.locator('li[data-state="degraded"]');
  await expect(row).toContainText('Monitor de fuentes');
  await expect(row).toContainText('Incompleto');
  await expect(row).toContainText('el descubrimiento del DOF quedó incompleto');
  await expect(panel.locator('li[data-state="ok"]')).toHaveCount(JOBS - 1);
});
