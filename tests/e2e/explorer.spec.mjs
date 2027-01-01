import { readFile } from 'node:fs/promises';

import { expect, test } from '@playwright/test';

import { failStaticFile, serveStaticRecords } from './static-data.mjs';

test('serves the public marketing root and preserves the explorer handoff', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: /la tarifa de méxico, abierta y comprobable/i })).toBeVisible();
  await expect(page.getByText(/Apache-2\.0/i).first()).toBeVisible();
  await expect(page.getByRole('button', { name: /^buscar$/i })).toBeVisible();
});

test('serves the canonical favicon and renders one lockup in the public header', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('link[rel="icon"][href="/favicon.svg"]')).toHaveCount(1);
  await expect(page.locator('header .brand-lockup svg.brand-mark')).toHaveCount(1);
  const favicon = await page.request.get('/favicon.svg');
  expect(favicon.ok()).toBe(true);
  expect(favicon.headers()['content-type']).toContain('image/svg+xml');
});

test('defaults the public hero to Spanish and keeps English as an explicit option', async ({ page }) => {
  await page.goto('/');
  const language = page.getByLabel(/idioma de la interfaz/i);
  await expect(language).toHaveValue('es');
  await language.selectOption('en');
  await expect(page.getByRole('heading', { name: /mexico’s tariff, open and verifiable/i })).toBeVisible();
  await expect(page.getByRole('button', { name: /^search$/i })).toBeVisible();
});

test('keeps Spanish document semantics on routes that are not yet localized', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel(/idioma de la interfaz/i).selectOption('en');
  await page.goto('/chapters');
  await expect(page.locator('html')).toHaveAttribute('lang', 'es-MX');
});

test('keeps English document semantics on the verified-record compatibility alias', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel(/idioma de la interfaz/i).selectOption('en');
  await page.goto('/app/chapter/85');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
});

test('keeps suggestions dismissed when Escape is pressed during their debounce', async ({ page }) => {
  await page.goto('/app');
  const query = page.getByTestId('search-input');
  await query.fill('85');
  await query.press('Escape');
  await page.waitForTimeout(250);
  await expect(page.getByTestId('live-suggestions')).toHaveCount(0);
});

test('keeps the mobile header controls inside a 320 pixel viewport', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto('/');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await expect(page.getByRole('button', { name: /abrir menú de navegación/i })).toBeVisible();
});

test('uses the public metadata release in the release badge when it is available', async ({ page }) => {
  await page.route('**/data/v1/meta.json', (route) => route.fulfill({ json: { dataset_version: '2026.08.24' } }));
  await page.goto('/');
  await expect(page.getByTestId('release-pill')).toContainText('2026.08.24');
});

test('keeps the global navigation state and skip link accessible', async ({ page }) => {
  await page.goto('/');
  const skipLink = page.getByRole('link', { name: /saltar al contenido/i });
  await expect(skipLink).toHaveCSS('width', '1px');
  await expect(skipLink).toHaveCSS('height', '1px');
  await page.keyboard.press('Tab');
  await expect(skipLink).toBeFocused();
  await expect(skipLink).toBeVisible();
  await expect(skipLink).toHaveAttribute('href', '#main-content');

  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  const toggle = page.getByRole('button', { name: /abrir menú de navegación/i });
  await toggle.click();
  await expect(page.getByRole('button', { name: /cerrar menú de navegación/i })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: /abrir menú de navegación/i })).toBeFocused();
});

test('groups the header into four destinations and keeps every page reachable', async ({ page }) => {
  await page.goto('/');
  const navigation = page.getByLabel('Navegación principal');
  await expect(navigation.getByRole('link', { name: /^tarifa y nom$/i })).toHaveAttribute('href', '/app');
  await expect(navigation.getByRole('link', { name: /^simulador$/i })).toHaveAttribute('href', '/trade');
  await expect(navigation.getByRole('button', { name: /^datos y cambios$/i })).toBeVisible();
  const learn = navigation.getByRole('button', { name: /^moa y leyes$/i });
  await expect(learn).toHaveAttribute('aria-expanded', 'false');
  await learn.click();
  await expect(learn).toHaveAttribute('aria-expanded', 'true');
  await expect(navigation.getByRole('link', { name: /^contexto comercial$/i })).toHaveAttribute('href', '/trade-context');
  await page.keyboard.press('Escape');
  await expect(learn).toHaveAttribute('aria-expanded', 'false');
  await expect(learn).toBeFocused();
  await page.getByRole('banner').getByRole('link', { name: /^mis registros$/i }).click();
  await expect(page).toHaveURL(/\/records$/);
});

test('reaches the import estimator from the header and every page from the footer', async ({ page }) => {
  await page.goto('/');
  const estimator = page.getByRole('banner').getByRole('link', { name: /^simulador$/i });
  await expect(estimator).toHaveAttribute('href', '/trade');

  const footer = page.getByRole('contentinfo');
  const expected = { Explorar: '/app', Capítulos: '/chapters', Estimador: '/trade', 'Mis registros': '/records', 'Guía para empezar': '/learn', Glosario: '/glossary', Wiki: '/wiki', 'Guía MOA': '/moa', 'Contexto comercial': '/trade-context', Cifras: '/data', 'Mapas del comercio': '/maps', 'Cambios en el DOF': '/changes', Releases: '/releases', 'Análisis de releases': '/release-analytics', Documentación: '/documentation', Confianza: '/trust', Funciones: '/features', Comunidad: '/community' };
  for (const [name, href] of Object.entries(expected)) {
    await expect(footer.getByRole('link', { name, exact: true }), name).toHaveAttribute('href', href);
  }
  await footer.getByRole('link', { name: 'Releases', exact: true }).click();
  await expect(page).toHaveURL(/\/releases$/);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/releases públicos/i);
});

test('lists the estimator and the data pages in the mobile menu', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.getByRole('button', { name: /abrir menú de navegación/i }).click();
  const navigation = page.getByLabel('Navegación principal');
  await expect(navigation.getByRole('link', { name: /^simulador$/i })).toHaveAttribute('href', '/trade');
  await expect(navigation.getByRole('link', { name: /^releases$/i })).toHaveAttribute('href', '/releases');
  await expect(navigation.getByRole('link', { name: /^análisis de releases$/i })).toHaveAttribute('href', '/release-analytics');
});

test('teaches how to read a code from the Learn menu', async ({ page }) => {
  await page.goto('/');
  const navigation = page.getByLabel('Navegación principal');
  await navigation.getByRole('button', { name: /^moa y leyes$/i }).click();
  await navigation.getByRole('link', { name: /^guía para empezar$/i }).click();
  await expect(page).toHaveURL(/[/]learn$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/aprende a leer el arancel de méxico/i);
  await expect(page.getByRole('status').filter({ hasText: 'Capítulo' })).toContainText('2 dígitos');
  await page.getByRole('button', { name: /^13[ ]*subpartida$/i }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Subpartida' })).toContainText(/sistema armonizado/i);
  await page.getByText('¿Qué es la LIGIE y qué es la TIGIE?').click();
  await expect(page.getByText(/12 de diciembre de 2022/)).toBeVisible();
  await page.getByText('¿Sigue vigente SIAVI?').click();
  await expect(page.getByText(/dejó de actualizarse en febrero de 2022/)).toBeVisible();
  await expect(page.getByRole('link', { name: /aviso de siavi/i })).toHaveAttribute('href', 'https://www.snice.gob.mx/cs/avi/snice/hce.siavi.html');
});

test('lists every destination, grouped, in the mobile menu', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.getByRole('button', { name: /abrir menú de navegación/i }).click();
  const navigation = page.getByLabel('Navegación principal');
  await expect(navigation.getByRole('link', { name: /^glosario$/i })).toBeVisible();
  await expect(navigation.getByRole('link', { name: /^capítulos$/i })).toBeVisible();
  await expect(navigation.getByRole('link', { name: /^mis registros$/i })).toBeVisible();
});
test('offers verified examples as shortcuts into the explorer', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: '0101.21.01 00' }).click();
  await expect(page).toHaveURL(/\/app\?q=0101\.21\.01(%20|\+| )00/);
});
test('updates editorial metadata when the route changes', async ({ page }) => {
  await page.goto('/documentation');
  await expect(page).toHaveTitle(/empieza por el contrato y luego escribe la integración/i);
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /guías técnicas/i);
  await page.goto('/trust');
  await expect(page).toHaveTitle(/si la evidencia está incompleta, la release se detiene/i);
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /modelo de confianza/i);
});

test('recovers from an unknown route with a clear Explorer destination', async ({ page }) => {
  await page.goto('/');
  await page.evaluate(() => {
    window.history.pushState({}, '', '/ruta-inexistente');
    window.dispatchEvent(new PopStateEvent('popstate'));
  });
  await expect(page.getByRole('heading', { name: /page not found/i })).toBeVisible();
  await expect(page.getByRole('link', { name: /open explorer/i })).toHaveAttribute('href', '/app');
});

test('serves the local research records page without an account boundary', async ({ page }) => {
  await page.goto('/records');
  await expect(page.getByRole('heading', { name: /guarda evidencia a la que puedas volver/i })).toBeVisible();
  await expect(page.getByText(/se guardan solo en este navegador/i)).toBeVisible();
  await expect(page.getByRole('button', { name: /comprobar registro verificado/i })).toBeVisible();
});

test('serves verified chapter and fraction-change discovery routes', async ({ page }) => {
  await page.goto('/chapters');
  await expect(page.getByRole('heading', { name: /capítulos, familias y jerarquía/i })).toBeVisible();
  await page.goto('/changes');
  await expect(page.getByRole('heading', { name: /cambios del dof a los códigos arancelarios/i })).toBeVisible();
});


test('identifies the chapter fallback when verified indexes are unavailable', async ({ page }) => {
  await failStaticFile(page, 'sections.json');
  await failStaticFile(page, 'chapters.json');
  await page.goto('/chapters');
  await expect(page.getByRole('status')).toContainText(/índice verificado no disponible.*navegación incluida/i);
  await expect(page.getByRole('button', { name: /^sección I /i })).toBeVisible();
});

test('opens a verified chapter section and family hierarchy from the keyboard', async ({ page }) => {
  await page.goto('/chapters');
  const section = page.getByRole('button', { name: /^sección I /i });
  await section.focus();
  await page.keyboard.press('Enter');
  const chapter = page.getByRole('button', { name: /capítulo 01/i });
  await expect(chapter).toBeVisible();
  await chapter.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('button', { name: /partida · familia HS4.*01\.01/i })).toBeVisible();
});

test('lists chapter 98 under its own section and expands the tree down to the NICO', async ({ page }) => {
  await page.goto('/chapters');
  const section = page.getByRole('button', { name: /^sección XXII /i });
  await expect(section).toBeVisible();
  await expect(section).toContainText('98');
  await page.getByRole('button', { name: /^sección I /i }).click();
  await page.getByRole('button', { name: /capítulo 01/i }).click();
  const tree = page.locator('.tree').first();
  await tree.getByRole('button', { name: /partida · familia HS4 01\.01/i }).click();
  await tree.getByRole('button', { name: /subpartida · HS6 0101\.21/i }).click();
  await tree.getByRole('button', { name: /fracción 0101\.21\.01 ·/i }).click();
  const nico = tree.locator('li', { hasText: 'NICO 0101.21.01 00' }).last();
  await expect(nico).toBeVisible();
  await expect(nico.getByRole('link', { name: /ver ficha 0101\.21\.01 00/i })).toHaveAttribute('href', '/app/record/0101210100');
});

test('never invents a family code when a chapter file cannot be loaded', async ({ page }) => {
  await failStaticFile(page, 'records/85.json');
  await page.goto('/chapters');
  await page.getByRole('button', { name: /^sección XVI /i }).click();
  await page.getByRole('button', { name: /capítulo 85/i }).click();
  await expect(page.getByText(/no se pudo cargar el detalle del capítulo 85/i)).toBeVisible();
  await expect(page.getByRole('button', { name: /reintentar/i })).toBeVisible();
  await expect(page.getByText('85.01')).toHaveCount(0);
});

test('opens matching chapter paths while a person filters the visual tree', async ({ page }) => {
  await page.goto('/chapters');
  await page.getByRole('searchbox', { name: /buscar capítulo/i }).fill('01');
  // The chapter families can announce their own loading status at the same moment, so pick the filter's one.
  await expect(page.getByRole('status').filter({ hasText: /capítulos coinciden/i })).toBeVisible();
  await expect(page.getByRole('button', { name: /capítulo 01/i })).toBeVisible();
});

test('shows INEGI’s trade balance from the saved copy when the live function is unavailable', async ({ page }) => {
  await page.route('**/api/trade_balance', (route) => route.fulfill({ status: 502, json: { status: 'upstream_unavailable' } }));
  await page.goto('/trade-context');
  const balance = page.getByTestId('trade-balance');
  await expect(balance.getByRole('heading', { level: 2 })).toHaveText(/^Exportaciones e importaciones, \d{4}–\d{4}$/);
  await expect(balance.getByRole('row', { name: /^2025/ })).toContainText('+209.4');
  await expect(balance.getByRole('row', { name: /^2022/ })).toContainText('−28,107.9');
  await expect(balance.getByRole('link', { name: /^INEGI · Balanza Comercial/ })).toHaveAttribute('href', 'https://www.inegi.org.mx/temas/balanza/');
  await expect(balance).toHaveAttribute('data-live', 'false');
  await expect(balance).toContainText('Copia guardada de la API del INEGI');
});

test('replaces the saved copy with figures computed from the live INEGI series', async ({ page }) => {
  const observation = (year, month, value) => ({ TIME_PERIOD: `${year}/${String(month).padStart(2, '0')}`, OBS_VALUE: String(value) });
  const series = (id, value) => ({ INDICADOR: id, OBSERVATIONS: [...Array(12 * 12)].map((_, index) => observation(2014 + Math.floor(index / 12), (index % 12) + 1, value)) });
  await page.route('**/api/trade_balance', (route) => route.fulfill({ json: { Series: [series('33860', 100), series('33861', 90), series('33229', 10)] } }));
  await page.goto('/trade-context');
  const balance = page.getByTestId('trade-balance');
  await expect(balance).toHaveAttribute('data-live', 'true');
  await expect(balance.getByRole('heading', { level: 2 })).toHaveText('Exportaciones e importaciones, 2016–2025');
  await expect(balance.getByRole('row', { name: /^2025/ })).toContainText('1,200.0');
  await expect(balance).toContainText('Datos en vivo de la API del INEGI');
});

test('tells the trade story: what is bought and sold, and which states export', async ({ page }) => {
  await page.route('**/api/trade_balance', (route) => route.fulfill({ status: 502, json: {} }));
  await page.goto('/trade-context');
  await expect(page.getByTestId('trade-balance-headline')).toContainText('En 2025 México compró casi lo mismo que vendió');
  const structure = page.getByTestId('trade-structure');
  await expect(structure.getByRole('img', { name: /Manufacturas: 92\.3 %/ })).toBeVisible();
  const states = page.getByTestId('state-exports');
  await expect(states.getByRole('heading', { level: 2 })).toContainText('5 estados concentran 63.5 % de las exportaciones estatales medidas por ETEF');
  await states.getByRole('button', { name: /^Jalisco: 12\.1 %/ }).click();
  await states.getByRole('button', { name: 'Por habitante' }).click();
  await expect(states.getByRole('button', { name: /^Jalisco: \$\d/ })).toBeVisible();
  await expect(states.getByRole('heading', { level: 3, name: 'Jalisco' })).toBeVisible();
  await expect(states).toContainText('+130.8 %');
  await states.getByText('Ver la tabla de los 32 estados').click();
  await expect(states.getByRole('row', { name: /^1 Chihuahua/ })).toContainText('49,027.5');
});

test('serves the source-cited trade-context and ANAM MOA routes', async ({ page }) => {
  await page.goto('/trade-context');
  await expect(page.getByRole('heading', { name: /comercio exterior: datos para entender el contexto/i })).toBeVisible();
  await expect(page.getByRole('link', { name: /abrir BCMM de INEGI/i }).first()).toHaveAttribute('href', 'https://www.inegi.org.mx/programas/comext/default.html');
  await page.goto('/moa');
  await expect(page.getByRole('heading', { name: /manual de operación aduanera, en contexto/i })).toBeVisible();
  await expect(page.getByRole('link', { name: /abrir manual de ANAM/i })).toHaveAttribute('href', 'https://www.anam.gob.mx/manual-de-operacion-aduanera-moa/');
  const articles = page.getByRole('region', { name: 'Artículos de la Ley Aduanera' });
  for (const article of ['16-A', '35', '36', '36-A', '40', '47', '48', '49 bis', '59-A', '90']) {
    await expect(articles.getByRole('link', { name: `Leer el artículo ${article}`, exact: true })).toHaveAttribute('href', 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LAdua.pdf');
  }
  await expect(articles.getByRole('link', { name: /abrir vucem/i })).toHaveAttribute('href', 'https://www.ventanillaunica.gob.mx/vucem/index.html');
  await expect(articles.getByText(/criterios de clasificación dentro de los 30 días/)).toBeVisible();
  await expect(articles.getByRole('link', { name: 'Tratados de comercio exterior en SNICE' })).toHaveAttribute('href', 'https://www.snice.gob.mx/cs/avi/snice/tratados.html');
});

test('serves ANAM source-indexed wiki and searchable glossary routes', async ({ page }) => {
  await page.goto('/wiki');
  await expect(page.getByRole('heading', { name: /normatividad, con su origen visible/i })).toBeVisible();
  await expect(page.getByRole('link', { name: /abrir normatividad ANAM/i })).toHaveAttribute('href', 'https://www.anam.gob.mx/normatividad_2022/');
  await page.goto('/glossary');
  await expect(page.getByRole('heading', { name: /definiciones, con atribución visible/i })).toBeVisible();
  await page.getByRole('textbox', { name: /buscar en el glosario ANAM/i }).fill('Aduana');
  await expect(page.getByTestId('anam-glossary-results')).toContainText('Aduana');
  await expect(page.getByRole('link', { name: /abrir glosario ANAM/i })).toHaveAttribute('href', 'https://www.anam.gob.mx/glosario-anam/');
});

test('links the IMMEX guide and labels announced measures separately', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/wiki');
  await page.getByRole('link', { name: 'Consultar IMMEX e IMMEX 4.0' }).click();
  await expect(page).toHaveURL(/\/wiki#immex$/);
  const guide = page.getByRole('region', { name: 'IMMEX e IMMEX 4.0' });
  await expect(guide.getByRole('heading', { name: 'Programa IMMEX vigente' })).toBeVisible();
  await expect(guide.getByRole('heading', { name: 'Medidas anunciadas de IMMEX 4.0' })).toBeVisible();
  // IMMEX 4.0 is a proposal until the DOF publishes it: no deadline or evaluation period may read as law in force.
  const status = guide.getByTestId('immex40-status');
  await expect(status).toContainText('no una norma vigente');
  await expect(status.getByRole('link', { name: 'Histórico del DOF en SNICE' })).toHaveAttribute('href', 'https://www.snice.gob.mx/cs/avi/snice/historicos.dof.html');
  await expect(guide).not.toContainText('Evaluación semestral de riesgo');
  await expect(guide).toContainText('no fija ninguno de estos plazos');
  await expect(guide.getByRole('link', { name: 'Decreto de la Ventanilla Única' })).toHaveAttribute('href', /\/5786598$/);
  await expect(guide.getByRole('link', { name: 'Consultar fracción y NICO' })).toHaveAttribute('href', '/app');
  await page.reload();
  const heading = guide.getByRole('heading', { name: 'IMMEX e IMMEX 4.0' });
  await expect(heading).toBeInViewport();
  await expect.poll(async () => {
    const header = await page.locator('.site-header').boundingBox();
    const title = await heading.boundingBox();
    return Boolean(header && title && title.y >= header.y + header.height);
  }).toBe(true);
});

test('serves the homepage-aligned verified explorer', async ({ page }) => {
  await page.goto('/app');
  await expect(page.getByRole('heading', { name: /explora una referencia arancelaria/i })).toBeVisible();
  await expect(page.getByTestId('search-input')).toBeVisible();
  await expect(page.getByTestId('example-fraction')).toContainText(/IGI/i);
  await expect(page.getByRole('link', { name: /explorar árbol visual/i })).toHaveAttribute('href', '/chapters');
});

test('shows possible verified paths while a person types without requiring a submit', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos inteligentes', level: 'fraccion8', dataset_version: '2026.08.15' }]);
  await page.goto('/app');
  await page.getByTestId('search-input').fill('teléfonos');
  const suggestions = page.getByTestId('live-suggestions');
  await expect(suggestions).toContainText(/rutas verificadas posibles/i);
  await expect(suggestions.getByRole('option', { name: /8517\.13\.01/i })).toBeVisible();
  await suggestions.getByRole('option', { name: /8517\.13\.01/i }).click();
  await expect(page).toHaveURL(/\/app\/record\/85171301$/);
});

test('summarizes a publication by chapter and narrows the fraction table from it', async ({ page }) => {
  await page.goto('/changes/ref02');
  const summary = page.getByTestId('dof-chapter-summary');
  await expect(summary).toBeVisible();
  const first = summary.locator('tbody tr').first();
  await expect(first).toContainText('Capítulo 72');
  await expect(first).toContainText('35% × 126');
  await first.getByRole('button', { name: /ver fracciones/i }).click();
  await expect(page.locator('#rows-filter')).toHaveValue('72');
  await expect(page.getByTestId('dof-chapter-summary-more')).toBeVisible();
  await page.getByTestId('dof-chapter-summary-more').click();
  expect(await summary.locator('tbody tr').count()).toBeGreaterThan(10);
});

test('lists the other fractions of the heading with their IGI and links to them', async ({ page }) => {
  await page.goto('/app/record/85171301');
  const siblings = page.getByTestId('sibling-fractions');
  await expect(siblings).toContainText(/otras fracciones de la partida 85\.17/i);
  await expect(siblings.getByRole('link', { name: /8517\.13\.01/ })).toHaveCount(0);
  const before = await siblings.locator('li').count();
  await page.getByTestId('sibling-fractions-more').click();
  expect(await siblings.locator('li').count()).toBeGreaterThan(before);
  await expect(page.getByTestId('sibling-fractions-more')).toHaveCount(0);
  await siblings.getByRole('link', { name: /8517\.14\.91/ }).click();
  await expect(page).toHaveURL(/\/app\/record\/85171491$/);
});

test('shows the NOM the annex lists for a fraction with its limit, source and the not-a-determination note', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({
    json: {
      sources: { annex: { source_url: 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/anexo.pdf', sha256: 'a'.repeat(64) } },
      requirements: [
        { fraction8: '85171301', numeral: 1, numeral_meaning: 'import_noms', section: null, nom: 'NOM-208-SCFI-2016', scope: 'Únicamente: equipos de radiocomunicación', nico: [], annex_page: 600, source_document_id: 'annex' },
        { fraction8: '85171301', numeral: 3, numeral_meaning: 'commercial_information_noms', section: 'III', nom: 'NOM-024-SCFI-2013', scope: null, nico: [], annex_page: 700, source_document_id: 'annex' },
      ],
    },
  }));
  await page.goto('/app/record/85171301');
  const nom = page.getByTestId('nom-requirements');
  await expect(nom).toContainText(/NOM que el anexo lista para esta fracción/i);
  await expect(nom).toContainText(/no determina si tu producto está sujeto/i);
  await expect(nom).toContainText('NOM-208-SCFI-2016');
  await expect(nom).toContainText(/Acotación del anexo: Únicamente: equipos de radiocomunicación/);
  await expect(nom).toContainText(/Importación sujeta a NOM \(regla 2\.4\.3\)/);
  await expect(nom).toContainText(/Información comercial y sanitaria en importación/);
  await expect(nom.getByRole('link', { name: /Anexo 2\.4\.1/ }).first()).toHaveAttribute('href', /snice\.gob\.mx/);
  await expect(nom).toContainText(/página 600/);
});

test('keeps showing the NOM, and says which release they come from, when the annex could not be read today', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({
    json: {
      annex: { status: 'carried_forward', carried_from: '2026.11.19' },
      sources: { annex: { source_url: 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/anexo.pdf', sha256: 'a'.repeat(64) } },
      requirements: [{ fraction8: '85171301', numeral: 1, numeral_meaning: 'import_noms', section: null, nom: 'NOM-208-SCFI-2016', scope: null, nico: [], annex_page: 600, source_document_id: 'annex' }],
    },
  }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('nom-requirements')).toContainText('NOM-208-SCFI-2016');
  await expect(page.getByTestId('nom-carried')).toContainText(/no se pudo leer el Anexo 2\.4\.1 vigente.*2026\.11\.19/i);
});

test('shows no NOM block when the release has no regulations file or the fraction is not listed', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({ json: { sources: {}, requirements: [] } }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('result-card')).toBeVisible();
  await expect(page.getByRole('paragraph').filter({ hasText: 'Teléfonos móviles.' })).toBeVisible();
  await expect(page.getByTestId('nom-requirements')).toHaveCount(0);
  await expect(page.getByTestId('nom-unknown')).toContainText(/no se puede saber si esta fracción aparece/i);
  await expect(page.getByTestId('nom-none')).toHaveCount(0);
});

test('says a fraction is missing from the annex of an earlier release when today\'s annex could not be read', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({ json: { annex: { status: 'carried_forward', carried_from: '2026.11.19' }, sources: {}, requirements: [] } }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('nom-none-carried')).toContainText(/no aparece en el Anexo 2\.4\.1 tal como se leyó en una release anterior.*2026\.11\.19/i);
  await expect(page.getByTestId('nom-none')).toHaveCount(0);
  await expect(page.getByTestId('nom-unknown')).toHaveCount(0);
});

test('downloads the record as Markdown with its release, NOM and the not-official notice', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await serveStaticRecords(page, [
    { code: '85171301', description: 'Teléfonos móviles.', igi: { text: 'Ex.', kind: 'exento', value: 0 }, effective_from: '2022-12-12' },
    { code: '8517130100', description: 'Teléfonos móviles.' },
  ]);
  const title = 'FRACCIONESARANCELARIAS-LIGIE_20261014-20261014.xlsx';
  const sourceUrl = `https://www.snice.gob.mx/~oracle/SNICE_DOCS/${title}`;
  await page.route('**/data/v1/provenance/85.json', (route) => route.fulfill({
    json: { sources: { tariff: { title, authority: 'Secretaría de Economía / SNICE', source_url: sourceUrl } }, links: { '85171301': [['tariff', 'rate', true]] } },
  }));
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({
    json: {
      annex: { status: 'available' },
      sources: { annex: { source_url: 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/anexo.pdf', sha256: 'a'.repeat(64) } },
      requirements: [{ fraction8: '85171301', numeral: 3, numeral_meaning: 'commercial_information_noms', section: null, nom: 'NOM-024-SCFI-2013', scope: null, nico: [{ nico: '00', description: 'Teléfonos móviles.' }, { nico: '99', description: 'Otro equipo.' }], annex_page: 700, source_document_id: 'annex' }],
    },
  }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('nom-requirements')).toContainText('NOM-024-SCFI-2013');
  const qualifiers = page.getByRole('list', { name: 'NICO citados en el anexo' });
  await expect(qualifiers.getByRole('listitem').filter({ hasText: 'NICO 00' })).not.toContainText('Sin coincidencia');
  await expect(qualifiers.getByRole('listitem').filter({ hasText: 'NICO 99' })).toContainText('Sin coincidencia en el catálogo NICO de este corte.');
  await expect(page.getByTestId('rate-validity')).toContainText('desde 2022-12-12');
  const provenance = page.locator('#record-provenance');
  await expect(provenance.getByRole('link', { name: title })).toHaveAttribute('href', sourceUrl);
  await expect(provenance).toContainText('Secretaría de Economía / SNICE');
  expect(await provenance.evaluate((section) => section.scrollWidth)).toBeLessThanOrEqual(320);
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('download-ficha-md').click()]);
  expect(download.suggestedFilename()).toBe('arancel-mx-85171301.md');
  const text = await (await download.createReadStream()).toArray().then((chunks) => Buffer.concat(chunks).toString('utf8'));
  expect(text).toMatch(/^# Ficha arancelaria 8517\.13\.01/);
  expect(text).toContain('Teléfonos móviles.');
  expect(text).toContain('| IGI (importación) | Ex. |');
  expect(text).toContain(sourceUrl);
  expect(text).toContain('Secretaría de Economía / SNICE');
  expect(text).toMatch(/NOM-024-SCFI-2013/);
  expect(text).toContain('NICO citado en el anexo 99 · Otro equipo.');
  expect(text).toMatch(/No es una clasificación arancelaria oficial/);
});

test('labels a fallback ficha as an example and hides the verified exports', async ({ page }) => {
  await failStaticFile(page, 'records/85.json');
  await page.goto('/app/record/85171301');
  await expect(page.getByText('EJEMPLO DE CONSULTA')).toBeVisible();
  await expect(page.getByTestId('download-ficha-md')).toHaveCount(0);
  await expect(page.getByTestId('print-ficha')).toHaveCount(0);
  await expect(page.getByTestId('copy-citation')).toHaveCount(0);
  await expect(page.locator('#record-nico')).toHaveCount(0);
});

test('shows the published NICO children and distinguishes a fraction without them', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await serveStaticRecords(page, [
    { code: '01012101', description: 'Caballos reproductores.' },
    { code: '0101210100', description: 'Reproductores de raza pura.' },
    { code: '03028902', description: 'Totoaba.' },
  ]);
  await page.goto('/app/record/01012101');
  const nico = page.getByRole('region', { name: 'NICO en este corte' });
  await expect(nico.getByRole('link', { name: /0101\.21\.01 00/ })).toHaveAttribute('href', '/app/record/0101210100');
  await expect(nico).toContainText('Reproductores de raza pura.');
  expect(await nico.evaluate((section) => section.scrollWidth)).toBeLessThanOrEqual(320);

  await page.goto('/app/record/03028902');
  await expect(nico).toContainText('Este corte no contiene NICO para esta fracción.');
  await expect(nico.getByRole('link')).toHaveCount(1);
  await expect(nico.getByRole('link', { name: /Consultar NICO en SNICE/ })).toHaveAttribute('href', /ligie\.nico2022\.html$/);
});

test('shows the prior permit alongside the automotive fraction exemption', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '98030001', description: 'Partes para ensamble automotriz.', igi: 'Ex.', ige: 'Ex.' }]);
  await page.goto('/app/record/98030001');
  await expect(page.getByTestId('result-card').locator('.record-metrics')).toContainText('Ex.');
  const permit = page.getByRole('region', { name: 'Permiso previo de importación' });
  await expect(permit).toContainText('importación definitiva o depósito fiscal');
  await expect(permit).toContainText('30 de octubre de 2026');
  await expect(permit.getByRole('link')).toHaveAttribute('href', /codigo=5802465/);
});

test('shows IMMEX annex evidence on matching fractions and their NICO', async ({ page }) => {
  await serveStaticRecords(page, [
    { code: '64011001', description: 'Calzado con puntera metálica de protección.' },
    { code: '6401100100', description: 'Calzado con puntera metálica de protección.', level: 'nico10', parent_code: '64011001' },
    { code: '17011205', description: 'De remolacha.' },
    { code: '71129102', description: 'De oro o de chapado de oro.' },
  ]);
  const guide = page.getByRole('region', { name: 'Anexos IMMEX' });

  await page.goto('/app/record/6401100100');
  await expect(guide).toContainText('6401.10.01');
  await expect(guide.getByRole('heading', { name: /Anexo I · Mercancía excluida/ })).toBeVisible();
  await expect(guide.getByRole('link', { name: 'Reforma del Anexo I en el DOF' })).toHaveAttribute('href', /\/5766797$/);

  await page.goto('/app/record/17011205');
  await expect(guide.getByRole('heading', { name: /Anexo I · Restricción con excepción/ })).toBeVisible();
  await expect(guide.getByRole('heading', { name: /Anexo II · Apartado A/ })).toBeVisible();
  await expect(guide).toContainText('programa de reexportación de azúcar');

  await page.goto('/app/record/71129102');
  await expect(guide.getByRole('heading', { name: /Anexo II · Apartado E/ })).toBeVisible();
  await expect(guide.getByRole('heading', { name: /Anexo I · / })).toHaveCount(0);
  await expect(guide.getByRole('link', { name: 'Guía IMMEX e IMMEX 4.0' })).toHaveAttribute('href', '/wiki#immex');
});

test('shows the National Notes of the chapter and flags the ones that cite the heading', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/national-notes/85.json', (route) => route.fulfill({ json: [
    { chapter: '85', note_number: '10', text: 'En la partida 85.17 se encuentran comprendidos los dispositivos llamados "Smartphones".', source_document_id: 'notes', scope_type: 'chapter', scope_value: '85', applicability_basis: 'explicit' },
    { chapter: '85', note_number: '1', text: 'Para efectos de este Capítulo: circuitos de la partida 85.34. <b>sin html</b>', source_document_id: 'notes', scope_type: 'chapter', scope_value: '85', applicability_basis: 'explicit' },
    { chapter: '85', note_number: '1', text: 'No obstante lo dispuesto en la Nota 1 de la Sección XVI.', source_document_id: 'notes', scope_type: 'section', scope_value: 'XVI', applicability_basis: 'explicit' },
  ] }));
  await page.goto('/app/record/85171301');
  const notes = page.getByTestId('national-notes');
  await expect(page.getByTestId('national-notes-summary')).toHaveText('3 notas; 1 menciona la partida 85.17');
  await page.getByTestId('national-notes-summary').click();
  await expect(notes.getByRole('heading', { name: 'Sección XVI' })).toBeVisible();
  await expect(notes.getByRole('heading', { name: 'Capítulo 85' })).toBeVisible();
  await expect(notes.locator('li').nth(1)).toContainText('Nota 1');
  await expect(notes.locator('li').nth(2)).toContainText('Menciona la partida 85.17');
  await expect(notes).toContainText('<b>sin html</b>');
  await expect(notes.getByRole('link', { name: /Notas Nacionales publicadas en el DOF/ })).toHaveAttribute('href', /^https:\/\/dof\.gob\.mx\//);
});

test('shows the INEGI SCIAN class of a fraction from its NICO, as a statistical correlation', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.goto('/app/record/85171301');
  const scian = page.getByTestId('scian');
  await expect(scian.getByRole('heading', { name: 'Clases SCIAN de los NICO de esta fracción' })).toBeVisible();
  await expect(page.getByTestId('scian-classes')).toContainText('334220');
  await expect(scian).toContainText('no es una clasificación arancelaria ni regulatoria');
  await expect(scian.getByRole('link', { name: /tabla de correlación TIGIE-SCIAN/ })).toHaveAttribute('href', /^https:\/\/www\.inegi\.org\.mx\/contenidos\/app\/tigie\//);
});

test('says the release has no National Notes for a chapter instead of hiding the section', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/national-notes/85.json', (route) => route.fulfill({ json: [] }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('national-notes-none')).toContainText('no registra Notas Nacionales');
});

test('says plainly when the annex has no NOM for the fraction, and when the release lacks annex data', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({ json: { annex: { status: 'available' }, sources: {}, requirements: [] } }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('nom-none')).toContainText(/no aparece en el Anexo 2\.4\.1/i);
  await expect(page.getByTestId('nom-requirements')).toHaveCount(0);

  await page.route('**/data/v1/regulations/85.json', (route) => route.fulfill({ json: { annex: { status: 'unavailable' }, sources: {}, requirements: [] } }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('nom-unavailable')).toContainText(/no están disponibles en esta release/i);
  await expect(page.getByTestId('nom-none')).toHaveCount(0);
});

test('looks up a complete tariff fraction with evidence and a decision tree', async ({ page }) => {
  await page.goto('/app');
  await page.getByTestId('search-input').fill('8517.13.01');
  await page.getByTestId('search-submit').click();
  const card = page.getByTestId('result-card').first();
  await expect(card).toContainText('8517.13.01');
  await expect(card).toContainText(/teléfonos inteligentes/i);
  await expect(page.getByTestId('hierarchy-card')).toContainText(/árbol de decisión progresivo/i);
  await expect(page.getByTestId('tree-filter-status')).toContainText('8517.13.01');
  await expect(page.getByRole('status')).toHaveText(/registro verificado listo/i);
  await expect(page.getByRole('link', { name: /API JSON/i })).toHaveAttribute('href', /\/data\/v1\/records\/85\.json$/);
});

test('names the fraction in the tab title and the share metadata of a record', async ({ page }) => {
  await page.goto('/app/record/85171301');
  await expect(page).toHaveTitle(/8517[.]13[.]01 · Teléfonos inteligentes/);
  await expect(page.locator('meta[property="og:title"]')).toHaveAttribute('content', /8517[.]13[.]01/);
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /^Ficha verificada 8517[.]13[.]01/);
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', 'https://arancel-mx.vercel.app/app/record/85171301');
});

test('jumps between the sections of a record from its own navigation', async ({ page }) => {
  await page.goto('/app/record/85171301');
  const jump = page.getByRole('navigation', { name: /secciones de la ficha/i });
  await expect(jump.getByRole('link')).toHaveText(['Resumen', 'Jerarquía', 'NICO', 'Procedencia']);
  await jump.getByRole('link', { name: 'Procedencia' }).click();
  await expect(page).toHaveURL(/#record-provenance$/);
  await expect(page.locator('#record-provenance')).toBeInViewport();
  await jump.getByRole('link', { name: 'Jerarquía' }).click();
  await expect(page.getByTestId('hierarchy-card')).toBeInViewport();
});

test('retries a direct record request without leaving the record route', async ({ page }) => {
  const failures = await failStaticFile(page, 'records/99.json');
  await page.goto('/app/record/99999999');
  await expect(page.getByRole('heading', { name: /no está disponible temporalmente/i })).toBeVisible();
  await page.getByRole('button', { name: /reintentar/i }).click();
  await expect.poll(() => failures.attempts).toBeGreaterThan(1);
  await expect(page).toHaveURL(/\/app\/record\/99999999$/);
});

test('links fraction and NICO cards to the estimator with their release', async ({ page }) => {
  await serveStaticRecords(page, [
    { code: '01012101', igi: { kind: 'exento', value: 0, text: 'Ex.' } },
    { code: '0101210100' },
  ]);
  await page.goto('/app/record/01012101');
  const fractionCard = page.getByTestId('result-card');
  await expect(fractionCard).toContainText('0101.21.01');
  await expect(fractionCard.locator('.record-metrics').getByText('IGI', { exact: true })).toBeVisible();
  await expect(fractionCard.locator('.record-metrics').getByText('IGE', { exact: true })).toBeVisible();
  await expect(fractionCard.getByTestId('open-estimate')).toHaveAttribute('href', '/trade?code=01012101&release=data-2026.08.15');

  await page.goto('/app/record/0101210100');
  const nicoCard = page.getByTestId('result-card');
  await expect(nicoCard).toContainText('0101.21.01 00');
  await expect(nicoCard.getByText('IGI e IGE de la fracción')).toContainText('0101.21.01');
  await expect(nicoCard.getByTestId('open-estimate')).toHaveAttribute('href', '/trade?code=0101210100&release=data-2026.08.15');

  await page.goto('/app/record/01');
  await expect(page.getByTestId('result-card').getByTestId('open-estimate')).toHaveCount(0);
  await expect(page.getByTestId('estimate-guidance')).toContainText(/fracción de 8 dígitos o un NICO de 10 dígitos/i);
  await expect(page.getByTestId('estimate-guidance').getByRole('link', { name: /buscar una fracción compatible/i })).toHaveAttribute('href', '/app?q=01');
});

test('opens the estimator with the fraction and its verified intraday release', async ({ page }) => {
  await serveStaticRecords(page, [{
    code: '85171301', description: 'Teléfonos inteligentes', dataset_version: '2026.12.14.r0001',
    igi: { kind: 'exento', value: null, text: 'Ex.' },
  }]);
  await page.goto('/app/record/85171301');
  await page.getByTestId('open-estimate').click();
  await expect(page).toHaveURL(/\/trade\?code=85171301&release=data-2026\.12\.14\.r0001$/);
  await expect(page.getByTestId('trade-context')).toContainText('release 2026.12.14.r0001');
  await expect(page.getByTestId('igi-rate')).toHaveValue('0');
});

test('renders every non-fraction direct record without rate fields or a page error', async ({ page }) => {
  for (const { code, formatted } of [
    { code: '01', formatted: '01' },
    { code: '0101', formatted: '01.01' },
    { code: '010121', formatted: '0101.21' },
    { code: '0101210100', formatted: '0101.21.01 00' },
  ]) {
    await page.goto(`/app/record/${code}`);
    await expect(page.getByText(/an unexpected error occurred/i)).toHaveCount(0);
    const card = page.getByTestId('result-card');
    await expect(card).toContainText(formatted);
    await expect(card.locator('.record-metrics')).not.toContainText(/\bIG[IE]\b/);
  }
});


test('narrows the visible decision-tree path from an entered fraction prefix', async ({ page }) => {
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('hierarchy-card')).toBeVisible();
  await expect(page.getByRole('searchbox', { name: /filtrar esta jerarquía por un código padre/i })).toBeVisible();
  await page.getByTestId('search-input').fill('8517');
  await expect(page.getByTestId('tree-filter-status')).toContainText('85.17');
  await expect(page.getByRole('button', { name: /apply filter/i })).toHaveCount(0);
  await expect(page.getByTestId('hierarchy-card')).toContainText(/capítulo HS2/i);
});

test('searches verified descriptions from input and quick action', async ({ page }) => {
  await page.goto('/app');
  await page.getByTestId('search-input').fill('teléfonos');
  await page.getByTestId('search-submit').click();
  await expect(page.getByTestId('result-card').first()).toContainText(/teléfonos/i);
  await expect(page.getByRole('status')).toContainText(/resultados verificados encontrados/i);
  await page.goto('/app');
  await page.getByRole('button', { name: /probar teléfonos/i }).click();
  await expect(page).toHaveURL(/\/app\?q=tel%C3%A9fonos$/);
  await expect(page.getByTestId('search-input')).toHaveValue('teléfonos');
  await expect(page.getByTestId('result-card').first()).toContainText(/teléfonos/i);
});

test('explains when a query is required without changing the workspace', async ({ page }) => {
  await page.goto('/app');
  await page.getByTestId('search-submit').click();
  await expect(page.getByRole('status')).toContainText(/ingresa un código arancelario/i);
  await expect(page.getByRole('heading', { name: /ingresa un código completo o una descripción/i })).toBeVisible();
});

test('opens shared and durable explorer URLs', async ({ page }) => {
  await page.goto('/app?q=85171301');
  await expect(page.getByTestId('search-input')).toHaveValue('85171301');
  await expect(page.getByTestId('result-card')).toContainText(/teléfonos inteligentes/i);
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('result-card')).toContainText(/teléfonos inteligentes/i);
  await expect(page.getByRole('heading', { name: /contexto de release, no asesoría/i })).toBeVisible();
  await page.goto('/app/chapter/85');
  await expect(page.getByTestId('result-card')).toContainText('85');
  await expect(page.getByRole('status')).toHaveText(/registro verificado listo/i);
});

test('shows the heading path of a generic "Los demás." search result', async ({ page }) => {
  await page.goto('/app?q=85176999');
  const card = page.getByTestId('result-card').first();
  await expect(card).toContainText('Los demás.');
  await expect(card.getByTestId('result-context')).toContainText(/^Teléfonos, incluidos los teléfonos inteligentes.* › Los demás$/);
});

test('labels each hierarchy level with the official code notation and indents it by depth', async ({ page }) => {
  await page.goto('/app/record/0101210100');
  const tree = page.getByTestId('hierarchy-card').locator('ol.hierarchy > li');
  await expect(tree).toHaveCount(5);
  const rows = await tree.evaluateAll((items) => items.map((item) => ({ label: item.querySelector('strong').textContent, margin: parseFloat(getComputedStyle(item).marginLeft) })));
  expect(rows.map((row) => row.label)).toEqual([
    'Capítulo HS2 · 01',
    'Partida · familia HS4 · 01.01',
    'Subpartida · HS6 · 0101.21',
    'Fracción · 0101.21.01',
    'NICO · 0101.21.01 00',
  ]);
  const margins = rows.map((row) => row.margin);
  expect(margins).toEqual([...margins].sort((a, b) => a - b));
  expect(new Set(margins).size).toBe(margins.length);
});

test('opens the visual tree from the explorer and keeps its selected hierarchy inspectable', async ({ page }) => {
  await page.goto('/app');
  await page.getByRole('link', { name: /explorar árbol visual/i }).click();
  await expect(page).toHaveURL(/\/chapters$/);
  await expect(page.getByRole('button', { name: /^sección I /i })).toBeVisible();
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('hierarchy-card')).toContainText('8517.13.01');
});

test('saves and exports a browser-local research snapshot', async ({ page }) => {
  await page.goto('/app/record/85171301');
  await page.getByRole('button', { name: /guardar localmente/i }).click();
  await expect(page.getByTestId('snapshot-list')).toContainText('8517.13.01');
  const download = page.waitForEvent('download');
  await page.getByTestId('export-snapshots').click();
  const backup = await download;
  await expect(backup.suggestedFilename()).toBe('arancel-mx-fichas-locales.json');
  const payload = JSON.parse(await readFile(await backup.path(), 'utf-8'));
  expect(payload.schema_version).toBe(1);
  expect(payload.snapshots).toEqual(expect.arrayContaining([expect.objectContaining({ code: '85171301', dataset_version: '2026.08.15' })]));
});

test('keeps integrated research controls keyboard-reachable and announced', async ({ page }) => {
  await page.goto('/app/record/85171301');
  await expect(page.getByRole('button', { name: /guardar localmente/i })).toBeVisible();
  await expect(page.getByRole('status')).toHaveAttribute('aria-live', 'polite');
  await expect(page.getByTestId('snapshot-list')).toHaveAttribute('aria-live', 'polite');
  await page.getByTestId('search-input').focus();
  await expect(page.getByTestId('search-input')).toBeFocused();
  await expect(page.getByRole('button', { name: /apply filter/i })).toHaveCount(0);
});

test('shows a breadcrumb and copies the code of a verified record', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.goto('/app/record/85171301');
  const crumbs = page.getByRole('navigation', { name: /ruta de navegación/i });
  await expect(crumbs.getByRole('link', { name: /partida 85\.17$/i })).toHaveAttribute('href', '/app/record/8517');
  await expect(crumbs.locator('[aria-current="page"]')).toHaveText('8517.13.01');
  await page.getByRole('button', { name: /copiar código/i }).click();
  await expect(page.getByRole('button', { name: /^copiado$/i })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('8517.13.01');
});

test('narrows the glossary with the alphabetical index', async ({ page }) => {
  await page.goto('/glossary');
  const rail = page.getByRole('navigation', { name: /índice alfabético/i });
  await expect(rail.getByRole('button', { name: /^H$/ })).toBeDisabled();
  await rail.getByRole('button', { name: /^N$/ }).click();
  await expect(rail.getByRole('button', { name: /^N$/ })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByRole('status')).toContainText(/^1 de 189/);
});

test('opens the quick search with Ctrl+K, offers verified paths and opens a record', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos inteligentes', level: 'fraccion8', dataset_version: '2026.08.15' }]);
  await page.goto('/');
  await expect(page.getByRole('button', { name: /búsqueda rápida/i })).toBeVisible();
  await page.keyboard.press('Control+k');
  const dialog = page.getByRole('dialog', { name: /búsqueda rápida/i });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole('combobox')).toBeFocused();
  await expect(dialog.getByRole('option').first()).toBeVisible();
  await dialog.getByRole('combobox').fill('teléfonos');
  await dialog.getByRole('option', { name: /8517\.13\.01/ }).click();
  await expect(page).toHaveURL(/\/app\/record\/85171301$/);
  await expect(page.getByRole('dialog')).toHaveCount(0);
});

test('opens the MOA and the standalone estimator through quick commands', async ({ page }) => {
  await page.goto('/data');
  await expect(page.getByRole('button', { name: /búsqueda rápida/i })).toBeVisible();
  await page.keyboard.press('Control+k');
  const dialog = page.getByRole('dialog', { name: /búsqueda rápida/i });
  await dialog.getByRole('combobox').fill('manual aduanera');
  await expect(dialog.getByRole('option', { name: /guía moa/i })).toBeVisible();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/[/]moa$/);
  await expect(page.getByRole('heading', { name: /manual de operación aduanera/i })).toBeVisible();
  await expect(dialog).toHaveCount(0);

  await page.keyboard.press('Control+k');
  await dialog.getByRole('combobox').fill('calculadora');
  await expect(dialog.getByRole('option', { name: /estimador/i })).toBeVisible();
  const document = page.waitForRequest((request) => request.isNavigationRequest() && new URL(request.url()).pathname === '/trade');
  await page.keyboard.press('Enter');
  await document;
  await expect(page).toHaveURL(/[/]trade$/);
});

test('closes the quick search with Escape and returns focus to its trigger', async ({ page }) => {
  await page.goto('/');
  const trigger = page.getByRole('button', { name: /abrir búsqueda rápida/i });
  await trigger.click();
  await expect(page.getByRole('dialog', { name: /búsqueda rápida/i })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(trigger).toBeFocused();
});

test('shows the trust, records and changes pages in English when the language is switched', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel(/idioma de la interfaz/i).selectOption('en');
  await page.goto('/trust');
  await expect(page).toHaveTitle(/when evidence is incomplete, the release stops/i);
  await expect(page.getByRole('heading', { name: /when evidence is incomplete/i })).toBeVisible();
  await page.goto('/records');
  await expect(page.getByRole('heading', { name: /save evidence you can return to/i })).toBeVisible();
  await expect(page.getByRole('button', { name: /check verified record/i })).toBeVisible();
  await page.goto('/changes');
  await expect(page.getByRole('heading', { name: /dof changes to tariff codes/i })).toBeVisible();
});

test('shows figures, fun facts and tables computed from the verified release', async ({ page }) => {
  await page.goto('/data');
  await expect(page.getByRole('heading', { name: /el arancel de méxico en cifras/i })).toBeVisible();
  await expect(page.getByRole('heading', { name: /sabías que/i })).toBeVisible();
  await expect(page.getByRole('table', { name: /10 capítulos con más fracciones/i })).toBeVisible();
  await expect(page.getByRole('table', { name: /registros tiene cada nivel/i })).toBeVisible();
  await expect(page.getByTestId('data-source')).toContainText(/release/i);
});

test('reaches the figures page from the Datos menu', async ({ page }) => {
  await page.goto('/');
  const navigation = page.getByLabel('Navegación principal');
  await navigation.getByRole('button', { name: /^datos y cambios$/i }).click();
  await navigation.getByRole('link', { name: /^cifras$/i }).click();
  await expect(page).toHaveURL(/\/data$/);
});

test('lists every HS section and loads the families of a chapter when it opens', async ({ page }) => {
  await page.goto('/chapters');
  const section = page.getByRole('button', { name: /^sección XVI /i });
  await expect(section).toBeVisible();
  await section.click();
  await page.getByRole('button', { name: /capítulo 85/i }).click();
  await expect(page.getByRole('button', { name: /partida · familia HS4 85\.17 · teléfonos/i })).toBeVisible();
});

test('lists the DOF publications that changed the tariff and filters them by type', async ({ page }) => {
  await page.goto('/changes');
  const items = page.getByTestId('dof-timeline').locator(':scope > li');
  await expect(items.first()).toBeVisible();
  expect(await items.count()).toBeGreaterThan(20);
  const before = await items.count();
  await page.getByRole('button', { name: /^acuerdos$/i }).click();
  await expect(page.getByRole('button', { name: /^acuerdos$/i })).toHaveAttribute('aria-pressed', 'true');
  expect(await items.count()).toBeLessThan(before);
  await expect(page.getByText(/historial de releases/i)).toHaveCount(0);
});

test('opens a publication with its fractions, the DOF link and the original document', async ({ page }) => {
  await page.goto('/changes');
  await page.getByRole('link', { name: /modifica la tarifa de la ligie y el decreto prosec/i }).first().click();
  await expect(page).toHaveURL(/\/changes\/tarifa15$/);
  const detail = page.getByTestId('dof-detail');
  const fractions = detail.getByRole('table', { name: /fracciones/i });
  await expect(fractions).toBeVisible();
  expect(await fractions.locator('tbody tr').count()).toBeGreaterThan(50);
  await expect(detail.getByRole('link', { name: /ver en el dof/i })).toHaveAttribute('href', /year=2026&month=04&day=23/);
  await expect(detail.getByRole('link', { name: /documento de la publicación/i })).toHaveAttribute('href', /LIGIE_2022_tarifa15_23abr26\.pdf$/);
});

test('finds which DOF publications touched a fraction', async ({ page }) => {
  await page.goto('/changes');
  await page.getByLabel(/código o prefijo/i).fill('28272001');
  await expect(page.getByRole('status').filter({ hasText: /publicaciones del DOF tocan/i })).toBeVisible();
  await expect(page.locator('.change-matches li').first()).toContainText(/IGI 35%/);
});

test('gives the explorer and the secondary pages their own tab title', async ({ page }) => {
  const expected = { '/app': /explora una referencia arancelaria/i, '/features': /construye sobre datos arancelarios verificables/i, '/releases': /releases públicos/i, '/release-analytics': /qué cambió entre releases/i, '/community': /contribuye con evidencia visible/i };
  const titles = new Set();
  for (const [route, pattern] of Object.entries(expected)) {
    await page.goto(route);
    await expect(page).toHaveTitle(pattern);
    await expect(page.locator('meta[name="description"]')).not.toHaveAttribute('content', /^Datos arancelarios mexicanos verificables\.$/);
    titles.add(await page.title());
  }
  expect(titles.size).toBe(Object.keys(expected).length);
});

test('says the rates are the general LIGIE rates and that preferences need proof of origin', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.goto('/app/record/85171301');
  const note = page.getByTestId('general-rate-note');
  await expect(note).toContainText('tasas generales de la LIGIE');
  await expect(note).toContainText('sólo aplica si se acredita el origen');
  await expect(note.getByRole('link', { name: /Tratados y acuerdos de México/ })).toHaveAttribute('href', 'https://www.gob.mx/se/acciones-y-programas/comercio-exterior-paises-con-tratados-y-acuerdos-firmados-con-mexico');
});

test('copies a citation built from the release identity, without a hash', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.route('**/data/v1/meta.json', (route) => route.fulfill({ json: { dataset_tag: 'data-2026.11.20', dataset_version: '2026.11.20', schema_version: '2', release_verified: true } }));
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.goto('/app/record/85171301');
  await page.getByTestId('copy-citation').click();
  await expect(page.getByTestId('copy-citation')).toHaveText('Cita copiada');
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain('arancel-mx, dataset data-2026.11.20 (esquema 2, release verificada).');
  expect(text).toContain('8517.13.01 — Teléfonos móviles.');
  expect(text).toContain('https://github.com/jccontrerasg08-cpu/arancel-mx/releases/tag/data-2026.11.20');
  expect(text).toContain('/app/record/85171301');
  expect(text).not.toMatch(/[0-9a-f]{64}/);
});

test('hides the citation button when the release identity cannot be read', async ({ page }) => {
  await page.route('**/data/v1/meta.json', (route) => route.fulfill({ status: 503, body: '' }));
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.goto('/app/record/85171301');
  await expect(page.getByTestId('download-ficha-md')).toBeVisible();
  await expect(page.getByTestId('copy-citation')).toHaveCount(0);
});

test('marks the searched words in result descriptions without changing the text', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos inteligentes <b>y</b> móviles.', level: 'fraccion8', dataset_version: '2026.11.20' }]);
  await page.goto('/app?q=telefonos%20inteligentes');
  const description = page.getByTestId('result-description').first();
  await expect(description).toHaveText('Teléfonos inteligentes <b>y</b> móviles.');
  const marks = description.locator('mark');
  await expect(marks.first()).toBeVisible();
  const words = (await marks.allTextContents()).map((word) => word.toLowerCase());
  expect(words).toEqual(['teléfonos', 'inteligentes']);
});

test('prints only the record, opens collapsed sections and adds the source and notice', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '85171301', description: 'Teléfonos móviles.', igi: 'Ex.' }]);
  await page.route('**/data/v1/sections.json', (route) => route.fulfill({ json: [{ numeral: 'XVI', title: 'Máquinas y aparatos', chapter_from: '84', chapter_to: '85' }] }));
  await page.route('**/data/v1/national-notes/85.json', (route) => route.fulfill({ json: [
    { chapter: '85', note_number: '1', text: 'Nota del capítulo 85.', source_document_id: 'notes', scope_type: 'chapter', scope_value: '85' },
  ] }));
  await page.addInitScript(() => { window.__printCalls = 0; window.print = () => { window.__printCalls += 1; }; });
  await page.goto('/app/record/85171301');
  await page.getByTestId('print-ficha').click();
  expect(await page.evaluate(() => window.__printCalls)).toBe(1);

  await expect(page.getByTestId('print-source')).toBeHidden();
  await page.emulateMedia({ media: 'print' });
  await expect(page.locator('.site-header')).toBeHidden();
  await expect(page.locator('.site-footer')).toBeHidden();
  await expect(page.getByTestId('print-ficha')).toBeHidden();
  await expect(page.locator('.record-jump')).toBeHidden();
  await expect(page.locator('#tree-query')).toBeHidden();
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  const source = page.getByTestId('print-source');
  await expect(source).toBeVisible();
  await expect(source).toContainText('/app/record/85171301');
  await expect(source).toContainText('no es una clasificación oficial');

  const notes = page.locator('.record-page details').first();
  await expect(notes).not.toHaveAttribute('open', '');
  await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
  await expect(notes).toHaveAttribute('open', '');
  await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
  await expect(notes).not.toHaveAttribute('open', '');
});

test('NICO shows the general duties of its linked fraction', async ({ page }) => {
  await serveStaticRecords(page, [
    { code: '01012101', description: 'Caballos', effective_from: '2022-12-12', igi: { kind: 'ad_valorem', text: '10' }, ige: { kind: 'exento', text: 'Ex.' } },
    { code: '0101210100', description: 'Reproductores de raza pura.' },
  ]);
  await page.goto('/app/record/0101210100');
  const card = page.getByTestId('result-card');
  await expect(card.getByText(/IGI e IGE de la fracción/).getByRole('link')).toHaveAttribute('href', '/app/record/01012101');
  await expect(card.locator('.record-metrics')).toContainText('10%');
  await expect(card.getByTestId('rate-validity')).toContainText('2022-12-12');
  await expect(card.locator('.record-metrics')).toContainText('Ex.');
});

test('separates a scheduled duty from the release rate and ignores a mismatched history', async ({ page }) => {
  await serveStaticRecords(page, [{ code: '01012101', description: 'Caballos', igi: { kind: 'ad_valorem', text: '10' } }]);
  let tag = 'data-2026.08.15';
  await page.route('**/data/v1/history/01.json', route => route.fulfill({ json: {
    tag, rows: { '01012101': [{ kind: 'rate', dof_date: '2026-08-14', entry_into_force: '2027-01-01',
      igi: '15', ige: 'Ex.', source_url: 'https://www.diputados.gob.mx/example.pdf' }] },
  } }));
  await page.goto('/app/record/01012101');
  await expect(page.locator('.legal-history')).toContainText('Programado · 2027-01-01');
  await expect(page.locator('.record-metrics')).toContainText('10%');
  await expect(page.locator('.legal-history')).toContainText('15%');
  tag = 'data-2025.01.01';
  await Promise.all([page.waitForResponse('**/data/v1/history/01.json'), page.reload()]);
  await expect(page.locator('.record-metrics')).toContainText('10%');
  await expect(page.locator('.legal-history')).toHaveCount(0);
});

test('home and trust show the actual release counts and never certify an unverified release', async ({ page }) => {
  await page.route('**/data/v1/meta.json', route => route.fulfill({ json: {
    dataset_version: '2026.12.12.r0001', release_verified: false, structural_valid: true,
    level_counts: { fraccion8: 8183, nico10: 11514 }, nom_status: 'available',
  } }));
  await page.goto('/');
  await expect(page.getByTestId('release-pill')).toContainText('2026.12.12.r0001');
  await expect(page.getByTestId('release-pill')).not.toContainText('verificada');
  await expect(page.locator('.home-stats')).toContainText('11,514');
  await page.goto('/trust');
  const panel = page.getByRole('region', { name: 'Estado de los datos' });
  await expect(panel).toContainText('8,183');
  await expect(panel).toContainText('Verificación pendiente');
});
