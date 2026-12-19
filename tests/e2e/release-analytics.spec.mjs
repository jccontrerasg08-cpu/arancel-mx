import { createHash } from 'node:crypto';

import { expect, test } from '@playwright/test';

const from = '2026.08.15';
const to = '2026.11.20';
const path = `diffs/${from}--${to}.json`;
const sha = (text) => createHash('sha256').update(text).digest('hex');
const dump = (value) => `${JSON.stringify(value)}\n`;

function tree({ tamper = false, index } = {}) {
  const changes = [
    { code: '01012101', level: 'fraccion8', event: 'igi_changed', old_value: '0', new_value: '10' },
    { code: '85171301', level: 'fraccion8', event: 'row_removed', old_value: 'Teléfonos', new_value: null },
  ];
  const report = dump({
    policy_version: 'release-diff-v1',
    comparison_status: 'verified_snapshots',
    from: { dataset_version: from, release_verified: true, github_digest_state: 'verified' },
    to: { dataset_version: to, release_verified: true, github_digest_state: 'verified' },
    counts: { rows_from: 10, rows_to: 9, changes: 2, by_event: { igi_changed: 1, row_removed: 1 }, by_level: { fraccion8: 2 } },
    changes,
    auxiliary: { nom: { status: 'not_compared', reason: 'view not present', changes: [] } },
  });
  const indexText = dump(index || {
    policy_version: 'release-diff-pages-v1', to, latest: path,
    diffs: [{ from, to, path, comparison_status: 'verified_snapshots', changes: 2, by_event: { igi_changed: 1, row_removed: 1 }, auxiliary: { nom: { status: 'not_compared', changes: 0 } } }],
  });
  const files = {
    'meta.json': dump({ dataset_tag: `data-${to}`, dataset_version: to, release_verified: true, structural_valid: true, schema_version: '2' }),
    'diffs/index.json': indexText,
    [path]: report,
  };
  files['manifest.json'] = dump({ dataset_tag: `data-${to}`, dataset_version: to, generated_at: '2026-11-20T06:00:00+00:00', files: { 'diffs/index.json': { sha256: sha(indexText) }, [path]: { sha256: sha(report) } } });
  if (tamper) files[path] = report.replace('Teléfonos', 'Telefonos');
  return files;
}

async function serve(page, files) {
  await page.route('**/data/v1/**', (route) => {
    const name = new URL(route.request().url()).pathname.replace('/data/v1/', '');
    return Object.hasOwn(files, name)
      ? route.fulfill({ body: files[name], contentType: 'application/json' })
      : route.fulfill({ status: 404 });
  });
}

test('audits a consistent comparison and separates data from coverage changes', async ({ page }) => {
  await serve(page, tree());
  await page.goto('/release-analytics');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/qué cambió entre releases/i);
  await expect(page.locator('[data-verdict="verified"]')).toBeVisible();
  await expect(page.locator('[data-check="manifest_report_sha256"]')).toHaveAttribute('data-status', 'pass');
  const summary = page.getByRole('region', { name: 'Resumen de cambios' });
  await expect(summary.getByText('Cambios de datos (registro existente)')).toBeVisible();
  await expect(page.getByRole('table', { name: /cambios por tipo/i }).getByRole('row')).toHaveCount(3);
  await expect(page.getByRole('table', { name: /tablas auxiliares/i })).toContainText('No comparada (view not present)');
  await page.getByRole('table', { name: /capítulos con más cambios/i }).getByRole('link', { name: '01' }).click();
  await expect(page).toHaveURL(/[/]app[/]record[/]01$/);
});

test('withholds change figures when the report does not match its manifest checksum', async ({ page }) => {
  await serve(page, tree({ tamper: true }));
  await page.goto('/release-analytics');
  await expect(page.locator('[data-verdict="inconsistent"]')).toBeVisible();
  await expect(page.locator('[data-check="manifest_report_sha256"]')).toHaveAttribute('data-status', 'fail');
  await expect(page.getByRole('region', { name: 'Resumen de cambios' })).toHaveCount(0);
});

test('shows the empty state with the reason when no comparison is published', async ({ page }) => {
  await serve(page, tree({ index: { policy_version: 'release-diff-pages-v1', to, latest: null, diffs: [], reason: 'no earlier published release' } }));
  await page.goto('/release-analytics');
  await expect(page.locator('[data-verdict="empty"]')).toBeVisible();
  await expect(page.getByText('no earlier published release')).toBeVisible();
});

test('offers a retry when the release identity cannot be read', async ({ page }) => {
  await page.route('**/data/v1/**', (route) => route.fulfill({ status: 503 }));
  await page.goto('/release-analytics');
  await expect(page.getByRole('alert')).toContainText('meta.json');
  await expect(page.getByRole('button', { name: 'Reintentar' })).toBeVisible();
});

test('the documentation hub describes each document and filters by topic', async ({ page }) => {
  await page.goto('/documentation');
  const cards = page.locator('article[data-doc]');
  await expect(cards).toHaveCount(8);
  await expect(page.getByText('Lee el contrato público mantenido en el repositorio.')).toHaveCount(0);
  await page.getByLabel('Buscar en la documentación').fill('parquet');
  await expect(cards).toHaveCount(1);
  await expect(cards.first()).toHaveAttribute('data-doc', 'docs/consumer-cli.md');
  await page.getByLabel('Buscar en la documentación').fill('zzz-sin-coincidencias');
  await page.getByRole('button', { name: 'Borrar búsqueda' }).click();
  await expect(cards).toHaveCount(8);
});

test('the trust page never presents a verified release as legally certified', async ({ page }) => {
  await page.goto('/trust');
  await expect(page.getByTestId('legal-certification')).toHaveText('No certificada');
  await expect(page.getByText(/no una certificación jurídica/)).toBeVisible();
});

test('example commands wrap instead of widening the page on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await serve(page, tree());
  for (const route of ['/documentation', '/release-analytics']) {
    await page.goto(route);
    await expect(page.locator('pre').first()).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, route).toBeLessThanOrEqual(1);
  }
});
