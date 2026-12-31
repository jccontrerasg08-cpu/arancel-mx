const SOURCE_DATE = '2026-08-19';

// Minimum DTA (Ley Federal de Derechos, artículo 49, fracción III, applied through its penultimate paragraph when
// 8 al millar is lower). The law's amounts are updated each 1 January; these are the "cuota sin ajuste" the SAT
// publishes in Anexo 4 of each year's Resolución Miscelánea Fiscal. Read from the DOF notes below on 2026-12-31;
// the user still enters the amount, and the result only shows it as declared.
export const DTA_MINIMUM_REFERENCES = Object.freeze([
  Object.freeze({
    amountMxn: 461.61,
    from: '2026-01-01',
    until: '2026-12-31',
    title: 'Anexo 4 de la RMF para 2026, artículo 49, fracción III — DOF 28-12-2025',
    url: 'https://dof.gob.mx/nota_detalle.php?codigo=5777219&fecha=28/12/2025',
  }),
  Object.freeze({
    amountMxn: 479.47,
    from: '2027-01-01',
    until: '2027-12-31',
    title: 'Anexo 4 de la RMF para 2027, artículo 49, fracción III — DOF 29-12-2026',
    url: 'https://dof.gob.mx/nota_detalle.php?codigo=5809324&fecha=29/12/2026',
  }),
]);

/** The published minimum DTA for an operation date (YYYY-MM-DD), or null when none of the references covers it. */
export function dtaMinimumReference(date) {
  return DTA_MINIMUM_REFERENCES.find((reference) => reference.from <= date && date <= reference.until) ?? null;
}

export const TRADE_SOURCES = Object.freeze({
  classification: Object.freeze({
    title: 'LIGIE, NICO y consulta de clasificación — SNICE/SAT',
    url: 'https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html',
    updated: SOURCE_DATE,
  }),
  costs: Object.freeze({
    title: 'Reglas Generales de Comercio Exterior 2026 — SAT',
    url: 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/documentos2026/rgce/rgce/ReglasGeneralesComercioExteriorpara2026.pdf',
    updated: SOURCE_DATE,
  }),
  importIeps: Object.freeze({
    title: 'Ley del IEPS, artículo 14 — Cámara de Diputados',
    url: 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LIEPS.pdf',
    updated: '2026-11-26',
  }),
  customsLaw: Object.freeze({
    title: 'Ley Aduanera — Cámara de Diputados',
    url: 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LAdua.pdf',
    updated: '2026-12-21',
  }),
  vat: Object.freeze({
    title: 'Ley del IVA — Cámara de Diputados',
    url: 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LIVA.pdf',
    updated: '2026-12-21',
  }),
  dta: Object.freeze({
    title: 'Ley Federal de Derechos, artículo 49 — Cámara de Diputados',
    url: 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LFD.pdf',
    updated: '2026-11-27',
  }),
  pedimento: Object.freeze({
    title: 'Anexo 22 de las RGCE 2026 — SAT',
    url: 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/documentos2026/rgce/anexos/Anexo22delasRGCEpara2026.pdf',
    updated: SOURCE_DATE,
  }),
  rrna: Object.freeze({
    title: 'Avisos y permisos — SNICE',
    url: 'https://www.snice.gob.mx/cs/avi/snice/drrnas.avisosypermisos.html',
    updated: SOURCE_DATE,
  }),
  tmec: Object.freeze({
    title: 'Textos finales del T-MEC — Secretaría de Economía',
    url: 'https://www.gob.mx/t-mec/acciones-y-programas/textos-finales-del-tratado-entre-mexico-estados-unidos-y-canada-t-mec-202730',
    updated: SOURCE_DATE,
  }),
  tmecOriginRules: Object.freeze({
    title: 'T-MEC, Capítulo 4 — Reglas de Origen',
    url: 'https://www.gob.mx/cms/uploads/attachment/file/560549/04_ESP_Reglas_de_Origen_CLEAN_Junio_2020.pdf',
    updated: SOURCE_DATE,
  }),
  tmecOriginProcedures: Object.freeze({
    title: 'T-MEC, Capítulo 5 — Procedimientos de Origen',
    url: 'https://www.gob.mx/cms/uploads/attachment/file/465786/05ESPProcedimientosdeorigen.pdf',
    updated: SOURCE_DATE,
  }),
});

// Legal basis shown under each line of the estimate. Ley Aduanera articles were checked against the
// Cámara de Diputados text (last reform DOF 19-11-2025). The LFD and LIEPS articles are the ones this
// page already cited; the Ley del IVA is linked without an article until its text is checked here.
export const LEGAL_BASIS = Object.freeze({
  customs_value: Object.freeze({ text: 'Fundamento: Ley Aduanera, artículos 64 y 65 (base gravable)', source: TRADE_SOURCES.customsLaw }),
  igi: Object.freeze({ text: 'Fundamento: Ley Aduanera, artículo 80, con la tasa de la Tarifa', source: TRADE_SOURCES.customsLaw }),
  dta: Object.freeze({ text: 'Fundamento: Ley Federal de Derechos, artículo 49', source: TRADE_SOURCES.dta }),
  ieps: Object.freeze({ text: 'Fundamento: Ley del IEPS, artículo 14', source: TRADE_SOURCES.importIeps }),
  iva: Object.freeze({ text: 'Fundamento: Ley del IVA, importación de bienes', source: TRADE_SOURCES.vat }),
});

const OFFICIAL_REFERENCE_HOSTS = Object.freeze({
  tmec: Object.freeze(['gob.mx', 'www.gob.mx']),
  rrna: Object.freeze(['snice.gob.mx', 'www.snice.gob.mx']),
});

const ORIENTATION_DISCLAIMER =
  'Resultado orientativo: no determina contribuciones, origen, clasificación, cumplimiento ni genera o transmite un pedimento.';

function numberOrZero(value, label) {
  if (value === undefined || value === null || value === '') return 0;
  const numeric = Number(value);
  if (!Number.isFinite(numeric) || numeric < 0) {
    throw new Error(`${label} debe ser un número igual o mayor que cero.`);
  }
  return numeric;
}

function positiveNumber(value, label) {
  const numeric = numberOrZero(value, label);
  if (numeric <= 0) throw new Error(`${label} debe ser mayor que cero.`);
  return numeric;
}

function roundCurrency(value) {
  return Math.round((value + Number.EPSILON) * 100) / 100;
}

function normalizeTariffCode(value) {
  const declared = String(value || '').trim();
  if (!declared) return '';
  const normalized = declared.replace(/[.\s-]/g, '');
  return /^\d{8}(?:\d{2})?$/.test(normalized) ? normalized : null;
}

function hasDeclaredOfficialReference(input, prefix) {
  const url = String(input[`${prefix}ReferenceUrl`] || '').trim();
  const consultedAt = String(input[`${prefix}ReferenceConsultedAt`] || '').trim();
  const note = String(input[`${prefix}ReferenceNote`] || '').trim();
  const allowedHosts = OFFICIAL_REFERENCE_HOSTS[prefix] || [];
  try {
    const reference = new URL(url);
    return (
      reference.protocol === 'https:' &&
      !reference.port &&
      !reference.username &&
      !reference.password &&
      allowedHosts.includes(reference.hostname) &&
      /^\d{4}-\d{2}-\d{2}$/.test(consultedAt) &&
      Boolean(note)
    );
  } catch {
    return false;
  }
}

function percentOf(base, rate) {
  return roundCurrency((base * rate) / 100);
}

function currencyConversion(input) {
  const currency = String(input.currency || 'MXN').toUpperCase();
  if (currency === 'MXN') return Object.freeze({ currency, exchangeRate: 1, convert: (amount) => amount });
  if (currency !== 'USD') throw new Error('La moneda debe ser MXN o USD.');
  const exchangeRate = positiveNumber(input.exchangeRate, 'El tipo de cambio');
  return Object.freeze({ currency, exchangeRate, convert: (amount) => roundCurrency(amount * exchangeRate) });
}

export function calculateCustomsValue(input) {
  const fx = currencyConversion(input);
  const directValue = String(input.directValueMxn ?? '').trim();
  if (directValue) {
    return Object.freeze({
      method: 'direct_value',
      incoterm: null,
      currency: fx.currency,
      exchangeRate: fx.exchangeRate,
      customsValueMxn: fx.convert(positiveNumber(directValue, 'El valor en aduana directo')),
      components: Object.freeze([]),
      disclaimer:
        'Base directa declarada. Confirma su integración y sustento documental para la operación concreta.',
      source: TRADE_SOURCES.costs,
    });
  }

  const allowedIncoterms = new Set(['EXW', 'FCA', 'FOB', 'CFR', 'CIF', 'CPT', 'CIP', 'DAP', 'DPU', 'DDP', 'OTHER']);
  const incoterm = String(input.incoterm || 'OTHER').toUpperCase();
  if (!allowedIncoterms.has(incoterm)) {
    throw new Error('El Incoterm debe seleccionarse de la lista disponible.');
  }

  const productValue = fx.convert(positiveNumber(input.productValueMxn, 'El precio de la mercancía'));
  const freight = fx.convert(numberOrZero(input.freightMxn, 'El flete declarado'));
  const insurance = fx.convert(numberOrZero(input.insuranceMxn, 'El seguro declarado'));
  const incrementables = fx.convert(numberOrZero(input.incrementablesMxn, 'Los incrementables declarados'));

  return Object.freeze({
    method: 'declared_components',
    incoterm,
    currency: fx.currency,
    exchangeRate: fx.exchangeRate,
    customsValueMxn: roundCurrency(productValue + freight + insurance + incrementables),
    components: Object.freeze([
      Object.freeze({ key: 'product', label: 'Precio de mercancía declarado', amount: productValue }),
      Object.freeze({ key: 'freight', label: 'Flete declarado', amount: freight }),
      Object.freeze({ key: 'insurance', label: 'Seguro declarado', amount: insurance }),
      Object.freeze({ key: 'incrementables', label: 'Otros incrementables declarados', amount: incrementables }),
    ]),
    disclaimer:
      'Base orientativa construida con componentes declarados. El Incoterm no confirma qué conceptos son incrementables, incluidos o decrementables para una operación concreta.',
    source: TRADE_SOURCES.costs,
  });
}

export function calculateImportEstimate(input) {
  const customsValue = positiveNumber(input.customsValueMxn, 'El valor en aduana');
  const igiRate = numberOrZero(input.igiRatePercent, 'La tasa IGI');
  const iepsRate = numberOrZero(input.iepsRatePercent, 'La tasa IEPS');
  const ivaRate = numberOrZero(input.ivaRatePercent ?? 16, 'La tasa IVA');
  const dtaScenario = input.dtaScenario || 'manual';
  if (!['manual', 'general', 'immex_fixed_assets', 'immex_other'].includes(dtaScenario)) {
    throw new Error('Selecciona un supuesto de DTA válido.');
  }
  const dtaMode = dtaScenario === 'immex_other' ? 'fixed' : input.dtaMode === 'fixed' && dtaScenario === 'manual' ? 'fixed' : 'adValorem';
  const iepsFixed = numberOrZero(input.iepsFixedMxn, 'El IEPS de cuota fija');
  const compensatoryQuota = numberOrZero(input.compensatoryQuotaMxn, 'La cuota compensatoria');

  const igi = percentOf(customsValue, igiRate);
  const dtaRate = dtaScenario === 'general' ? 0.8 : dtaScenario === 'immex_fixed_assets' ? 0.176 : numberOrZero(input.dtaRatePercent, 'La tasa DTA');
  const fixedDta = numberOrZero(input.dtaFixedMxn, 'El DTA de cuota fija');
  // A declared minimum DTA (Ley Federal de Derechos, artículo 49) only raises an ad valorem DTA. The amount is the
  // user's, so the result marks it as declared; DTA_MINIMUM_REFERENCES lists the published ones.
  const dtaMinimum = numberOrZero(input.dtaMinimumMxn, 'La cuota mínima de DTA');
  if (dtaScenario === 'immex_other' && fixedDta <= 0) {
    throw new Error('Indica la cuota fija vigente de DTA en MXN para este supuesto.');
  }
  const adValoremDta = percentOf(customsValue, dtaRate);
  const dtaMinimumApplied = dtaMode !== 'fixed' && dtaMinimum > adValoremDta;
  const dta =
    dtaMode === 'fixed'
      ? roundCurrency(fixedDta)
      : dtaMinimumApplied ? roundCurrency(dtaMinimum) : adValoremDta;
  const importBase = roundCurrency(customsValue + igi + dta + compensatoryQuota);
  const iepsAdValorem = percentOf(importBase, iepsRate);
  const ieps = roundCurrency(iepsAdValorem + iepsFixed);
  const ivaBase = roundCurrency(importBase + ieps);
  const iva = percentOf(ivaBase, ivaRate);
  const totalContributions = roundCurrency(igi + dta + ieps + compensatoryQuota + iva);

  const items = [
    Object.freeze({ key: 'customs_value', label: 'Valor en aduana declarado', amount: customsValue }),
    Object.freeze({ key: 'igi', label: 'IGI estimado', amount: igi }),
    Object.freeze({ key: 'dta', label: 'DTA estimado', amount: dta }),
    Object.freeze({ key: 'ieps', label: 'IEPS estimado', amount: ieps }),
  ];
  // La cuota compensatoria sólo se enumera cuando se declara: no altera el desglose de quien no la usa.
  if (compensatoryQuota > 0) {
    items.push(
      Object.freeze({ key: 'compensatory_quota', label: 'Cuota compensatoria declarada', amount: compensatoryQuota }),
    );
  }
  items.push(Object.freeze({ key: 'iva', label: 'IVA de importación estimado', amount: iva }));

  return Object.freeze({
    status: 'orientation_only',
    items: Object.freeze(items),
    dtaScenario,
    dtaMinimum: dtaMode !== 'fixed' && dtaMinimum > 0
      ? Object.freeze({ amount: roundCurrency(dtaMinimum), applied: dtaMinimumApplied, declared: true })
      : null,
    iepsBase: iepsRate > 0 ? importBase : null,
    ivaBase,
    totalContributions,
    landedCost: roundCurrency(customsValue + totalContributions),
    disclaimer: ORIENTATION_DISCLAIMER,
    sources: Object.freeze([
      TRADE_SOURCES.costs,
      TRADE_SOURCES.classification,
      ...(dtaScenario !== 'manual' ? [TRADE_SOURCES.dta] : []),
      ...(iepsRate > 0 ? [TRADE_SOURCES.importIeps] : []),
    ]),
  });
}

function declaredEvidence(value) {
  return typeof value === 'string' ? value.trim() : '';
}

function tmecEvidence(input) {
  return Object.freeze({
    ruleReference: declaredEvidence(input.ruleReference),
    vcrMethod: declaredEvidence(input.vcrMethod),
    certificationReference: declaredEvidence(input.certificationReference),
    supplierDeclarationReference: declaredEvidence(input.supplierDeclarationReference),
    billOfMaterialsReference: declaredEvidence(input.billOfMaterialsReference),
  });
}

function missingTmecEvidence(input, evidence) {
  const missing = [];
  if (input.supplierDeclarations !== true) missing.push('Declaraciones de proveedor');
  if (input.billOfMaterials !== true) missing.push('Lista de materiales');
  if (!evidence.ruleReference) missing.push('Regla específica de origen');
  if (!evidence.vcrMethod) missing.push('Método VCR declarado');
  if (!evidence.certificationReference) missing.push('Certificación de origen');
  if (!evidence.supplierDeclarationReference) missing.push('Referencia de declaraciones de proveedor');
  if (!evidence.billOfMaterialsReference) missing.push('Referencia de lista de materiales');
  return Object.freeze(missing);
}

export function evaluateTmecOrientation(input) {
  const regionalValueContent = numberOrZero(
    input.regionalValueContent,
    'El contenido regional declarado',
  );
  const requiredRegionalValueContent = numberOrZero(
    input.requiredRegionalValueContent,
    'El contenido regional requerido',
  );
  const evidence = tmecEvidence(input);
  const missingEvidence = missingTmecEvidence(input, evidence);
  const source = Object.freeze([
    TRADE_SOURCES.tmec,
    TRADE_SOURCES.tmecOriginRules,
    TRADE_SOURCES.tmecOriginProcedures,
  ]);
  const shared = Object.freeze({
    preferentialRateConfirmed: false,
    regionalValueContent,
    requiredRegionalValueContent,
    evidence,
    missingEvidence,
    disclaimer: ORIENTATION_DISCLAIMER,
    source,
  });

  if (!input.tariffCode || !input.originCountry) {
    return Object.freeze({
      ...shared,
      status: 'evidence_required',
      nextStep: 'Indica la fracción propuesta y el país de origen antes de revisar la evidencia.',
    });
  }

  if (!hasDeclaredOfficialReference(input, 'tmec')) {
    return Object.freeze({
      status: 'evidence_required',
      preferentialRateConfirmed: false,
      regionalValueContent,
      requiredRegionalValueContent,
      nextStep:
        'Registra la referencia oficial específica, fecha de consulta y regla revisada antes de evaluar una preferencia T-MEC.',
      disclaimer: ORIENTATION_DISCLAIMER,
      source: TRADE_SOURCES.tmec,
    });
  }

  if (regionalValueContent < requiredRegionalValueContent) {
    return Object.freeze({
      ...shared,
      status: 'threshold_not_met',
      nextStep:
        'El VCR declarado no alcanza el umbral indicado. Revisa la regla específica, el método y la evidencia de costos.',
    });
  }

  if (missingEvidence.length) {
    return Object.freeze({
      ...shared,
      status: 'evidence_required',
      nextStep:
        'Integra declaraciones de proveedor, la lista de materiales y referencias declaradas de regla, método VCR y certificación antes de una revisión documental T-MEC.',
    });
  }

  return Object.freeze({
    ...shared,
    status: 'evidence_review_required',
    nextStep:
      'La evidencia declarada permite una revisión documental inicial; confirma la regla específica de origen y la certificación con la fuente oficial.',
  });
}

export function evaluateRrnaOrientation(input) {
  const declaredTariffCode = declaredEvidence(input.tariffCode);
  const tariffCode = normalizeTariffCode(declaredTariffCode);
  const referenceUrl = declaredEvidence(input.rrnaReferenceUrl);
  const consultedAt = declaredEvidence(input.rrnaReferenceConsultedAt);
  const measureNote = declaredEvidence(input.rrnaReferenceNote);
  const hasOfficialReference = hasDeclaredOfficialReference(input, 'rrna');
  const matrix = Object.freeze([
    Object.freeze({
      key: 'tariff_code',
      label: 'Fracción propuesta',
      value: tariffCode || (declaredTariffCode ? 'Formato inválido' : 'Pendiente'),
      complete: Boolean(tariffCode),
    }),
    Object.freeze({ key: 'official_reference', label: 'Referencia oficial específica', value: referenceUrl || 'Pendiente', complete: hasOfficialReference }),
    Object.freeze({ key: 'consulted_at', label: 'Fecha de consulta declarada', value: consultedAt || 'Pendiente', complete: Boolean(consultedAt) }),
    Object.freeze({ key: 'measure_note', label: 'Medida o alcance revisado', value: measureNote || 'Pendiente', complete: Boolean(measureNote) }),
    Object.freeze({ key: 'review_declared', label: 'Revisión humana declarada', value: input.hasRrnaReview === true ? 'Declarada' : 'Pendiente', complete: input.hasRrnaReview === true }),
  ]);
  const missing = Object.freeze(matrix.filter((row) => !row.complete).map((row) => row.label));
  return Object.freeze({
    status: missing.length ? 'evidence_required' : 'evidence_review_required',
    applicabilityConfirmed: false,
    matrix,
    missing,
    nextStep: missing.length
      ? `Completa la evidencia declarada para: ${missing.join(' · ')}.`
      : 'La evidencia declarada permite una revisión documental; contrasta la medida, vigencia y aplicabilidad con la autoridad competente.',
    disclaimer: 'Matriz orientativa: no confirma la aplicabilidad de una RRNA, el cumplimiento ni el despacho.',
    source: TRADE_SOURCES.rrna,
  });
}


export function buildPedimentoChecklist(input) {
  const missing = [];
  if (!input.tariffCode) missing.push('Fracción arancelaria propuesta');
  if (!input.regime) missing.push('Régimen aduanero');
  if (!input.originCountry) missing.push('País de origen');
  if (!Number.isFinite(Number(input.customsValueMxn)) || Number(input.customsValueMxn) <= 0) {
    missing.push('Valor en aduana declarado');
  }
  if (input.hasInvoice !== true) missing.push('Factura o documento equivalente');
  if (input.hasTransportEvidence !== true) missing.push('Evidencia de transporte');
  if (input.hasOriginEvidence !== true) missing.push('Evidencia de origen');
  if (input.hasRrnaReview !== true) missing.push('Revisión documental de RRNA y programas aplicables');
  if (!hasDeclaredOfficialReference(input, 'rrna')) {
    missing.push('Referencia oficial específica de RRNA revisada');
  }

  return Object.freeze({
    status: missing.length === 0 ? 'review_required' : 'incomplete',
    missing: Object.freeze(missing),
    checklist: Object.freeze([
      Object.freeze({ label: 'Datos de operación', complete: Boolean(input.tariffCode && input.regime) }),
      Object.freeze({ label: 'Valor y documentos comerciales', complete: input.hasInvoice === true }),
      Object.freeze({ label: 'Transporte y seguro', complete: input.hasTransportEvidence === true }),
      Object.freeze({ label: 'Origen y preferencia, si se invoca', complete: input.hasOriginEvidence === true }),
      Object.freeze({ label: 'RRNA y programas aplicables', complete: input.hasRrnaReview === true }),
    ]),
    disclaimer:
      'Checklist informativa: no genera ni transmite un pedimento, no valida el despacho y no sustituye la revisión del agente, agencia o autoridad aduanal.',
    sources: Object.freeze([TRADE_SOURCES.pedimento, TRADE_SOURCES.rrna]),
  });
}

export { ORIENTATION_DISCLAIMER };
