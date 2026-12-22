import { expect, test } from '@playwright/test';

test('ranks trade by SCIAN class and states how much value could be assigned', async ({ page }) => {
  await page.goto('/trade-analytics');
  const section = page.getByTestId('scian-trade');
  await expect(section.getByRole('heading', { level: 2 })).toHaveText(/Comercio por actividad económica \(SCIAN\), \d{4}/);
  await expect(page.getByTestId('scian-trade-coverage')).toContainText(/Asignado a una sola clase: [\d.,]+ % del valor/);
  await expect(page.getByTestId('scian-trade-coverage')).toContainText('Subpartidas con varias clases');
  await expect(section.locator('li')).toHaveCount(15);
  const exportsCoverage = await page.getByTestId('scian-trade-coverage').textContent();
  await page.getByLabel('Flujo comercial').last().selectOption('imports');
  await expect(page.getByTestId('scian-trade-coverage')).not.toHaveText(exportsCoverage ?? '');
  await expect(section.getByRole('link', { name: /INEGI, Tabla de correlación TIGIE-SCIAN/ })).toHaveAttribute('href', /^https:\/\/www\.inegi\.org\.mx\//);
});
