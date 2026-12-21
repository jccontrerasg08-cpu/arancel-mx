import { expect, test } from '@playwright/test';

test('the federal map names every state and opens a card for the one picked', async ({ page }) => {
  await page.goto('/maps');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Mapas del comercio exterior');
  const federal = page.getByTestId('federal-map');
  await expect(federal.locator('.map-shape')).toHaveCount(32);
  await federal.getByRole('button', { name: /^Jalisco:/ }).click();
  await expect(page.getByTestId('state-card').getByRole('heading', { level: 3 })).toHaveText('Jalisco');
  await expect(page).toHaveURL(/sel=14/);
  await federal.getByRole('button', { name: 'Cambio anual' }).click();
  await expect(federal.locator('.map-shape[class*="div-"]')).toHaveCount(32);
});

test('the world map keeps its view in the address and switches lens, measure and period', async ({ page }) => {
  await page.goto('/maps?vista=mundo&sel=CHN');
  const world = page.getByTestId('world-map');
  await expect(page.getByRole('tab', { name: 'Mapa mundial' })).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByTestId('country-card').getByRole('heading', { level: 3 })).toHaveText('China');
  await expect(world.locator('.map-flow')).toHaveCount(10);
  await world.getByRole('button', { name: 'Balanza', exact: true }).click();
  await expect(world.getByRole('button', { name: /^China: déficit de/ })).toBeVisible();
  await world.getByLabel('Periodo').selectOption('ytd');
  await expect(world.locator('.trade-map__hint')).toContainText('ene–');
  await world.getByLabel(/Flujos/).uncheck();
  await expect(world.locator('.map-flow')).toHaveCount(0);
  await world.getByRole('button', { name: 'Comercio de cada país' }).click();
  await expect(page.getByTestId('country-card')).toContainText('Lugar 1 del mundo');
  // The card's world share follows the selected flow, not always exports.
  await world.getByRole('button', { name: 'Importaciones', exact: true }).click();
  await expect(page.getByTestId('country-card')).toContainText('Parte de las importaciones mundiales');
  await expect(page.getByTestId('country-card')).not.toContainText('Parte de las exportaciones mundiales');
});

test('the tabs move with the arrow keys and the sources stay in view', async ({ page }) => {
  await page.goto('/maps');
  await page.getByRole('tab', { name: 'Mapa federal' }).focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab', { name: 'Mapa mundial' })).toBeFocused();
  await expect(page).toHaveURL(/vista=mundo/);
  await expect(page.getByRole('link', { name: /Balanza Comercial de Mercancías de México/ })).toHaveAttribute('href', /^https:\/\//);
});

test('a copied link reopens the same map settings and the data downloads as CSV', async ({ page }) => {
  await page.goto('/maps?vista=mundo&medida=balance&periodo=ytd&flujos=no&region=europe');
  const world = page.getByTestId('world-map');
  await expect(world.getByRole('button', { name: 'Balanza', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(world.getByLabel('Periodo')).toHaveValue('ytd');
  await expect(world.getByLabel('Región')).toHaveValue('europe');
  await expect(world.locator('.map-flow')).toHaveCount(0);
  await world.getByLabel('Región').selectOption('world');
  await expect(page).not.toHaveURL(/region=/);
  await world.locator('summary').click();
  const download = page.waitForEvent('download');
  await world.getByRole('link', { name: 'Descargar CSV' }).click();
  expect((await download).suggestedFilename()).toMatch(/^arancel-mx-socios-\d{4}-ytd\.csv$/);
  await page.getByRole('tab', { name: 'Mapa federal' }).click();
  await expect(page).toHaveURL(/\/maps$/);
  await page.goto('/maps?capa=etef_yoy');
  await expect(page.getByTestId('federal-map').locator('.map-shape[class*="div-"]')).toHaveCount(32);
});
