import { expect, test } from '@playwright/test';

test('Ctrl+K resolves a NOM prefix to its release index and linked fractions', async ({ page }) => {
  await page.route('**/data/v1/nom-index.json', (route) => route.fulfill({ json: {
    dataset_tag: 'data-2026.11.20', annex: { status: 'available' },
    entries: [{ nom: 'NOM-024-SCFI-2013', fractions: ['85171301', '85171491'] }],
  } }));
  await page.goto('/');
  // `load` can fire before React paints; once the header's quick-search button shows, the shortcut listener is attached.
  await expect(page.getByRole('button', { name: /búsqueda rápida/i })).toBeVisible();
  await page.keyboard.press('Control+k');
  const palette = page.getByRole('dialog', { name: /búsqueda rápida/i });
  await palette.getByRole('combobox').fill('NOM-024');
  await palette.getByRole('option', { name: /NOM-024-SCFI-2013/ }).click();
  await expect(page).toHaveURL(/\/app\?q=NOM-024-SCFI-2013$/);
  const results = page.getByTestId('nom-index-results');
  await expect(results).toContainText(/2 fracciones listadas/);
  await expect(results.getByRole('link', { name: /ver ficha verificada/i })).toHaveCount(2);
  await expect(results).toContainText('8517.13.01');
});

test('a missing NOM index shows unknown availability, not an absence claim', async ({ page }) => {
  await page.route('**/data/v1/nom-index.json', (route) => route.fulfill({ status: 404, body: '' }));
  await page.goto('/');
  // `load` can fire before React paints; once the header's quick-search button shows, the shortcut listener is attached.
  await expect(page.getByRole('button', { name: /búsqueda rápida/i })).toBeVisible();
  await page.keyboard.press('Control+k');
  const palette = page.getByRole('dialog', { name: /búsqueda rápida/i });
  await palette.getByRole('combobox').fill('NOM-024');
  await expect(palette).toContainText(/Índice NOM no disponible en esta release/);
  await palette.getByRole('combobox').press('Enter');
  await expect(page).toHaveURL(/\/app\?q=NOM-024$/);
  await expect(page.getByRole('status').first()).toContainText(/No se puede concluir aplicabilidad/);
  await expect(page.getByTestId('nom-index-results')).toHaveCount(0);
});
