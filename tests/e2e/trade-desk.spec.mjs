import { expect, test } from '@playwright/test';

import { serveStaticRecords } from './static-data.mjs';

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    document.addEventListener('DOMContentLoaded', () => {
      document.querySelectorAll('details').forEach((element) => { element.open = true; });
    });
  });
});

test('serves a trade desk with an itemized import orientation', async ({ page }) => {
  await page.goto('/trade');

  await expect(page.getByRole('heading', { name: /estima contribuciones/i })).toBeVisible();
  await page.getByTestId('customs-value').fill('1000');
  await page.getByTestId('igi-rate').fill('10');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByTestId('iva-rate').fill('16');
  await page.getByTestId('calculate-import').click();

  await expect(page.getByTestId('import-result')).toContainText('IGI estimado');
  await expect(page.getByTestId('import-result')).toContainText('$285.28');
  await expect(page.getByTestId('import-result')).toContainText(/orientativo/i);
  const result = page.getByTestId('import-result');
  await expect(result.locator('[data-line="customs_value"] .trade-source')).toHaveText('Fundamento: Ley Aduanera, artículos 64 y 65 (base gravable)');
  await expect(result.locator('[data-line="igi"] .trade-source')).toHaveAttribute('href', 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LAdua.pdf');
  await expect(result.locator('[data-line="dta"] .trade-source')).toHaveText('Fundamento: Ley Federal de Derechos, artículo 49');
  await expect(result.locator('[data-line="iva"] .trade-source')).toHaveAttribute('href', 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LIVA.pdf');
  const notes = page.getByTestId('trade-legal-notes');
  await expect(notes).toContainText('artículo 16-A');
  await expect(notes).toContainText('artículo 86-A, fracción I');
  await expect(notes).toContainText('artículo 90');
  await expect(notes).not.toContainText('$');
});

test('shows the declared import inputs in the ad valorem IEPS and IVA bases', async ({ page }) => {
  await page.goto('/trade');

  await page.getByTestId('customs-value').fill('1000');
  await page.getByTestId('igi-rate').fill('10');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByTestId('iva-rate').fill('16');
  await page.locator('#ieps-rate').fill('10');
  await page.locator('#compensatory-quota').fill('32');
  await page.getByTestId('calculate-import').click();

  const result = page.getByTestId('import-result');
  await expect(result).toContainText(/Base del IEPS ad valorem:.*1,140\.00/);
  await expect(result).toContainText(/Base del IVA:.*1,254\.00/);
  await expect(result).toContainText('$454.64');
  await expect(result.locator('.trade-result__caption').getByRole('link', { name: /ley del ieps, artículo 14/i })).toHaveAttribute('href', /LIEPS\.pdf$/);
});

test('uses a declared IMMEX DTA scenario and shows the official basis', async ({ page }) => {
  await page.goto('/trade');
  await page.getByTestId('customs-value').fill('100000');
  await page.getByTestId('dta-scenario').selectOption('immex_fixed_assets');
  await page.getByTestId('calculate-import').click();
  const result = page.getByTestId('import-result');
  await expect(result).toContainText('DTA estimado');
  await expect(result).toContainText('$176.00');
  await expect(result.locator('.trade-result__caption').getByRole('link', { name: /ley federal de derechos, artículo 49/i })).toHaveAttribute('href', /LFD\.pdf$/);
});

test('renders a trusted DTA scenario label even when the option text is tampered with', async ({ page }) => {
  await page.goto('/trade');
  await page.getByTestId('customs-value').fill('100000');
  await page.getByTestId('dta-scenario').selectOption('immex_fixed_assets');
  await page.evaluate(() => {
    document.querySelector('#dta-scenario option[value="immex_fixed_assets"]').textContent =
      '<img data-testid="injected-dta-markup" src="x">';
  });
  await page.getByTestId('calculate-import').click();

  const result = page.getByTestId('import-result');
  await expect(result).toContainText('Activo fijo temporal IMMEX, fracción II (1.76 al millar)');
  await expect(result.getByTestId('injected-dta-markup')).toHaveCount(0);
});

test('keeps source-cited T-MEC, RRNA and pedimento guidance accessible', async ({ page }) => {
  await page.goto('/trade');

  await page.getByRole('tab', { name: /origen t-mec/i }).click();
  await page.locator('#tmec-code').fill('85171301');
  await page.locator('#tmec-origin').selectOption('MX');
  await page.locator('#tmec-reference-url').fill('https://www.gob.mx/t-mec/rule');
  await page.locator('#tmec-reference-consulted-at').fill('2026-08-20');
  await page.locator('#tmec-reference-note').fill('Regla declarada para la revisión.');
  await expect(page.getByTestId('tmec-result')).toContainText(/declaraciones de proveedor/i);
  await expect(page.getByTestId('tmec-source')).toHaveAttribute('href', /gob\.mx\/t-mec/);

  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await expect(page.getByTestId('rrna-source')).toHaveAttribute('href', /snice\.gob\.mx/);
  await expect(page.getByTestId('pedimento-checklist')).toContainText(/no genera ni transmite/i);
});

test('derives an orientative customs-value base from declared Incoterm components', async ({ page }) => {
  await page.goto('/trade');

  await page.getByLabel(/incoterm declarado/i).selectOption('CIF');
  await page.getByTestId('product-value').fill('1000');
  await page.getByTestId('freight-value').fill('120');
  await page.getByTestId('insurance-value').fill('30');
  await page.getByTestId('incrementables-value').fill('50');
  await page.getByTestId('calculate-import').click();

  await expect(page.getByTestId('import-result')).toContainText('Valor en aduana declarado');
  await expect(page.getByTestId('import-result')).toContainText('$1,200.00');
});

test('uses a direct customs-value base without requiring Incoterm components', async ({ page }) => {
  await page.goto('/trade');

  await page.getByTestId('product-value').fill('');
  await page.getByTestId('customs-value').fill('1000');
  await page.getByTestId('igi-rate').fill('10');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByTestId('iva-rate').fill('16');
  await page.getByTestId('calculate-import').click();

  await expect(page.getByTestId('import-result')).toContainText('Base directa declarada');
  await expect(page.getByTestId('import-result')).toContainText('$285.28');
});

test('renders untrusted tariff-search fields as text rather than HTML', async ({ page }) => {
  await page.goto('/trade');
  await serveStaticRecords(page, [
    {
      code: '85171301',
      description: '<img data-testid="injected-search-markup" src="x">Teléfono',
      igi: { value: 0, text: '<b>0%</b>' },
      dataset_version: '<em>release</em>',
    },
  ]);

  await page.locator('#classification-query').fill('teléfono');
  await page.getByRole('button', { name: /buscar/i }).click();

  await expect(page.getByTestId('injected-search-markup')).toHaveCount(0);
  await expect(page.locator('#classification-results')).toContainText('<img data-testid="injected-search-markup" src="x">Teléfono');
});

test('distinguishes an unmet declared T-MEC VCR threshold', async ({ page }) => {
  await page.goto('/trade');

  await page.getByRole('tab', { name: /origen t-mec/i }).click();
  await page.locator('#tmec-code').fill('85171301');
  await page.locator('#tmec-origin').selectOption('MX');
  await page.locator('#tmec-suppliers').check();
  await page.locator('#tmec-bom').check();
  await page.locator('#tmec-reference-url').fill('https://www.gob.mx/t-mec/rule');
  await page.locator('#tmec-reference-consulted-at').fill('2026-08-20');
  await page.locator('#tmec-reference-note').fill('Regla declarada para la revisión.');
  await page.locator('#tmec-vcr').fill('45');
  await page.locator('#tmec-vcr-required').fill('75');
  await page.locator('#tmec-vcr-required').press('Tab');

  await expect(page.getByTestId('tmec-result')).toContainText(/umbral declarado no alcanzado/i);
  await expect(page.getByTestId('tmec-result')).toContainText('VCR declarado: 45% · umbral declarado: 75%');
  await expect(page.getByTestId('tmec-result')).toContainText(/no determina.*origen/i);
});

test('makes the RRNA review explicit in the dispatch checklist', async ({ page }) => {
  await page.goto('/trade');

  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await page.locator('#pedimento-code').fill('85171301');
  await page.locator('#pedimento-regime').selectOption('definitive_import');
  await page.locator('#pedimento-origin').fill('CN');
  await page.locator('#pedimento-value').fill('1000');
  await page.locator('#pedimento-invoice').check();
  await page.locator('#pedimento-transport').check();
  await page.locator('#pedimento-origin-evidence').check();

  await expect(page.getByTestId('pedimento-checklist')).toContainText('Pendientes de revisión documental');
  await expect(page.getByTestId('pedimento-checklist')).toContainText('Revisión documental de RRNA y programas aplicables');
  await page.getByLabel(/revisé rRNA y programas aplicables/i).check();
  await page.locator('#rrna-reference-url').fill('https://www.snice.gob.mx/reference');
  await page.locator('#rrna-reference-consulted-at').fill('2026-08-20');
  await page.locator('#rrna-reference-note').fill('Aviso declarado para revisión.');
  await expect(page.getByTestId('pedimento-checklist')).toContainText('Revisión documental final requerida');
});

test('renders an evidence-bound RRNA matrix without confirming applicability', async ({ page }) => {
  await page.goto('/trade');
  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await page.locator('#pedimento-code').fill('85171301');
  await page.getByLabel(/revisé RRNA y programas aplicables/i).check();
  await page.locator('#rrna-reference-url').fill('https://www.snice.gob.mx/cs/avi/snice/drrnas.avisosypermisos.html');
  await page.locator('#rrna-reference-consulted-at').fill('2026-08-22');
  await page.locator('#rrna-reference-note').fill('Aviso revisado para contraste documental.');

  await expect(page.getByTestId('rrna-matrix')).toContainText('Fracción propuesta');
  await expect(page.getByTestId('rrna-matrix')).toContainText('Revisión humana declarada');
  await expect(page.getByTestId('rrna-matrix')).toContainText(/no confirma la aplicabilidad/i);
});


test('supports keyboard navigation across trade-desk tabs', async ({ page }) => {
  await page.goto('/trade');

  await page.locator('#tmec-tab').focus();
  await page.keyboard.press('ArrowRight');

  await expect(page.locator('#rrna-tab')).toBeFocused();
  await expect(page.locator('#rrna-tab')).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('#rrna-panel')).not.toHaveAttribute('hidden', '');
});

test('shows release validity and provenance access for a classification hypothesis', async ({ page }) => {
  await page.goto('/trade');
  await serveStaticRecords(page, [
    {
      code: '85171301',
      description: 'Teléfono inteligente',
      igi: { value: 0, text: '0%' },
      ige: { text: 'Ex.' },
      dataset_version: 'data-2026.08.15',
      effective_from: '2026-04-20',
      effective_to: null,
      is_current: true,
      ligie_version: 'SA 2022',
      validity_basis: 'Release verificada',
    },
  ]);

  await page.locator('#classification-query').fill('teléfono');
  await page.getByRole('button', { name: /buscar/i }).click();

  await expect(page.locator('#classification-results')).toContainText('IGE publicado: Ex.');
  await expect(page.locator('#classification-results')).toContainText('Vigencia de release: 2026-04-20 · vigente');
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await expect(page.getByRole('link', { name: /ver procedencia registrada/i })).toHaveAttribute('href', '/data/v1/provenance/85.json');
});

test('gives keyboard focus a visible custom indicator', async ({ page }) => {
  await page.goto('/trade');

  await page.locator('#tmec-tab').focus();
  await expect(page.locator('#tmec-tab')).toHaveCSS('outline-style', 'solid');
  await expect(page.locator('#tmec-tab')).toHaveCSS('outline-width', '3px');
});

test('renders calculation exception text without interpreting HTML', async ({ page }) => {
  await page.addInitScript(() => {
    const nativeNumber = window.Number;
    const poisonedNumber = (value) => {
      if (value === '1000') throw new Error('<img data-testid="injected-error-markup" src="x">Error controlado');
      return nativeNumber(value);
    };
    Object.setPrototypeOf(poisonedNumber, nativeNumber);
    window.Number = poisonedNumber;
  });
  await page.goto('/trade');
  await page.getByTestId('customs-value').fill('1000');
  await page.getByTestId('calculate-import').click();

  await expect(page.getByTestId('injected-error-markup')).toHaveCount(0);
  await expect(page.getByTestId('import-result')).toContainText('<img data-testid="injected-error-markup" src="x">Error controlado');
});


test('requires declared official references before T-MEC or RRNA leave review-needed states', async ({ page }) => {
  await page.goto('/trade');

  await page.getByRole('tab', { name: /origen t-mec/i }).click();
  await expect(page.locator('#tmec-reference-url')).toBeVisible();
  await expect(page.locator('#tmec-reference-consulted-at')).toBeVisible();
  await expect(page.locator('#tmec-reference-note')).toBeVisible();

  await page.locator('#tmec-code').fill('85171301');
  await page.locator('#tmec-origin').selectOption('MX');
  await page.locator('#tmec-suppliers').check();
  await page.locator('#tmec-bom').check();
  await expect(page.getByTestId('tmec-result')).toContainText(/referencia oficial específica/i);

  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await expect(page.locator('#rrna-reference-url')).toBeVisible();
  await expect(page.locator('#rrna-reference-consulted-at')).toBeVisible();
  await expect(page.locator('#rrna-reference-note')).toBeVisible();
});


test('persists a local orientation trace with declared rates, assumptions and sources', async ({ page }) => {
  await page.goto('/trade');

  await page.getByTestId('customs-value').fill('1000');
  await page.getByTestId('igi-rate').fill('10');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByTestId('iva-rate').fill('16');
  await page.getByTestId('calculate-import').click();
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await page.getByRole('button', { name: /guardar expediente local/i }).click();

  const draft = await page.evaluate(() => JSON.parse(localStorage.getItem('arancel-mx-trade-draft')));
  expect(draft.traceability).toMatchObject({
    schema_version: 1,
    scenario_status: 'orientation_only',
    rates_percent: { igi: 10, dta: 0.8, iva: 16, ieps: 0 },
    igi_rate_source: 'declared',
    customs_value_method: 'direct_value',
  });
  expect(draft.traceability.sources).toEqual(expect.arrayContaining([
    expect.objectContaining({ url: expect.stringMatching(/^https:\/\//) }),
  ]));
  expect(draft.traceability.calculation.total_contributions).toBe(285.28);
});


test('restores local declared rates and review references without a network submission', async ({ page }) => {
  await page.goto('/trade');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByRole('tab', { name: /origen t-mec/i }).click();
  await page.locator('#tmec-reference-url').fill('https://www.gob.mx/t-mec/rule');
  await page.locator('#tmec-reference-consulted-at').fill('2026-08-20');
  await page.locator('#tmec-reference-note').fill('Regla declarada');
  await page.locator('#tmec-rule-reference').fill('Capítulo 4, regla declarada');
  await page.locator('#tmec-vcr-method').fill('Valor de transacción');
  await page.locator('#tmec-certification-reference').fill('CERT-001');
  await page.locator('#tmec-supplier-reference').fill('SUP-001');
  await page.locator('#tmec-bom-reference').fill('BOM-001');
  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await page.locator('#rrna-reference-url').fill('https://www.snice.gob.mx/reference');
  await page.locator('#rrna-reference-consulted-at').fill('2026-08-20');
  await page.locator('#rrna-reference-note').fill('Aviso declarado');
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await page.getByRole('button', { name: /guardar expediente local/i }).click();

  await page.reload();
  await expect(page.getByTestId('dta-rate')).toHaveValue('0.8');
  await page.getByRole('tab', { name: /origen t-mec/i }).click();
  await expect(page.locator('#tmec-reference-url')).toHaveValue('https://www.gob.mx/t-mec/rule');
  await expect(page.locator('#tmec-rule-reference')).toHaveValue('Capítulo 4, regla declarada');
  await expect(page.locator('#tmec-vcr-method')).toHaveValue('Valor de transacción');
  await expect(page.locator('#tmec-certification-reference')).toHaveValue('CERT-001');
  await expect(page.locator('#tmec-supplier-reference')).toHaveValue('SUP-001');
  await expect(page.locator('#tmec-bom-reference')).toHaveValue('BOM-001');
  await page.getByRole('tab', { name: /rrna y despacho/i }).click();
  await expect(page.locator('#rrna-reference-note')).toHaveValue('Aviso declarado');
});


test('saves an incomplete local draft while leaving its calculation trace unavailable', async ({ page }) => {
  await page.goto('/trade');
  await page.getByTestId('product-value').fill('');
  await page.getByTestId('customs-value').fill('');
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await page.getByRole('button', { name: /guardar expediente local/i }).click();

  const draft = await page.evaluate(() => JSON.parse(localStorage.getItem('arancel-mx-trade-draft')));
  expect(draft.form['product-value']).toBe('');
  expect(draft.form['customs-value']).toBe('');
  expect(draft.traceability).toBeNull();
});


test('clears selected release provenance when the tariff hypothesis is manually edited', async ({ page }) => {
  await page.goto('/trade');
  await serveStaticRecords(page, [{
    code: '85171301', description: 'Teléfono inteligente', igi: { value: 0, text: '0%' },
    dataset_version: 'data-2026.08.17',
  }]);
  await page.locator('#classification-query').fill('teléfono');
  await page.locator('#search-tariff').click();
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await page.locator('#classification-results button').click();
  await page.locator('#tariff-code').fill('85299099');
  await expect(page.getByTestId('igi-rate')).toHaveValue('');
  await expect(page.getByTestId('trade-context')).toBeHidden();
  await page.getByTestId('igi-rate').fill('0');
  await page.getByTestId('customs-value').fill('1000');
  await page.getByRole('tab', { name: /clasificación asistida/i }).click();
  await page.getByRole('button', { name: /guardar expediente local/i }).click();

  const draft = await page.evaluate(() => JSON.parse(localStorage.getItem('arancel-mx-trade-draft')));
  expect(draft.traceability.dataset).toEqual({ version: null, record_code: '85299099' });
  expect(draft.traceability.igi_rate_source).toBe('declared');
});

test('distinguishes an IGI loaded from the release from one edited by the user', async ({ page }) => {
  await serveStaticRecords(page, [{
    code: '85171301', igi: { kind: 'ad_valorem', value: 10, text: '10%' }, dataset_version: '2026.12.14.r0001',
  }]);
  await page.goto('/trade?code=85171301&release=data-2026.12.14.r0001');
  const rate = page.getByTestId('igi-rate');
  const result = page.getByTestId('import-result');
  const calculate = page.getByTestId('calculate-import');
  const save = page.getByRole('button', { name: /guardar expediente local/i });
  const savedTrace = () => page.evaluate(() => JSON.parse(localStorage.getItem('arancel-mx-trade-draft')).traceability);

  await expect(rate).toHaveValue('10');
  await page.getByTestId('customs-value').fill('1000');
  await calculate.click();
  await expect(result).toContainText('IGI tomado de la release consultada');
  await save.click();
  expect(await savedTrace()).toMatchObject({
    igi_rate_source: 'release', dataset: { version: '2026.12.14.r0001', record_code: '85171301' },
    assumptions: expect.arrayContaining([expect.stringMatching(/IGI se tomó de la release consultada/)]),
  });

  await page.goto('/trade');
  await expect(rate).toHaveValue('10');
  await calculate.click();
  await expect(result).toContainText('IGI tomado de la release consultada');
  await rate.fill('12');
  await expect(result).toContainText('Calcula de nuevo');
  await calculate.click();
  await expect(result).toContainText('IGI declarado para este escenario');
  await save.click();
  expect(await savedTrace()).toMatchObject({
    igi_rate_source: 'declared', rates_percent: { igi: 12 }, dataset: { version: '2026.12.14.r0001' },
  });
});


test('captures structured declared T-MEC evidence alongside the official reference without confirming preference', async ({ page }) => {
  await page.goto('/trade');
  await page.getByRole('tab', { name: /origen t-mec/i }).click();

  await page.locator('#tmec-code').fill('85171301');
  await page.locator('#tmec-origin').selectOption('MX');
  await page.locator('#tmec-suppliers').check();
  await page.locator('#tmec-bom').check();
  await page.locator('#tmec-reference-url').fill('https://www.gob.mx/t-mec/rule');
  await page.locator('#tmec-reference-consulted-at').fill('2026-08-20');
  await page.locator('#tmec-reference-note').fill('Regla declarada');
  await page.locator('#tmec-rule-reference').fill('Capítulo 4, regla específica revisada');
  await page.locator('#tmec-vcr-method').fill('Método de valor de transacción declarado');
  await page.locator('#tmec-certification-reference').fill('CERT-2026-001');
  await page.locator('#tmec-supplier-reference').fill('SUP-DECL-2026-004');
  await page.locator('#tmec-bom-reference').fill('BOM-2026-009');
  await page.locator('#tmec-bom-reference').press('Tab');

  await expect(page.getByTestId('tmec-result')).toContainText(/revisión documental requerida/i);
  await expect(page.getByTestId('tmec-result')).toContainText('CERT-2026-001');
  await expect(page.getByTestId('tmec-result')).toContainText(/no determina.*origen/i);
  await expect(page.getByTestId('tmec-origin-rules-source')).toHaveAttribute('href', /04_ESP_Reglas_de_Origen/);
  await expect(page.getByTestId('tmec-origin-procedures-source')).toHaveAttribute('href', /05ESPProcedimientosdeorigen/);
});


test('keeps the local draft action and search feedback available across the trade workflow', async ({ page }) => {
  await page.goto('/trade');

  await expect(page.getByRole('button', { name: /guardar expediente local/i })).toBeVisible();
  await expect(page.getByTestId('trade-draft-status')).toHaveText(/sin cambios guardados/i);

  await page.getByTestId('product-value').fill('2500');
  await expect(page.getByTestId('trade-draft-status')).toHaveText(/cambios sin guardar/i);
  await page.getByRole('button', { name: /guardar expediente local/i }).click();
  await expect(page.getByTestId('trade-draft-status')).toHaveText(/expediente guardado localmente/i);

  let releaseSearch;
  const gate = new Promise((resolve) => { releaseSearch = resolve; });
  await serveStaticRecords(page, [], { gate });
  await page.locator('#classification-query').fill('sin coincidencias');
  await page.locator('#search-tariff').click();
  await expect(page.locator('#classification-results')).toHaveAttribute('aria-busy', 'true');
  await expect(page.locator('#search-tariff')).toHaveText(/buscando/i);
  releaseSearch();
  await expect(page.locator('#classification-results')).toHaveAttribute('aria-busy', 'false');
  await expect(page.locator('#classification-results')).toContainText(/no se encontraron coincidencias/i);
});


test('lets a person clear the local trade draft from this browser', async ({ page }) => {
  await page.goto('/trade');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByRole('button', { name: /guardar expediente local/i }).click();
  await expect(page.getByTestId('trade-draft-status')).toContainText(/guardado/i);

  await page.getByRole('button', { name: /borrar expediente local/i }).click();

  await expect(page.getByTestId('trade-draft-status')).toContainText(/expediente local eliminado/i);
  await expect.poll(() => page.evaluate(() => localStorage.getItem('arancel-mx-trade-draft'))).toBeNull();
});

test('keeps the trade form available and explains when local storage cannot save', async ({ page }) => {
  await page.addInitScript(() => {
    const nativeSetItem = Storage.prototype.setItem;
    Storage.prototype.setItem = function setItem(key, value) {
      if (key === 'arancel-mx-trade-draft') {
        throw new DOMException('Storage quota exhausted', 'QuotaExceededError');
      }
      return nativeSetItem.call(this, key, value);
    };
  });
  await page.goto('/trade');
  await page.getByTestId('dta-rate').fill('0.8');
  await page.getByRole('button', { name: /guardar expediente local/i }).click();

  await expect(page.getByTestId('trade-draft-status')).toContainText(/no se pudo guardar.*almacenamiento/i);
  await expect(page.getByTestId('dta-rate')).toHaveValue('0.8');
});

test('preloads a verified tariff hypothesis from a record context without writing a draft', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', igi: { value: 0, text: '0%' }, dataset_version: 'data-2026.08.22' }]);

  await page.goto('/trade?code=85171301');

  await expect(page.locator('#tariff-code')).toHaveValue('85171301');
  await expect(page.getByTestId('igi-rate')).toHaveValue('0');
  await expect(page.getByTestId('trade-context')).toContainText('data-2026.08.22');
  await expect(page.getByTestId('rrna-matrix')).toContainText('Fracción propuesta: 85171301');
  await expect.poll(() => page.evaluate(() => localStorage.getItem('arancel-mx-trade-draft'))).toBeNull();
});

test('accepts a link whose release matches the published record', async ({ page }) => {
  await serveStaticRecords(page, [{
    code: '85171301', igi: { kind: 'exento', value: null, text: 'Ex.' }, dataset_version: '2026.12.14.r0001',
  }]);
  await page.goto('/trade?code=85171301&release=data-2026.12.14.r0001');

  await expect(page.getByTestId('igi-rate')).toHaveValue('0');
  await expect(page.getByTestId('trade-context')).toContainText('release 2026.12.14.r0001');
});

test('a NICO link inherits the published IGI of its fraction in the same release', async ({ page }) => {
  await serveStaticRecords(page, [
    { code: '01012101', igi: { kind: 'ad_valorem', value: 10, text: '10' }, dataset_version: '2026.12.19.r0002' },
    { code: '0101210100', igi: null, dataset_version: '2026.12.19.r0002' },
  ]);
  await page.goto('/trade?code=0101210100&release=data-2026.12.19.r0002');

  await expect(page.locator('#tariff-code')).toHaveValue('0101210100');
  await expect(page.getByTestId('igi-rate')).toHaveValue('10');
  await expect(page.getByTestId('trade-context')).toContainText('release 2026.12.19.r0002');
});

test('a NICO link does not inherit an IGI from a fraction of another release', async ({ page }) => {
  await serveStaticRecords(page, [
    { code: '01012101', igi: { kind: 'ad_valorem', value: 10, text: '10' }, dataset_version: '2026.12.19.r0001' },
    { code: '0101210100', igi: null, dataset_version: '2026.12.19.r0002' },
  ]);
  await page.goto('/trade?code=0101210100');

  await expect(page.locator('#tariff-code')).toHaveValue('0101210100');
  await expect(page.getByTestId('igi-rate')).toHaveValue('');
});

for (const scenario of ['corte distinto', 'tasa específica', 'ficha inaccesible']) {
  test(`clears a previous IGI when opening a new code with ${scenario}`, async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('arancel-mx-trade-draft', JSON.stringify({
      form: { 'tariff-code': '01012101', 'igi-rate': '25', 'customs-value': '1000' },
      traceability: { dataset: { record_code: '01012101', version: '2026.08.15' } },
    })));
    const record = {
      code: '85171301',
      igi: scenario === 'tasa específica'
        ? { kind: 'especifica', value: 5, text: '5 USD por pieza' }
        : { kind: 'ad_valorem', value: 10, text: '10%' },
      dataset_version: '2026.12.14.r0001',
    };
    await serveStaticRecords(page, [record]);
    if (scenario === 'ficha inaccesible') {
      await page.route('**/data/v1/records/85.json', (route) => route.abort());
    }
    const suffix = scenario === 'corte distinto' ? '&release=data-2026.12.13' : '';
    await page.goto(`/trade?code=85171301${suffix}`);

    await expect(page.locator('#tariff-code')).toHaveValue('85171301');
    await expect(page.getByTestId('igi-rate')).toHaveValue('');
    if (scenario === 'corte distinto') {
      await expect(page.getByTestId('trade-context')).toContainText('El corte solicitado no coincide');
    }
    if (scenario === 'tasa específica') {
      await expect(page.getByTestId('trade-context')).toContainText('5 USD por pieza');
    }
    await page.getByTestId('calculate-import').click();
    await expect(page.getByTestId('import-result')).toContainText('Indica una tasa IGI');
    await page.getByTestId('igi-rate').fill('0');
    await page.getByTestId('calculate-import').click();
    await expect(page.getByTestId('import-result')).toContainText('IGI estimado');
  });
}

test('reveals verified tariff matches from the primary search', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfono inteligente', igi: { value: 0, text: '0%' } }]);
  await page.goto('/trade');
  await page.locator('#trade-secondary-tools').evaluate((element) => { element.open = false; });
  await page.locator('#classification-query').fill('teléfono');
  await page.locator('#search-tariff').click();

  await expect(page.locator('#trade-secondary-tools')).toHaveJSProperty('open', true);
  await expect(page.locator('#classification-tab')).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('#classification-results')).toContainText('Teléfono inteligente');
});

test('follows the dark theme chosen on the rest of the site', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('theme', 'dark'));
  await page.goto('/trade');

  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(11, 27, 38)');
  await expect(page.getByTestId('customs-value')).toHaveCSS('background-color', 'rgb(14, 35, 48)');
});

test('stays light when no theme was chosen', async ({ page }) => {
  await page.goto('/trade');

  await expect(page.locator('html')).not.toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(251, 252, 253)');
});


for (const { edit, responseStatus } of [{ edit: 'tasa', responseStatus: 200 }, { edit: 'fracción', responseStatus: 503 }]) {
  test(`preserves the declared ${edit} when a pending record lookup completes`, async ({ page }) => {
    let unblockRecord;
    const gate = new Promise((resolve) => { unblockRecord = resolve; });
    await serveStaticRecords(page, [{
      code: '85171301',
      igi: { kind: 'ad_valorem', value: 10, text: '10%' },
      dataset_version: '2026.12.14.r0001',
    }]);
    await page.route('**/data/v1/records/85.json', async (route) => {
      await gate;
      if (responseStatus === 503) await route.fulfill({ status: 503, json: {} });
      else await route.fallback();
    });

    await page.goto('/trade?code=85171301&release=data-2026.12.14.r0001', { waitUntil: 'domcontentloaded' });
    await expect(page.getByTestId('trade-context')).toContainText('Consultando 85171301');
    const tariffCode = page.locator('#tariff-code');
    const rate = page.getByTestId('igi-rate');
    if (edit === 'fracción') await tariffCode.fill('01012101');
    await rate.fill('17');
    await page.getByTestId('customs-value').fill('1000');
    const response = page.waitForResponse('**/data/v1/records/85.json');
    unblockRecord();
    await response;
    await page.waitForLoadState('networkidle');

    await expect(rate).toHaveValue('17');
    await expect(tariffCode).toHaveValue(edit === 'fracción' ? '01012101' : '85171301');
    await expect(page.getByTestId('trade-context')).toBeHidden();
    await page.getByTestId('calculate-import').click();
    await expect(page.getByTestId('import-result')).toContainText('IGI declarado para este escenario');
  });
}
