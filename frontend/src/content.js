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
  ['Trade maps', '/maps'],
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
  { id: 'data', items: ['/data', '/maps', '/trade-analytics', '/chapters', '/changes', '/releases', '/release-analytics', '/documentation'] },
  { id: 'learn', items: ['/moa', '/wiki', '/learn', '/glossary', '/trade-context'] },
];
export const HEADER_ACTIONS = ['/records'];
export const FOOTER_ONLY = ['/trust', '/features', '/community'];

// The footer lists every public page once, in four columns.
export const FOOTER_GROUPS = [
  { id: 'explore', items: ['/app', '/chapters', '/trade', '/records'] },
  { id: 'learn', items: ['/learn', '/glossary', '/wiki', '/moa', '/trade-context'] },
  { id: 'data', items: ['/data', '/maps', '/trade-analytics', '/changes', '/releases', '/release-analytics', '/documentation'] },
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
  vucem: 'https://www.ventanillaunica.gob.mx/vucem/index.html',
  sniceTreaties: 'https://www.snice.gob.mx/cs/avi/snice/tratados.html',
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

// Rule 8 of the TIGIE Complementarias: the 98.02 fractions apply only with the Ministry of Economy's authorization.
// No deadline or requirement is stated: the IMMEX 4.0 proposal's deadlines are not published in the DOF.
const WIKI = 'https://jccontrerasg08-cpu.github.io/wiki-comercio-exterior-mx/wiki/programas';
export const RULE_EIGHT = {
  prefix: '9802',
  links: { prosec: `${WIKI}/prosec/`, immex: `${WIKI}/immex/` },
  es: {
    title: 'Regla Octava',
    text: 'Las fracciones de la partida 98.02 solo se aplican con la autorización de la Regla 8.ª de las Complementarias de la TIGIE, que otorga la Secretaría de Economía conforme a sus criterios; el texto de la fracción lo indica. Se usa con PROSEC e IMMEX. arancel-mx no fija plazos ni requisitos del trámite.',
    prosec: 'PROSEC en la wiki',
    immex: 'IMMEX en la wiki',
  },
  en: {
    title: 'Rule 8',
    text: 'Fractions under heading 98.02 apply only with the authorization of Rule 8 of the TIGIE Complementary Rules, granted by the Ministry of Economy under its criteria; the fraction text says so. It is used with PROSEC and IMMEX. arancel-mx sets no deadline or requirement for the procedure.',
    prosec: 'PROSEC in the wiki',
    immex: 'IMMEX in the wiki',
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
    eyebrow: 'FUENTE ANAM · CONSULTADO EL 19 DE AGOSTO DE 2026',
    title: 'Definiciones, con atribución visible.',
    description: 'Copia local de 189 términos y siglas documentados por ANAM. El glosario no forma parte de la release arancelaria: su fecha es la de la última consulta a ANAM, no la de los datos de tarifas.',
    disclaimer: 'Desde esa consulta no se ha vuelto a comparar con el glosario oficial; antes de apoyarte en una definición, confírmala en ANAM. Las definiciones son referencia documental y no determinan requisitos o resultados.',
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
  '/maps': {
    eyebrow: 'INEGI · SECRETARÍA DE ECONOMÍA · BANCO MUNDIAL',
    title: 'Mapas del comercio exterior de México.',
    description: 'Un mapa federal y uno mundial: cuánto exporta e importa México, con qué países y desde qué estados, con cifras oficiales y su fuente a la vista.',
    disclaimer: 'Son cifras estadísticas agregadas; no determinan la clasificación, el arancel ni el tratamiento de una operación individual.',
    en: { eyebrow: 'INEGI · MINISTRY OF ECONOMY · WORLD BANK', title: 'Maps of Mexico’s foreign trade.', description: 'A federal map and a world map: how much Mexico exports and imports, with which countries and from which states, with official figures and their source in view.', disclaimer: 'These are aggregate statistics; they do not determine the classification, duty or treatment of an individual transaction.' },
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

// Articles of the Ley Aduanera that frame the customs clearance the MOA describes. Each summary was
// checked against the Cámara de Diputados text, last reform DOF 19-11-2025 (copy retrieved 2026-08-13,
// SHA-256 43927095…41d). The link opens the official PDF; the article number is the anchor to search for.
export const LAW_ARTICLES_CHECKED = '2026-12-21';
export const MOA_LAW_ARTICLES = [
  ['16-A', 'Prevalidación electrónica', 'El SAT autoriza a quienes prestan el servicio de prevalidación electrónica de los datos de los pedimentos.'],
  ['35', 'Despacho aduanero', 'Define el despacho como el conjunto de actos y formalidades para la entrada y salida de mercancías del territorio nacional.'],
  ['36', 'Pedimento', 'Quien destina mercancías a un régimen aduanero transmite a la autoridad un pedimento electrónico, en los términos de las reglas del SAT.'],
  ['36-A', 'Anexos del pedimento', 'Enumera la información que se transmite como anexo electrónico o digital del pedimento.'],
  ['40', 'Quién promueve el despacho', 'Los trámites del despacho los promueven los importadores o exportadores, o los agentes y agencias aduanales que actúan por ellos.'],
  ['47', 'Consulta de clasificación arancelaria', 'Antes de la operación, importadores, exportadores, agentes y agencias aduanales, confederaciones, cámaras o asociaciones pueden consultar al SAT la fracción y el NICO cuando una mercancía podría clasificarse en más de una o cuando desconocen su clasificación.'],
  ['48', 'Resolución y criterios de clasificación', 'Para resolver, la autoridad puede pedir la opinión del Consejo de Clasificación Arancelaria. Los dictámenes en que se apoye se publican como criterios de clasificación dentro de los 30 días siguientes a la resolución, y esta se dicta en un plazo de hasta tres meses desde que el expediente está integrado.'],
  ['49 bis', 'Resoluciones anticipadas de los tratados', 'Las resoluciones o criterios anticipados previstos en los tratados de los que México es Parte se tramitan ante el SAT conforme a sus reglas. Artículo adicionado en la reforma publicada en el DOF el 19 de noviembre de 2025.'],
  ['59-A', 'Información del valor', 'Antes del despacho, se transmite electrónicamente la información del valor y, en su caso, de la comercialización de las mercancías.'],
  ['90', 'Regímenes aduaneros', 'Enumera los regímenes a los que pueden destinarse las mercancías: definitivos, temporales, depósito fiscal, tránsito de mercancías, elaboración, transformación o reparación en recinto fiscalizado, y recinto fiscalizado estratégico.'],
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

// The eight public documents of the documentation hub. Each summary was written from the document itself
// (see tests/e2e/frontend-documentation-hub.test.mjs, which checks the path exists, the summaries are distinct and
// every example command is one the CLI really accepts). Fields: title [es, en], path, audience [es, en],
// summary [es, en], example (a command or code line taken from the document, or null).
export const DOCUMENTATION_LINKS = [
  {
    title: ['Inicio rápido para consumidores', 'Consumer quickstart'],
    path: 'docs/consumer-quickstart.md',
    audience: ['Quien integra los datos por primera vez', 'First-time integrators'],
    summary: ['Elige el punto de entrada más pequeño (hub web, CLI, Python o API estática /data/v1) e instala, descarga y verifica una release fijada antes de consultar.', 'Pick the smallest entry point (web hub, CLI, Python or the /data/v1 static API), then install, download and verify a pinned release before querying.'],
    example: 'arancel-mx data verify --dataset data-YYYY.MM.DD',
  },
  {
    title: ['Contrato de consumo externo', 'External consumption contract'],
    path: 'docs/external-consumption.md',
    audience: ['Equipos que construyen sobre arancel-mx', 'Teams building on arancel-mx'],
    summary: ['La guía canónica: qué es y qué no es el proyecto, cómo fijar versiones, verificar, consultar por CLI, Python o HTTP, autoingesta, mapeo de procedencia, fuera de alcance y licencia.', 'The canonical guide: what the project is and is not, how to pin versions, verify, query through the CLI, Python or HTTP, self-ingestion, provenance mapping, out-of-scope items and licensing.'],
    example: null,
  },
  {
    title: ['Guía NICO y LIGIE', 'NICO and LIGIE guide'],
    path: 'docs/nico-ligie-guide.md',
    audience: ['Quien necesita leer la jerarquía de códigos', 'Anyone reading the code hierarchy'],
    summary: ['Explica la jerarquía capítulo → partida → subpartida → fracción → NICO, cómo recuperar la evidencia de un código con una release fijada y qué hacer cuando no hay coincidencia. No clasifica mercancías.', 'Explains the chapter → heading → subheading → fraction → NICO hierarchy, how to retrieve a code’s evidence with a pinned release and what to do when nothing matches. It does not classify goods.'],
    example: 'arancel-mx provenance 8517130100 --dataset data-2026.08.15',
  },
  {
    title: ['Fuentes oficiales y qué herramienta usar', 'Official sources and which tool to use'],
    path: 'docs/official-source-roles.md',
    audience: ['Usuarios que deben decidir entre la fuente oficial y una release', 'Users choosing between an official source and a release'],
    summary: ['Tabla de decisión que separa el rol del DOF, SNICE/VUCEM y la autoridad del rol técnico de una release verificable, y qué significa (y qué no) una respuesta del proyecto.', 'A decision table separating the role of the DOF, SNICE/VUCEM and the authority from the technical role of a verifiable release, and what a project answer does and does not mean.'],
    example: null,
  },
  {
    title: ['Modelo de datos', 'Data model'],
    path: 'docs/data-model.md',
    audience: ['Ingenieros de datos y quien lee el DuckDB', 'Data engineers and DuckDB readers'],
    summary: ['Identificadores deterministas, niveles hs2…nico10, representación de tasas, vigencia y erratas, procedencia documental, manifiesto público schema v2 y compatibilidad mínima de DuckDB.', 'Deterministic identifiers, the hs2…nico10 levels, rate representation, validity and errata, documentary provenance, the public schema v2 manifest and the minimum DuckDB compatibility.'],
    example: null,
  },
  {
    title: ['Referencia de la CLI', 'CLI reference'],
    path: 'docs/consumer-cli.md',
    audience: ['Quien automatiza consultas desde la terminal', 'Anyone scripting lookups from a terminal'],
    summary: ['Todos los comandos de consulta y del ciclo de vida del dataset: uso sin conexión, salida JSON/CSV, comparar dos releases, exportar a Parquet, fichas en Markdown, doctor, variables de entorno y NOM del Anexo 2.4.1.', 'Every lookup and dataset-lifecycle command: offline use, JSON/CSV output, comparing two releases, Parquet export, Markdown cards, doctor, environment variables and Annex 2.4.1 NOM.'],
    example: 'arancel-mx data diff --from data-2026.08.15 --to data-2026.11.20 --format json',
  },
  {
    title: ['Certificación de producción', 'Production certification'],
    path: 'docs/production-certification.md',
    audience: ['Mantenedores del repositorio', 'Repository maintainers'],
    summary: ['Runbook del workflow manual que ejercita las fronteras de escritura de releases e issues en GitHub, con la evidencia exigida y la recuperación ante fallas. Certifica solo esas fronteras, no el contenido jurídico.', 'Runbook for the manual workflow that exercises the GitHub release and issue write boundaries, with the evidence required and failure recovery. It certifies only those boundaries, not legal content.'],
    example: null,
  },
  {
    title: ['Observabilidad del servicio público', 'Public service observability'],
    path: 'docs/operations/public-service-observability.md',
    audience: ['Mantenedores que revisan una release o un incidente', 'Maintainers reviewing a release or an incident'],
    summary: ['Qué comprueba la sonda de contrato sobre meta.json, manifest.json, records/85.json y search-index.json, cómo medir latencia, cómo interpretarla y el Lighthouse semanal.', 'What the contract probe checks on meta.json, manifest.json, records/85.json and search-index.json, how to sample latency, how to read it, and the weekly Lighthouse run.'],
    example: 'python scripts/check_public_service.py',
  },
];
