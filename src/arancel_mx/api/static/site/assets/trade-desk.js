// Style: estimador evidence-first; el resultado breve y la fuente son primarios, el expediente se revela bajo demanda.
import { createStaticApi } from './static-api.js';
import {
  LEGAL_BASIS,
  buildPedimentoChecklist,
  calculateCustomsValue,
  calculateImportEstimate,
  evaluateRrnaOrientation,
  evaluateTmecOrientation,
  TRADE_SOURCES,
} from './trade-tools.js';

const dataApi = createStaticApi({ base: '/data/v1' });

const money = new Intl.NumberFormat('es-MX', {
  style: 'currency',
  currency: 'MXN',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const DTA_SCENARIO_LABELS = Object.freeze({
  general: 'Regla general, artículo 49 fracción I (8 al millar)',
  immex_fixed_assets: 'Activo fijo temporal IMMEX, fracción II (1.76 al millar)',
  immex_other: 'Otros bienes temporales IMMEX, fracción III (cuota vigente capturada)',
});

const DRAFT_STORAGE_KEY = 'arancel-mx-trade-draft';
const LOCAL_FORM_FIELD_IDS = Object.freeze([
  'tariff-code', 'incoterm', 'product-value', 'freight-value', 'insurance-value',
  'incrementables-value', 'customs-value', 'igi-rate', 'dta-rate', 'iva-rate', 'ieps-rate',
  'currency', 'exchange-rate', 'dta-scenario', 'dta-mode', 'dta-fixed', 'dta-minimum', 'ieps-fixed', 'compensatory-quota',
  'tmec-code', 'tmec-origin', 'tmec-vcr', 'tmec-vcr-required', 'tmec-suppliers', 'tmec-bom',
  'tmec-reference-url', 'tmec-reference-consulted-at', 'tmec-reference-note',
  'tmec-rule-reference', 'tmec-vcr-method', 'tmec-certification-reference',
  'tmec-supplier-reference', 'tmec-bom-reference',
  'pedimento-code', 'pedimento-regime', 'pedimento-origin', 'pedimento-value',
  'pedimento-invoice', 'pedimento-transport', 'pedimento-origin-evidence', 'pedimento-rrna-review',
  'rrna-reference-url', 'rrna-reference-consulted-at', 'rrna-reference-note',
]);

const byId = (id) => document.getElementById(id);
const value = (id) => byId(id)?.value ?? '';
const checked = (id) => byId(id)?.checked === true;
const NO_SELECTED_RECORD = Object.freeze({ code: null, datasetVersion: null, publishedIgi: null });
let selectedRecord = NO_SELECTED_RECORD;
let isTariffPreloadPending = false;
let isDraftDirty = false;

function numberValue(id) {
  const raw = value(id).trim();
  return raw === '' ? 0 : Number(raw);
}

function normalizeTariffCode(value) {
  const code = String(value || '').replace(/[.\s-]/g, '');
  return /^\d{8}(?:\d{2})?$/.test(code) ? code : null;
}

function applyTariffRecord(record, { dirty = false } = {}) {
  const code = normalizeTariffCode(record?.code);
  if (!code) return false;
  if (dirty) discardPendingTariffPreload();
  const kind = record.igi?.kind;
  const rawRate = record.igi?.value ?? record.igi_value;
  const rate = kind === 'exento' ? 0 : (
    (kind == null || kind === 'ad_valorem') && rawRate != null && String(rawRate).trim() !== ''
      ? Number(rawRate) : NaN
  );
  const hasPercentRate = Number.isFinite(rate) && rate >= 0;
  byId('tariff-code').value = code;
  byId('tmec-code').value = code;
  byId('pedimento-code').value = code;
  byId('igi-rate').value = hasPercentRate ? String(rate) : '';
  selectedRecord = Object.freeze({
    code,
    datasetVersion: typeof record?.dataset_version === 'string' ? record.dataset_version : null,
    publishedIgi: hasPercentRate ? rate : null,
  });
  const context = byId('trade-context');
  if (context) {
    context.hidden = false;
    const rateText = typeof record?.igi?.text === 'string' ? record.igi.text : hasPercentRate ? `${rate}%` : 'sin tasa porcentual';
    context.textContent = `Hipótesis cargada: ${code} · IGI publicado ${rateText}${selectedRecord.datasetVersion ? ` · release ${selectedRecord.datasetVersion}` : ''}. ${hasPercentRate ? 'Verifica vigencia, clasificación y evidencia.' : 'Captura una tasa porcentual sólo si cuentas con evidencia para tu escenario.'}`;
  }
  renderTextMessage(byId('import-result'), 'Calcula el escenario con la fracción y los supuestos actuales.');
  renderTmecResult();
  renderPedimentoChecklist();
  if (dirty) markDraftDirty();
  return true;
}

function updateStatus(message) {
  const status = byId('trade-status');
  if (status) status.textContent = message;
}

function updateDraftStatus(message) {
  const status = byId('trade-draft-status');
  if (status) status.textContent = message;
}

function markDraftDirty() {
  if (isDraftDirty) return;
  isDraftDirty = true;
  updateDraftStatus('Cambios sin guardar en este navegador.');
}

function setSearchFeedback(message, busy = false) {
  const output = byId('classification-results');
  if (!output) return;
  output.setAttribute('aria-busy', String(busy));
  renderTextMessage(output, message);
}

function renderTextMessage(container, message) {
  if (!container) return;
  const paragraph = document.createElement('p');
  paragraph.className = 'trade-empty';
  paragraph.textContent = message;
  container.replaceChildren(paragraph);
}

function sourceLink(source, testId) {
  return `<a ${testId ? `data-testid="${testId}"` : ''} class="trade-source" href="${source.url}" target="_blank" rel="noreferrer">${source.title}</a>`;
}

function appendSourceLink(container, source, testId) {
  if (!source || typeof source.url !== 'string' || typeof source.title !== 'string') return;
  const link = document.createElement('a');
  link.className = 'trade-source';
  link.href = source.url;
  link.target = '_blank';
  link.rel = 'noreferrer';
  if (testId) link.dataset.testid = testId;
  link.textContent = source.title;
  container.append(link);
}

function igiRateSource() {
  return selectedRecord.datasetVersion && selectedRecord.publishedIgi !== null &&
    selectedRecord.code === normalizeTariffCode(value('tariff-code')) &&
    value('igi-rate').trim() !== '' && selectedRecord.publishedIgi === numberValue('igi-rate')
    ? 'release' : 'declared';
}

function renderEstimate(estimate, customsValue) {
  const result = byId('import-result');
  if (!result) return;
  const rows = estimate.items
    .map(
      (item) => `<div class="trade-breakdown__row" data-line="${item.key}"><span>${item.label}${LEGAL_BASIS[item.key] ? `<small class="trade-breakdown__basis">${sourceLink({ ...LEGAL_BASIS[item.key].source, title: LEGAL_BASIS[item.key].text })}</small>` : ''}</span><strong>${money.format(item.amount)}</strong></div>`,
    )
    .join('');
  result.innerHTML = `
    <p class="trade-result__eyebrow">Escenario de contribuciones</p>
    <p class="trade-result__amount">${money.format(estimate.totalContributions)}</p>
    <p class="trade-result__caption">Contribuciones estimadas; costo orientativo total: <strong>${money.format(estimate.landedCost)}</strong></p>
    <p class="trade-result__caption">Base ${customsValue.method === 'direct_value' ? 'directa declarada' : `por componentes ${customsValue.incoterm}`}: <strong>${money.format(customsValue.customsValueMxn)}</strong>${customsValue.currency === 'USD' ? ` · capturada en USD a ${customsValue.exchangeRate} MXN por USD` : ''}</p>
    <div class="trade-breakdown">${rows}</div>
    <p class="trade-result__caption">${igiRateSource() === 'release' ? 'IGI tomado de la release consultada.' : 'IGI declarado para este escenario.'}</p>
    ${estimate.dtaScenario !== 'manual' ? `<p class="trade-result__caption">DTA según supuesto declarado: <strong>${DTA_SCENARIO_LABELS[estimate.dtaScenario]}</strong> · ${sourceLink(TRADE_SOURCES.dta)}</p>` : ''}
    ${estimate.dtaMinimum?.applied ? `<p class="trade-result__caption" data-testid="dta-minimum-note">El DTA usa la cuota mínima que declaraste (${money.format(estimate.dtaMinimum.amount)}), mayor que el cálculo ad valorem. Confirma que corresponde al año de tu operación.</p>` : ''}
    ${estimate.iepsBase !== null ? `<p class="trade-result__caption">Base del IEPS ad valorem: <strong>${money.format(estimate.iepsBase)}</strong> · ${sourceLink(TRADE_SOURCES.importIeps)}</p>` : ''}
    <p class="trade-result__caption">Base del IVA: <strong>${money.format(estimate.ivaBase)}</strong></p>
    <ul class="trade-result__notes" data-testid="trade-legal-notes">
      <li>Antes del despacho, cada pedimento se prevalida (Ley Aduanera, artículo 16-A) y causa un pago por pedimento que fija la regla 1.8.3 de las RGCE. Este escenario no lo incluye. ${sourceLink(TRADE_SOURCES.costs)}</li>
      <li>Si declaras un valor inferior al precio estimado que publica la Secretaría de Hacienda, el artículo 86-A, fracción I, de la Ley Aduanera obliga a garantizar las contribuciones de la diferencia en una cuenta aduanera de garantía. Este escenario no lo calcula. ${sourceLink(TRADE_SOURCES.customsLaw)}</li>
      <li>El régimen aduanero (artículo 90 de la Ley Aduanera) cambia qué contribuciones se pagan: confirma el tuyo antes de usar estas cifras.</li>
    </ul>
    <p class="trade-disclaimer">${estimate.disclaimer}</p>
  `;
}

function buildScenario() {
  if (!value('igi-rate').trim()) throw new Error('Indica una tasa IGI para calcular el escenario.');
  const customsValue = calculateCustomsValue({
    currency: value('currency') || 'MXN',
    exchangeRate: numberValue('exchange-rate'),
    directValueMxn: value('customs-value'),
    incoterm: value('incoterm'),
    productValueMxn: numberValue('product-value'),
    freightMxn: numberValue('freight-value'),
    insuranceMxn: numberValue('insurance-value'),
    incrementablesMxn: numberValue('incrementables-value'),
  });
  const estimate = calculateImportEstimate({
    customsValueMxn: customsValue.customsValueMxn,
    igiRatePercent: numberValue('igi-rate'),
    dtaMode: value('dta-mode') || 'adValorem',
    dtaScenario: value('dta-scenario') || 'manual',
    dtaRatePercent: numberValue('dta-rate'),
    dtaFixedMxn: numberValue('dta-fixed'),
    dtaMinimumMxn: numberValue('dta-minimum'),
    iepsRatePercent: numberValue('ieps-rate'),
    iepsFixedMxn: numberValue('ieps-fixed'),
    compensatoryQuotaMxn: numberValue('compensatory-quota'),
    ivaRatePercent: numberValue('iva-rate'),
  });
  return Object.freeze({ customsValue, estimate });
}

// Los importes de valor se capturan en la moneda elegida; el resultado siempre se expresa en MXN.
const CURRENCY_LABELED_FIELDS = Object.freeze(['customs-value', 'product-value', 'freight-value', 'insurance-value', 'incrementables-value']);

function syncCurrencyLabels() {
  const currency = value('currency') === 'USD' ? 'USD' : 'MXN';
  const other = currency === 'USD' ? 'MXN' : 'USD';
  for (const id of CURRENCY_LABELED_FIELDS) {
    const label = document.querySelector(`label[for="${id}"]`);
    if (label) label.textContent = label.textContent.replace(`(${other})`, `(${currency})`);
  }
}

function calculateEstimate() {
  try {
    const { customsValue, estimate } = buildScenario();
    renderEstimate(estimate, customsValue);
    updateStatus('Escenario orientativo actualizado. Revisa la fuente y la evidencia antes de tomar una decisión.');
  } catch (error) {
    const message = error instanceof Error ? error.message : 'No fue posible calcular el escenario orientativo.';
    renderTextMessage(byId('import-result'), message);
    updateStatus(message);
  }
}

function renderTmecResult() {
  const result = evaluateTmecOrientation({
    tariffCode: value('tmec-code'),
    originCountry: value('tmec-origin'),
    regionalValueContent: numberValue('tmec-vcr'),
    requiredRegionalValueContent: numberValue('tmec-vcr-required'),
    supplierDeclarations: checked('tmec-suppliers'),
    billOfMaterials: checked('tmec-bom'),
    tmecReferenceUrl: value('tmec-reference-url'),
    tmecReferenceConsultedAt: value('tmec-reference-consulted-at'),
    tmecReferenceNote: value('tmec-reference-note'),
    ruleReference: value('tmec-rule-reference'),
    vcrMethod: value('tmec-vcr-method'),
    certificationReference: value('tmec-certification-reference'),
    supplierDeclarationReference: value('tmec-supplier-reference'),
    billOfMaterialsReference: value('tmec-bom-reference'),
  });
  const container = byId('tmec-result');
  if (!container) return;
  const statusLabel = {
    evidence_required: 'Evidencia requerida',
    threshold_not_met: 'Umbral declarado no alcanzado',
    evidence_review_required: 'Revisión documental requerida',
  }[result.status] || 'Revisión documental requerida';
  const heading = document.createElement('strong');
  heading.textContent = statusLabel;
  const nextStep = document.createElement('p');
  nextStep.textContent = result.nextStep;
  container.replaceChildren(heading, nextStep);
  if (result.status !== 'evidence_required') {
    const vcrTrace = document.createElement('p');
    vcrTrace.className = 'trade-result__caption';
    vcrTrace.textContent = `VCR declarado: ${result.regionalValueContent}% · umbral declarado: ${result.requiredRegionalValueContent}%`;
    container.append(vcrTrace);
  }
  const declaredEvidence = Object.values(result.evidence || {}).filter(Boolean);
  if (declaredEvidence.length) {
    const evidenceTrace = document.createElement('p');
    evidenceTrace.className = 'trade-result__caption';
    evidenceTrace.textContent = `Evidencia declarada: ${declaredEvidence.join(' · ')}`;
    container.append(evidenceTrace);
  }
  const sourceContainer = document.createElement('div');
  sourceContainer.style.marginTop = '10px';
  const sources = Array.isArray(result.source) ? result.source : [result.source];
  const testIds = ['tmec-source', 'tmec-origin-rules-source', 'tmec-origin-procedures-source'];
  sources.forEach((source, index) => appendSourceLink(sourceContainer, source, testIds[index]));
  container.append(sourceContainer);
  const disclaimer = document.createElement('p');
  disclaimer.className = 'trade-disclaimer';
  disclaimer.textContent = result.disclaimer;
  container.append(disclaimer);
}

function renderRrnaMatrix() {
  const container = byId('rrna-matrix');
  if (!container) return;
  const result = evaluateRrnaOrientation({
    tariffCode: value('pedimento-code'),
    hasRrnaReview: checked('pedimento-rrna-review'),
    rrnaReferenceUrl: value('rrna-reference-url'),
    rrnaReferenceConsultedAt: value('rrna-reference-consulted-at'),
    rrnaReferenceNote: value('rrna-reference-note'),
  });
  const heading = document.createElement('strong');
  heading.textContent = result.status === 'evidence_review_required'
    ? 'Evidencia declarada para revisión documental'
    : 'Evidencia pendiente';
  const list = document.createElement('ul');
  list.className = 'trade-checklist';
  result.matrix.forEach((row) => {
    const item = document.createElement('li');
    if (row.complete) item.classList.add('is-complete');
    item.textContent = `${row.label}: ${row.value}`;
    list.append(item);
  });
  const nextStep = document.createElement('p');
  nextStep.className = 'trade-result__caption';
  nextStep.textContent = result.nextStep;
  const disclaimer = document.createElement('p');
  disclaimer.className = 'trade-disclaimer';
  disclaimer.textContent = result.disclaimer;
  container.replaceChildren(heading, list, nextStep, disclaimer);
  appendSourceLink(container, result.source, 'rrna-matrix-source');
}

function renderPedimentoChecklist() {
  renderRrnaMatrix();
  const checklist = buildPedimentoChecklist({
    tariffCode: value('pedimento-code'),
    regime: value('pedimento-regime'),
    originCountry: value('pedimento-origin'),
    customsValueMxn: numberValue('pedimento-value'),
    hasInvoice: checked('pedimento-invoice'),
    hasTransportEvidence: checked('pedimento-transport'),
    hasOriginEvidence: checked('pedimento-origin-evidence'),
    hasRrnaReview: checked('pedimento-rrna-review'),
    rrnaReferenceUrl: value('rrna-reference-url'),
    rrnaReferenceConsultedAt: value('rrna-reference-consulted-at'),
    rrnaReferenceNote: value('rrna-reference-note'),
  });
  const container = byId('pedimento-checklist');
  if (!container) return;
  const state = checklist.status === 'incomplete'
    ? 'Pendientes de revisión documental'
    : 'Revisión documental final requerida';
  const missing = checklist.missing.length
    ? `<p class="trade-result__caption">${state}: ${checklist.missing.join(' · ')}</p>`
    : `<p class="trade-result__caption">${state}: confirma la fuente y la evidencia antes de cualquier operación.</p>`;
  container.innerHTML = `
    ${missing}
    <ul class="trade-checklist">${checklist.checklist
      .map((item) => `<li class="${item.complete ? 'is-complete' : ''}">${item.label}</li>`)
      .join('')}</ul>
    <p class="trade-disclaimer">${checklist.disclaimer}</p>
  `;
}

function revealClassificationResults() {
  const tools = byId('trade-secondary-tools');
  if (tools) tools.open = true;
  const tab = byId('classification-tab');
  if (tab) activateTab(tab);
}

async function searchTariff() {
  const query = value('classification-query').trim();
  const output = byId('classification-results');
  const searchButton = byId('search-tariff');
  if (!query) {
    setSearchFeedback('Describe el producto o ingresa una fracción propuesta para buscar en la release verificada.');
    return;
  }
  if (!output || !searchButton) return;
  revealClassificationResults();
  searchButton.disabled = true;
  searchButton.textContent = 'Buscando…';
  setSearchFeedback(`Consultando la release verificada para “${query}”…`, true);
  try {
    const results = await dataApi
      .request(`/v1/search?q=${encodeURIComponent(query)}&limit=5`)
      .catch(() => {
        throw new Error('La búsqueda verificada no está disponible en este momento.');
      });
    if (!Array.isArray(results)) {
      throw new Error('La respuesta de la búsqueda verificada no tiene el formato esperado.');
    }
    const records = results
      .map((entry) => entry?.record)
      .filter((record) => record && typeof record.code === 'string' && typeof record.description === 'string');
    if (!records.length) {
      setSearchFeedback('No se encontraron coincidencias. Amplía la descripción técnica y conserva la evidencia del producto.');
      return;
    }
    output.replaceChildren();
    records.forEach((record) => {
      const match = document.createElement('article');
      match.className = 'trade-match';
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.code = record.code;
      if (Number.isFinite(Number(record.igi?.value))) button.dataset.igi = String(record.igi.value);
      button.textContent = `${record.code} · ${record.description}`;
      button.addEventListener('click', () => {
        if (!applyTariffRecord(record, { dirty: true })) return;
        updateStatus(`Se cargó ${button.dataset.code} como hipótesis de trabajo. Verifica clasificación, vigencia y evidencia antes de usarla.`);
      });
      const detail = document.createElement('p');
      const igiText = typeof record.igi?.text === 'string' ? record.igi.text : 'sin tasa numérica';
      const igeText = typeof record.ige?.text === 'string'
        ? record.ige.text
        : typeof record.ige === 'string' ? record.ige : 'sin tasa numérica';
      const datasetVersion = typeof record.dataset_version === 'string' ? record.dataset_version : 'sin versión declarada';
      detail.textContent = `IGI publicado: ${igiText} · IGE publicado: ${igeText} · release ${datasetVersion}`;
      const validity = document.createElement('p');
      const effectiveFrom = typeof record.effective_from === 'string' ? record.effective_from : 'sin fecha publicada';
      const currentStatus = record.is_current === true ? 'vigente' : record.is_current === false ? 'no vigente' : 'vigencia sin confirmar';
      const ligieVersion = typeof record.ligie_version === 'string' ? ` · LIGIE ${record.ligie_version}` : '';
      const validityBasis = typeof record.validity_basis === 'string' ? ` · ${record.validity_basis}` : '';
      validity.textContent = `Vigencia de release: ${effectiveFrom} · ${currentStatus}${ligieVersion}${validityBasis}`;
      const provenance = document.createElement('a');
      provenance.className = 'trade-source';
      provenance.href = `/data/v1/provenance/${encodeURIComponent(record.code.slice(0, 2))}.json`;
      provenance.textContent = 'Ver procedencia registrada';
      match.append(button, detail, validity, provenance);
      output.append(match);
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : 'La búsqueda verificada no está disponible en este momento.';
    setSearchFeedback(message);
  } finally {
    output.setAttribute('aria-busy', 'false');
    searchButton.disabled = false;
    searchButton.textContent = 'Buscar';
  }
}

function discardPendingTariffPreload() {
  if (!isTariffPreloadPending) return;
  isTariffPreloadPending = false;
  byId('trade-context').hidden = true;
  updateStatus('Se conservaron los cambios del escenario.');
}

// A NICO publishes no IGI of its own: the rate belongs to its 8-digit fraction,
// which the ficha returns in its hierarchy. Inherit it only from that exact
// fraction in the same release.
function withParentFractionIgi(record, hierarchy) {
  const code = normalizeTariffCode(record?.code);
  if (code?.length !== 10 || record.igi != null || !Array.isArray(hierarchy)) return record;
  const fraction = hierarchy.find((item) => normalizeTariffCode(item?.code) === code.slice(0, 8));
  if (!fraction || fraction.igi == null || fraction.dataset_version !== record.dataset_version) return record;
  return { ...record, igi: fraction.igi, igi_value: fraction.igi_value };
}

async function preloadTariffFromQuery() {
  const params = new URLSearchParams(window.location.search);
  const code = normalizeTariffCode(params.get('code'));
  if (!code) return;
  const expectedRelease = params.get('release');
  const normalizeRelease = (value) => String(value ?? '').trim().replace(/^data-/, '');
  isTariffPreloadPending = true;
  byId('tariff-code').value = code;
  byId('igi-rate').value = '';
  selectedRecord = NO_SELECTED_RECORD;
  const context = byId('trade-context');
  if (context) {
    context.hidden = false;
    context.textContent = `Consultando ${code} en la release verificada…`;
  }
  try {
    const payload = await dataApi.request(`/v1/ficha/${encodeURIComponent(code)}`);
    if (!isTariffPreloadPending) return;
    const record = payload?.record || payload;
    if (normalizeTariffCode(record?.code) !== code) {
      throw new Error('El código devuelto no coincide con el solicitado.');
    }
    if (expectedRelease !== null && (
      !/^\d{4}\.\d{2}\.\d{2}(?:\.r\d{4})?$/.test(normalizeRelease(expectedRelease)) ||
      normalizeRelease(record.dataset_version) !== normalizeRelease(expectedRelease)
    )) {
      throw new Error('El corte solicitado no coincide con la release disponible.');
    }
    applyTariffRecord(withParentFractionIgi(record, payload?.hierarchy));
    updateStatus(byId('igi-rate').value === ''
      ? `Se cargó ${code} como hipótesis. Su IGI requiere revisión antes de capturar una tasa porcentual.`
      : `Se cargó ${code} desde la ficha verificada. Revisa vigencia y evidencia antes de calcular.`);
  } catch (error) {
    if (!isTariffPreloadPending) return;
    const reason = error instanceof Error ? error.message : 'La consulta no está disponible.';
    applyTariffRecord({ code });
    selectedRecord = NO_SELECTED_RECORD;
    const message = `No se cargó la tasa de ${code}. ${reason} Revisa la evidencia antes de calcular.`;
    if (context) context.textContent = message;
    updateStatus(message);
  } finally {
    isTariffPreloadPending = false;
  }
}

function activateTab(tab) {
  document.querySelectorAll('[role="tab"]').forEach((button) => {
    const selected = button === tab;
    button.setAttribute('aria-selected', String(selected));
    byId(button.getAttribute('aria-controls')).hidden = !selected;
  });
}

function bindTabs() {
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => activateTab(tab));
    tab.addEventListener('keydown', (event) => {
      const lastIndex = tabs.length - 1;
      const targetIndex = {
        ArrowRight: index === lastIndex ? 0 : index + 1,
        ArrowLeft: index === 0 ? lastIndex : index - 1,
        Home: 0,
        End: lastIndex,
      }[event.key];
      if (targetIndex === undefined) return;
      event.preventDefault();
      const target = tabs[targetIndex];
      target.focus();
      activateTab(target);
    });
  });
}

function buildLocalTraceability() {
  const { customsValue, estimate } = buildScenario();
  const currentTariffCode = value('tariff-code').trim() || null;
  const selectedDataset = selectedRecord.code === normalizeTariffCode(currentTariffCode) ? selectedRecord : NO_SELECTED_RECORD;
  const igiSource = igiRateSource();
  return Object.freeze({
    schema_version: 1,
    saved_at: new Date().toISOString(),
    scenario_status: estimate.status,
    dataset: Object.freeze({
      version: selectedDataset.datasetVersion,
      record_code: currentTariffCode,
    }),
    rates_percent: Object.freeze({
      igi: numberValue('igi-rate'),
      dta: numberValue('dta-rate'),
      iva: numberValue('iva-rate'),
      ieps: numberValue('ieps-rate'),
    }),
    igi_rate_source: igiSource,
    customs_value_method: customsValue.method,
    dta_scenario: estimate.dtaScenario,
    inputs: Object.freeze({
      incoterm: value('incoterm'),
      direct_customs_value_mxn: value('customs-value'),
      product_value_mxn: value('product-value'),
      freight_mxn: value('freight-value'),
      insurance_mxn: value('insurance-value'),
      incrementables_mxn: value('incrementables-value'),
    }),
    calculation: Object.freeze({
      items: estimate.items,
      total_contributions: estimate.totalContributions,
      landed_cost: estimate.landedCost,
    }),
    sources: estimate.sources,
    review_references: Object.freeze({
      tmec: Object.freeze({
        url: value('tmec-reference-url'),
        consulted_at: value('tmec-reference-consulted-at'),
        note: value('tmec-reference-note'),
        rule_reference: value('tmec-rule-reference'),
        vcr_method: value('tmec-vcr-method'),
        certification_reference: value('tmec-certification-reference'),
        supplier_reference: value('tmec-supplier-reference'),
        bill_of_materials_reference: value('tmec-bom-reference'),
      }),
      rrna: Object.freeze({
        url: value('rrna-reference-url'),
        consulted_at: value('rrna-reference-consulted-at'),
        note: value('rrna-reference-note'),
      }),
    }),
    assumptions: Object.freeze([
      igiSource === 'release'
        ? 'El IGI se tomó de la release consultada. Los demás valores y tasas fueron declarados por la persona usuaria.'
        : 'Los valores y tasas fueron declarados por la persona usuaria.',
      'El snapshot es local y orientativo; no determina contribuciones, origen, clasificación ni cumplimiento.',
    ]),
  });
}

function captureLocalFormState() {
  return Object.freeze(Object.fromEntries(LOCAL_FORM_FIELD_IDS.map((id) => {
    const field = byId(id);
    return [id, field?.type === 'checkbox' ? field.checked : field?.value ?? ''];
  })));
}

function restoreLocalFormState(form) {
  if (!form || typeof form !== 'object') return;
  LOCAL_FORM_FIELD_IDS.forEach((id) => {
    const field = byId(id);
    if (!field || !(id in form)) return;
    if (field.type === 'checkbox') field.checked = form[id] === true;
    else field.value = typeof form[id] === 'string' ? form[id] : '';
  });
}

function persistDraft() {
  const draft = {
    saved_at: new Date().toISOString(),
    tariff_code: value('tariff-code'),
    customs_value_mxn: value('customs-value'),
    product_value_mxn: value('product-value'),
    origin_country: value('tmec-origin'),
    form: captureLocalFormState(),
    traceability: null,
  };
  try {
    draft.traceability = buildLocalTraceability();
  } catch {
    // Incomplete inputs remain a legitimate local working draft; only the calculation snapshot is unavailable.
  }
  try {
    localStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(draft));
  } catch {
    const message = 'No se pudo guardar el expediente local por un problema de almacenamiento. Conserva el formulario abierto o libera espacio en este navegador.';
    updateDraftStatus(message);
    updateStatus(message);
    return;
  }
  isDraftDirty = false;
  const message = draft.traceability
    ? 'Expediente guardado localmente con trazabilidad orientativa.'
    : 'Expediente local incompleto guardado; completa los valores para generar un snapshot orientativo.';
  updateDraftStatus(message);
  updateStatus(message);
}

function clearDraft() {
  try {
    localStorage.removeItem(DRAFT_STORAGE_KEY);
  } catch {
    const message = 'No se pudo borrar el expediente local por un problema de almacenamiento.';
    updateDraftStatus(message);
    updateStatus(message);
    return;
  }
  isDraftDirty = false;
  const message = 'Expediente local eliminado de este navegador. Los valores visibles permanecen abiertos hasta que cierres o recargues la mesa.';
  updateDraftStatus(message);
  updateStatus(message);
}

function restoreDraft() {
  try {
    const draft = JSON.parse(localStorage.getItem(DRAFT_STORAGE_KEY) || 'null');
    if (!draft || typeof draft !== 'object') return;
    if (draft.form) {
      restoreLocalFormState(draft.form);
    } else {
      if (draft.tariff_code) byId('tariff-code').value = draft.tariff_code;
      if (draft.customs_value_mxn) byId('customs-value').value = draft.customs_value_mxn;
      if (draft.product_value_mxn) byId('product-value').value = draft.product_value_mxn;
      if (draft.origin_country) byId('tmec-origin').value = draft.origin_country;
    }
    const dataset = draft.traceability?.dataset;
    if (dataset && typeof dataset === 'object') {
      const savedIgi = draft.traceability.rates_percent?.igi;
      selectedRecord = Object.freeze({
        code: typeof dataset.record_code === 'string' ? dataset.record_code : null,
        datasetVersion: typeof dataset.version === 'string' ? dataset.version : null,
        publishedIgi: draft.traceability.igi_rate_source === 'release' && Number.isFinite(savedIgi) ? savedIgi : null,
      });
    }
    updateDraftStatus('Expediente local restaurado en este navegador.');
  } catch {
    localStorage.removeItem(DRAFT_STORAGE_KEY);
  }
}

function initialize() {
  bindTabs();
  restoreDraft();
  syncCurrencyLabels();
  renderTmecResult();
  renderPedimentoChecklist();
  byId('calculate-import').addEventListener('click', calculateEstimate);
  byId('currency')?.addEventListener('change', syncCurrencyLabels);
  byId('search-tariff').addEventListener('click', searchTariff);
  byId('classification-query').addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      searchTariff();
    }
  });
  ['tmec-code', 'tmec-origin', 'tmec-vcr', 'tmec-vcr-required', 'tmec-suppliers', 'tmec-bom', 'tmec-reference-url', 'tmec-reference-consulted-at', 'tmec-reference-note', 'tmec-rule-reference', 'tmec-vcr-method', 'tmec-certification-reference', 'tmec-supplier-reference', 'tmec-bom-reference'].forEach((id) => {
    const field = byId(id);
    field.addEventListener('change', renderTmecResult);
    if (field.type !== 'checkbox' && field.tagName !== 'SELECT') field.addEventListener('input', renderTmecResult);
  });
  ['pedimento-code', 'pedimento-regime', 'pedimento-origin', 'pedimento-value', 'pedimento-invoice', 'pedimento-transport', 'pedimento-origin-evidence', 'pedimento-rrna-review', 'rrna-reference-url', 'rrna-reference-consulted-at', 'rrna-reference-note'].forEach((id) => {
    const field = byId(id);
    field.addEventListener('change', renderPedimentoChecklist);
    if (field.type !== 'checkbox' && field.tagName !== 'SELECT') field.addEventListener('input', renderPedimentoChecklist);
  });
  LOCAL_FORM_FIELD_IDS.forEach((id) => {
    const field = byId(id);
    if (!field) return;
    const eventName = field.type === 'checkbox' || field.tagName === 'SELECT' ? 'change' : 'input';
    field.addEventListener(eventName, markDraftDirty);
  });
  byId('tariff-code').addEventListener('input', () => {
    discardPendingTariffPreload();
    if (selectedRecord.code && selectedRecord.code !== normalizeTariffCode(value('tariff-code'))) {
      selectedRecord = NO_SELECTED_RECORD;
      byId('igi-rate').value = '';
      byId('trade-context').hidden = true;
      renderTextMessage(byId('import-result'), 'Revisa la tasa IGI para la nueva fracción antes de calcular.');
    }
  });
  byId('igi-rate').addEventListener('input', () => {
    discardPendingTariffPreload();
    selectedRecord = Object.freeze({ ...selectedRecord, publishedIgi: null });
    renderTextMessage(byId('import-result'), 'Calcula de nuevo con la tasa IGI declarada.');
  });
  byId('save-draft')?.addEventListener('click', persistDraft);
  byId('clear-draft')?.addEventListener('click', clearDraft);
  byId('rrna-source').href = TRADE_SOURCES.rrna.url;
  byId('rrna-source').textContent = TRADE_SOURCES.rrna.title;
  byId('costs-source').href = TRADE_SOURCES.costs.url;
  byId('costs-source').textContent = TRADE_SOURCES.costs.title;
  void preloadTariffFromQuery();
}

initialize();
