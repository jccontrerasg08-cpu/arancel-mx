export const NAVIGATION = [
  ['Explorer', '/app'],
  ['Chapters', '/chapters'],
  ['Changes', '/changes'],
  ['Figures', '/data'],
  ['Start here', '/learn'],
  ['MOA guide', '/moa'],
  ['Wiki', '/wiki'],
  ['Glossary', '/glossary'],
  ['Trade context', '/trade-context'],
  ['Trade analytics', '/trade-analytics'],
  ['Documentation', '/documentation'],
  ['Trust', '/trust'],
  ['My records', '/records'],
  ['Releases', '/releases'],
  ['Release analytics', '/release-analytics'],
  ['Features', '/features'],
  ['Community', '/community'],
  ['Import estimator', '/trade'],
];

// The header keeps four items. A group with `href` opens its page; one with
// `items` holds the remaining destinations. HEADER_ACTIONS sit beside the groups
// and FOOTER_ONLY pages are reachable from the footer, so every other
// NAVIGATION entry belongs to exactly one group.
export const NAV_GROUPS = [
  { id: 'explore', href: '/app' },
  { id: 'trade', href: '/trade' },
  { id: 'data', items: ['/data', '/trade-analytics', '/chapters', '/changes', '/releases', '/release-analytics', '/documentation'] },
  { id: 'learn', items: ['/moa', '/wiki', '/learn', '/glossary', '/trade-context'] },
];
export const HEADER_ACTIONS = ['/records'];
export const FOOTER_ONLY = ['/trust', '/features', '/community'];

// The footer lists every public page once, in four columns.
export const FOOTER_GROUPS = [
  { id: 'explore', items: ['/app', '/chapters', '/trade', '/records'] },
  { id: 'learn', items: ['/learn', '/glossary', '/wiki', '/moa', '/trade-context'] },
  { id: 'data', items: ['/data', '/trade-analytics', '/changes', '/releases', '/release-analytics', '/documentation'] },
  { id: 'project', items: ['/trust', '/features', '/community'] },
];

export const OFFICIAL_LINKS = {
  anamMoa: 'https://www.anam.gob.mx/manual-de-operacion-aduanera-moa/',
  anamMoaPdf: 'https://www.anam.gob.mx/wp-content/uploads/2022/05/Manual-de-Operacion-Aduanera-MOA-may2022.pdf',
  anamMoaNotice: 'https://www.anam.gob.mx/moa/',
  anamGlossary: 'https://www.anam.gob.mx/glosario-anam/',
  anamNormativity: 'https://www.anam.gob.mx/normatividad_2022/',
  dof: 'https://dof.gob.mx/',
  automotivePriorPermit: 'https://dof.gob.mx/nota_detalle.php?codigo=5802465&fecha=29/10/2026',
  nico: 'https://www.snice.gob.mx/cs/avi/snice/ligie.nico2022.html',
  law: 'https://www.diputados.gob.mx/LeyesBiblio/pdf/LAdua.pdf',
  inegi: 'https://cuentame.inegi.org.mx/explora/economia/comercio_exterior/',
  github: 'https://github.com/jccontrerasg08-cpu/arancel-mx',
  releases: 'https://github.com/jccontrerasg08-cpu/arancel-mx/releases',
  pypi: 'https://pypi.org/project/arancel-mx/',
};

export const AUTOMOTIVE_PRIOR_PERMIT = {
  code: '98030001',
  url: OFFICIAL_LINKS.automotivePriorPermit,
  es: {
    title: 'Permiso previo de importación',
    text: 'El numeral 1 BIS del Anexo 2.2.1 sujeta a permiso previo de la Secretaría de Economía las mercancías de esta fracción destinadas a importación definitiva o depósito fiscal. El acuerdo entró en vigor el 30 de octubre de 2026.',
    source: 'Consultar el acuerdo en el DOF',
  },
  en: {
    title: 'Prior import permit',
    text: 'Item 1 BIS of Annex 2.2.1 requires a prior Ministry of Economy permit for goods under this fraction destined for permanent importation or a bonded warehouse. The agreement entered into force on 30 October 2026.',
    source: 'Read the agreement in the DOF',
  },
};

export const EDITORIAL_PAGES = {
  '/': {
    eyebrow: 'VERIFIED DATA RELEASES',
    title: 'Tariff intelligence without losing the evidence.',
    description: 'Explore a Mexican tariff reference while keeping its release, hierarchy, source and verification context visible.',
    disclaimer: 'Public data and documented evidence. This site does not classify merchandise or provide legal advice.',
  },
  '/moa': {
    eyebrow: 'Guía de fuente oficial · ANAM',
    title: 'Manual de Operación Aduanera, en contexto.',
    description: 'Un mapa de lectura para navegar la fuente oficial sin sustituirla.',
    disclaimer: 'No sustituye el MOA ni determina trámites, requisitos o resultados para una operación individual.',
  },
  '/wiki': {
    eyebrow: 'FUENTES PRIMARIAS ENLAZADAS',
    title: 'Normatividad, con su origen visible.',
    description: 'Instrumentos oficiales agrupados por su emisor y contexto de consulta.',
    disclaimer: 'Verifica vigencia, aplicación y texto íntegro directamente con el publicador oficial.',
  },
  '/glossary': {
    eyebrow: 'FUENTE ANAM · CONSULTA 2026-08-19',
    title: 'Definiciones, con atribución visible.',
    description: 'Consulta local de términos y siglas documentadas por ANAM.',
    disclaimer: 'Las definiciones se muestran como referencia documental y no determinan requisitos o resultados.',
  },
  '/trade-context': {
    eyebrow: 'INEGI · CONTEXTO HISTÓRICO',
    title: 'Comercio exterior: datos para entender el contexto.',
    description: 'Explicación y series oficiales para importaciones, exportaciones, balanza, entidades y socios.',
    disclaimer: 'El contexto histórico no determina una fracción ni una operación individual.',
  },
  '/learn': {
    eyebrow: 'APRENDER · GUÍA PARA EMPEZAR',
    title: 'Aprende a leer el arancel de México.',
    description: 'De qué está hecho un código, qué ley lo define y dónde seguir leyendo, con la fuente oficial a la vista.',
    disclaimer: 'Es material educativo: no clasifica mercancías ni sustituye la consulta a la autoridad.',
    en: { eyebrow: 'LEARN · START HERE', title: 'Learn to read Mexico’s tariff.', description: 'What a code is made of, which law defines it and where to keep reading, with the official source in view.', disclaimer: 'This is educational material: it does not classify goods or replace asking the authority.' },
  },
  '/trade-analytics': {
    eyebrow: 'INEGI · BCMM · ANÁLISIS REPRODUCIBLE',
    title: 'Comercio exterior por país y mercancía.',
    description: 'Cortes agregados de BCMM por país y partida, con metadatos, estados y límites visibles.',
    disclaimer: 'Las cifras agregadas no determinan la clasificación ni el tratamiento de una operación individual.',
    en: { eyebrow: 'INEGI · BCMM · REPRODUCIBLE ANALYSIS', title: 'Foreign trade by partner and product.', description: 'BCMM aggregates by partner and heading, with metadata, status, and limits visible.', disclaimer: 'Aggregated figures do not determine the treatment of an individual transaction.' },
  },
  '/data': {
    eyebrow: 'DATOS · CIFRAS DE LA RELEASE',
    title: 'El arancel de México en cifras.',
    description: 'Estadísticas, tablas y datos curiosos calculados a partir de la release verificada, con su fuente a la vista.',
    disclaimer: 'Son cifras descriptivas del dataset; no determinan la clasificación ni el tratamiento arancelario de una mercancía.',
    en: { eyebrow: 'DATA · RELEASE FIGURES', title: 'Mexico’s tariff in figures.', description: 'Statistics, tables and fun facts computed from the verified release, with its source in view.', disclaimer: 'These are descriptive dataset figures; they do not determine how a good is classified or taxed.' },
  },  '/documentation': {
    eyebrow: 'CENTRO DE DOCUMENTACIÓN',
    title: 'Empieza por el contrato y luego escribe la integración.',
    description: 'Guías técnicas para consumir releases verificables, API y artefactos de verificación.',
    disclaimer: 'Cada integración debe usar una release inmutable y verificarla localmente.',
    en: { eyebrow: 'DOCUMENTATION HUB', title: 'Start with the contract, then write the integration.', description: 'Technical guides to consume verifiable releases, the API and verification artifacts.', disclaimer: 'Every integration should use an immutable release and verify it locally.' },
  },
  '/trust': {
    eyebrow: 'CONFIANZA EN CÓDIGO ABIERTO',
    title: 'Si la evidencia está incompleta, la release se detiene.',
    description: 'El modelo de confianza conecta fuentes, reconciliación, build fail-closed y verificación independiente.',
    disclaimer: 'La publicación sólo continúa cuando los controles de evidencia necesarios están completos.',
    en: { eyebrow: 'OPEN-SOURCE TRUST', title: 'When evidence is incomplete, the release stops.', description: 'The trust model connects sources, reconciliation, a fail-closed build and independent verification.', disclaimer: 'Publication continues only when the required evidence controls are complete.' },
  },
  '/records': {
    eyebrow: 'REGISTROS LOCALES DE INVESTIGACIÓN · SOLO EN ESTE DISPOSITIVO',
    title: 'Guarda evidencia a la que puedas volver.',
    description: 'Se guardan solo en este navegador. Prepara registros de investigación a partir de códigos verificados, sin cuenta ni almacenamiento en un servidor.',
    disclaimer: 'Los registros no son clasificación, opinión legal ni un pedimento; borrar datos del navegador elimina la lista.',
    en: { eyebrow: 'LOCAL RESEARCH RECORDS · THIS DEVICE ONLY', title: 'Save evidence you can return to.', description: 'Stored only in this browser. Prepare research records from verified codes without an account or server storage.', disclaimer: 'Records are not a classification, legal opinion or customs entry; clearing browser data removes the list.' },
  },
  '/chapters': {
    eyebrow: 'Estructura verificada · versión vigente',
    title: 'Capítulos, familias y jerarquía.',
    description: 'Recorre la estructura publicada sin perder el nivel inmediato de evidencia.',
    disclaimer: 'Esta es una superficie de consulta, no una herramienta de clasificación.',
  },
  '/changes': {
    eyebrow: 'CAMBIOS EN EL DOF · CÓDIGOS ARANCELARIOS',
    title: 'Cambios del DOF a los códigos arancelarios.',
    description: 'Cada decreto o acuerdo publicado en el Diario Oficial que modifica la tarifa: cuándo salió, qué fracciones tocó y dónde leer el documento original.',
    disclaimer: 'La publicación de un cambio no determina cómo se aplica a una operación individual; verifica su vigencia en la fuente oficial.',
    en: { eyebrow: 'DOF CHANGES · TARIFF CODES', title: 'DOF changes to tariff codes.', description: 'Every decree or agreement published in the Diario Oficial that changes the tariff: when it came out, which fractions it touched and where to read the original document.', disclaimer: 'The publication of a change does not determine how it applies to an individual operation; check its validity in the official source.' },
  },
};

// Editorial copy is Spanish by default; a page with an `en` entry has an English version.
export const editorialPage = (path, language) => {
  const page = EDITORIAL_PAGES[path];
  return page && language === 'en' && page.en ? { ...page, ...page.en } : page;
};

export const FALLBACK_SECTIONS = [
  { roman: 'Sección I', name: 'Animales vivos y productos del reino animal', chapter_from: 1, chapter_to: 5 },
];

export const FALLBACK_CHAPTERS = [
  { code: '01', description: 'Animales vivos', families: [{ code: '01.01', description: 'Caballos, asnos, mulos y burdéganos, vivos' }] },
];

export const MOA_GROUPS = [
  ['01', 'Actuaciones previas al despacho', 'Consulta las referencias del manual antes de la operación de despacho.', OFFICIAL_LINKS.anamMoa],
  ['02', 'Despacho aduanero', 'Navega el bloque oficial de actividades de despacho.', OFFICIAL_LINKS.anamMoa],
  ['03', 'Inspección, control y gestión', 'Revisa el contexto institucional publicado por ANAM.', OFFICIAL_LINKS.anamMoa],
  ['04', 'Actos y procedimientos legales', 'Abre el grupo de procedimientos y su fuente primaria.', OFFICIAL_LINKS.anamMoa],
  ['05', 'Compilación de beneficios', 'Consulta los beneficios y condiciones directamente en la fuente.', OFFICIAL_LINKS.anamMoa],
];

export const WIKI_REFERENCES = [
  ['Institución', 'Creación de la ANAM', 'Decreto de creación de la Agencia Nacional de Aduanas de México.', 'https://dof.gob.mx/nota_detalle.php?codigo=5623945&fecha=14/07/2021'],
  ['Institución', 'Reglamento de la ANAM', 'Reglamento publicado en el Diario Oficial de la Federación.', 'https://dof.gob.mx/nota_detalle.php?codigo=5639045&fecha=21/12/2021'],
  ['Marco aduanero', 'Ley Aduanera', 'Texto vigente disponible en la biblioteca legislativa.', OFFICIAL_LINKS.law],
  ['Marco aduanero', 'Manual de Operación Aduanera', 'Página institucional y documento enlazado por ANAM.', OFFICIAL_LINKS.anamMoa],
  ['Territorio', 'Circunscripción territorial de las aduanas', 'Acuerdo publicado en el DOF.', 'https://dof.gob.mx/nota_detalle.php?codigo=5644134&fecha=01/03/2022'],
  ['Territorio', 'Modificación de circunscripción territorial', 'Actualización publicada en el DOF.', 'https://dof.gob.mx/nota_detalle.php?codigo=5645887&fecha=17/03/2022'],
  ['Comercio exterior', 'Reglas Generales de Comercio Exterior', 'Acceso institucional a reglamentación y normatividad.', OFFICIAL_LINKS.anamNormativity],
  ['Consulta', 'Diario Oficial de la Federación', 'Publicador oficial para instrumentos normativos federales.', OFFICIAL_LINKS.dof],
  ['Consulta', 'Leyes federales', 'Biblioteca legislativa de la Cámara de Diputados.', 'https://www.diputados.gob.mx/LeyesBiblio/index.htm'],
];

export const DOCUMENTATION_LINKS = [
  ['Consumer quickstart', 'docs/consumer-quickstart.md'],
  ['External consumption', 'docs/external-consumption.md'],
  ['NICO/LIGIE guide', 'docs/nico-ligie-guide.md'],
  ['Official source roles', 'docs/official-source-roles.md'],
  ['Data model', 'docs/data-model.md'],
  ['CLI reference', 'docs/consumer-cli.md'],
  ['Production certification', 'docs/production-certification.md'],
  ['Public service observability', 'docs/operations/public-service-observability.md'],
];
