// Style: la ficha conserva la evidencia como contenido principal y ofrece el estimador como una salida contextual, no como navegación adicional.
import { LegalHistory } from './legal-history.jsx';
import { AutomationStatus } from './automation-panels.jsx';
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';

import {
  AUTOMOTIVE_PRIOR_PERMIT,
  RULE_EIGHT,
  DOCUMENTATION_LINKS,
  EDITORIAL_PAGES,
  editorialPage,
  FALLBACK_CHAPTERS,
  FALLBACK_SECTIONS,
  LAW_ARTICLES_CHECKED,
  MOA_GROUPS,
  MOA_LAW_ARTICLES,
  OFFICIAL_LINKS,
  WIKI_REFERENCES,
} from './content.js';
import { MARKETING_COPY } from './marketing-copy.js';
import { useLocale } from './locale.jsx';
import { applyPageMeta, describeRecord, setRecordMeta, SITE_ORIGIN } from './page-meta.js';
import { fichaMarkdown, safeUrl } from './ficha-markdown.js';
import { datasetTag, recordCitation } from './citation.js';
import { highlightSegments } from './highlight.js';
import { nomAnnexState } from './nom-state.js';
import { NationalNotesSection } from './national-notes-section.jsx';
import { ScianSection } from './scian-section.jsx';
import { asExampleFicha, exampleRecordFor, formatCode, searchExampleRecords, VERIFIED_EXAMPLES } from './verified-examples.js';
import { displayRate, parentFraction, selectPrimarySearchResults } from './tariff.js';
import { createStaticApi } from './static-api.js';

const REPOSITORY = 'https://github.com/jccontrerasg08-cpu/arancel-mx';
const RECORDS_KEY = 'arancel-mx-research-records';
const ImmexAnnexSection = lazy(() => import('./immex-annex-section.jsx'));
const TradeMeasuresSection = lazy(() => import('./trade-measures-section.jsx'));
// INEGI statistics (and the 47 kB state map) are only used on /trade-context, so they load with that page.
const TradeBalance = lazy(() => import('./trade-balance.jsx').then((module) => ({ default: module.TradeBalance })));
const TradeStructure = lazy(() => import('./trade-structure.jsx').then((module) => ({ default: module.TradeStructure })));
const StateExports = lazy(() => import('./state-exports.jsx').then((module) => ({ default: module.StateExports })));

// Same-origin static data tree: GitHub Pages behind a Vercel rewrite in
// production, the FastAPI app's /data/v1 route locally (decision 0002).
export const DATA_BASE = '/data/v1';
const dataClient = createStaticApi({ base: DATA_BASE });

function api(path, signal) {
  return dataClient.request(path, signal);
}

// A generic row ("Los demás.") only makes sense under its heading and
// subheading, so each result carries the descriptions of its HS4 and HS6
// ancestors. Missing context never hides a result.
async function withHierarchyContext(results, signal) {
  return Promise.all(results.map(async (item) => {
    const record = item.record || item;
    if (!record.code || record.code.length <= 4) return item;
    // Ancestors live in the chapter file the search already loaded.
    const widths = [4, 6, 8].filter((width) => width < record.code.length);
    const ancestors = await Promise.all(
      widths.map((width) => api(`/v1/lookup/${record.code.slice(0, width)}`, signal).catch(() => null)),
    );
    const context = ancestors
      .filter((entry) => entry && entry.description)
      .map((entry) => entry.description.replace(/[.:]$/u, ''));
    return context.length ? { ...item, context } : item;
  }));
}

const chapterDataUrl = (code) => `${DATA_BASE}/records/${String(code).slice(0, 2)}.json`;

function PageHero({ page, children, className = '' }) {
  return <section className={`page-hero ${className}`}><p className="eyebrow">{page.eyebrow}</p><h1>{page.title}</h1><p>{page.description}</p>{children}<p className="disclaimer">{page.disclaimer}</p></section>;
}

function External({ href, children }) {
  return <a href={href} target="_blank" rel="noreferrer">{children} <span aria-hidden="true">↗</span></a>;
}

// Official list of Mexico's trade agreements (Secretaría de Economía), shared by the trade context page and the record page.
const TRADE_AGREEMENTS_URL = 'https://www.gob.mx/se/acciones-y-programas/comercio-exterior-paises-con-tratados-y-acuerdos-firmados-con-mexico';
const localize = (language, spanish, english) => language === 'en' ? english : spanish;

const exampleKind = (example) => example.level === 'hs2' ? 'HS' : example.level === 'nico10' ? 'NICO' : 'Fracción';
const localizedRate = (rate, language) => {
  const value = displayRate(rate);
  return language === 'es' && value === 'Consult release' ? 'Consultar release' : value;
};

// Clipboard API first; a hidden textarea covers contexts where it is blocked.
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const field = document.createElement('textarea');
    field.value = text;
    field.setAttribute('readonly', '');
    field.style.position = 'fixed';
    field.style.opacity = '0';
    document.body.appendChild(field);
    field.select();
    try { return document.execCommand('copy'); } catch { return false; } finally { field.remove(); }
  }
}
const HOME_TILE_ICONS = {
  explore: <><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></>,
  learn: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5Z"/><path d="M4 21.5V5.5"/><path d="M9 8h7"/></>,
  data: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>,
  trust: <><path d="M12 3 4 6v6c0 4.5 3.2 8 8 9 4.8-1 8-4.5 8-9V6Z"/><path d="m9 12 2 2 4-4"/></>,
};

function usePublicRelease() {
  const [release, setRelease] = useState(null);
  useEffect(() => {
    const controller = new AbortController();
    api('/v1/meta', controller.signal)
      .then(metadata => { if (!controller.signal.aborted) setRelease(metadata || {}); })
      .catch(() => { if (!controller.signal.aborted) setRelease({}); });
    return () => controller.abort();
  }, []);
  return release;
}

const verifiedRelease = release => release?.release_verified === true && release.structural_valid === true;
const countLabel = (release, level) => {
  const count = release?.level_counts?.[level];
  return Number.isSafeInteger(count) && count >= 0 ? count.toLocaleString('en-US') : '—';
};

// The 22 sections of the LIGIE by their first and last chapter (chapter 77 is reserved, 98 holds special operations).
const SECTION_RANGES = [[1, 5], [6, 14], [15, 15], [16, 24], [25, 27], [28, 38], [39, 40], [41, 43], [44, 46], [47, 49], [50, 63], [64, 67], [68, 70], [71, 71], [72, 83], [84, 85], [86, 89], [90, 92], [93, 93], [94, 96], [97, 97], [98, 98]];
const ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII'];
const MOSAIC_CHAPTERS = SECTION_RANGES.flatMap(([from, to], section) => Array.from({ length: to - from + 1 }, (_, i) => ({ code: String(from + i).padStart(2, '0'), section })));

export function HomePage() {
  const [query, setQuery] = useState('');
  const [view, setView] = useState('people');
  const navigate = useNavigate();
  const { copy, language } = useLocale();
  const release = usePublicRelease();
  const dailyCounts = [countLabel(release, 'fraccion8'), countLabel(release, 'nico10')];
  const submit = (event) => {
    event.preventDefault();
    navigate(`/app${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''}`);
  };
  const tabs = [['people', copy.home.tabPeople], ['agents', copy.home.tabAgents]];
  const onTabKey = (event) => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    const next = view === 'people' ? 'agents' : 'people';
    setView(next);
    document.getElementById(`home-tab-${next}`)?.focus();
  };
  const chapter = localize(language, 'Capítulo', 'Chapter');
  const section = localize(language, 'sección', 'section');
  return <>
    <section className="home-hero" aria-labelledby="home-title">
      <div className="home-hero__copy">
        <p className="release-pill" data-testid="release-pill">{verifiedRelease(release) && <span aria-hidden="true"/>}{release?.dataset_version ? `release ${release.dataset_version}` : localize(language, 'Corte sin confirmar', 'Release unconfirmed')}{verifiedRelease(release) && ` · ${copy.home.verified}`}</p>
        <h1 id="home-title">{copy.home.title}{copy.home.titleEmphasis && <span>{copy.home.titleEmphasis}</span>}</h1>
        <p className="home-hero__lead">{copy.home.description}</p>
        <div className="home-console">
          <div className="home-console__tabs" role="tablist" aria-label={copy.home.tabsLabel}>{tabs.map(([id, label]) => <button key={id} id={`home-tab-${id}`} type="button" role="tab" aria-selected={view === id} aria-controls={`home-panel-${id}`} tabIndex={view === id ? 0 : -1} onClick={() => setView(id)} onKeyDown={onTabKey}>{label}</button>)}</div>
          <div id="home-panel-people" role="tabpanel" aria-labelledby="home-tab-people" hidden={view !== 'people'}>
            <form className="hero-search" onSubmit={submit}><label htmlFor="home-query">{copy.home.searchLabel}</label><div className="inline-form"><input id="home-query" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={copy.home.searchPlaceholder}/><button className="button primary" type="submit">{copy.home.submit}</button></div></form>
            <div className="home-chips"><span>{copy.home.tryWith}</span>{VERIFIED_EXAMPLES.map((example) => <Link key={example.code} className="chip" viewTransition to={`/app?q=${encodeURIComponent(formatCode(example.code))}`} title={example.description}>{formatCode(example.code)}</Link>)}</div>
          </div>
          <div id="home-panel-agents" role="tabpanel" aria-labelledby="home-tab-agents" hidden={view !== 'agents'}>
            <p>{copy.home.agentsLead}</p>
            <pre className="home-console__code"><code>curl -s {SITE_ORIGIN}{DATA_BASE}/records/85.json</code></pre>
            <ul className="home-console__links"><li><a href="/llms.txt">llms.txt</a></li><li><a href={`${DATA_BASE}/meta.json`}>meta.json</a></li><li><Link to="/documentation">{copy.home.agentsDocs}</Link></li></ul>
          </div>
        </div>
        <dl className="home-stats">{copy.home.metrics.map(([value, label], i) => <div key={label}><dt>{label}</dt><dd>{dailyCounts[i] ?? value}</dd></div>)}</dl>
      </div>
      <figure className="home-mosaic" aria-labelledby="home-mosaic-caption">
        <ol className="home-mosaic__grid" aria-label={copy.home.mosaicLabel}>{MOSAIC_CHAPTERS.map(({ code, section: index }) => <li key={code} className={index % 2 ? 'is-odd' : undefined}>{code === '77' ? <span title={localize(language, 'Capítulo 77, reservado', 'Chapter 77, reserved')}>77</span> : <Link to={`/app/record/${code}`} title={`${chapter} ${code} · ${section} ${ROMAN[index]}`} aria-label={`${chapter} ${code}, ${section} ${ROMAN[index]}`}>{code}</Link>}</li>)}</ol>
        <figcaption id="home-mosaic-caption">{copy.home.mosaicLabel}. {copy.home.mosaicHint}</figcaption>
      </figure>
    </section>
    <section className="home-start" aria-labelledby="home-start-title"><h2 id="home-start-title">{copy.home.startTitle}</h2><div className="home-tiles">{copy.home.tiles.map(([description, href, id]) => <Link key={id} className={`home-tile home-tile--${id}`} to={href} viewTransition><span className="home-tile__badge"><svg viewBox="0 0 24 24" aria-hidden="true">{HOME_TILE_ICONS[id]}</svg><strong>{copy.navGroups[id]}</strong></span><p>{description}</p></Link>)}</div></section>
  </>;
}

export function ExplorerPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { language } = useLocale();
  const initial = new URLSearchParams(location.search).get('q') || '';
  const nomQuery = /^NOM(?:-[A-Z0-9/-]*)?$/iu.test(initial.trim());
  const [query, setQuery] = useState(initial);
  const [state, setState] = useState({ kind: initial ? 'loading' : 'idle', results: [] });
  const [suggestions, setSuggestions] = useState([]);
  const [activeSuggestion, setActiveSuggestion] = useState(-1);
  const [attempt, setAttempt] = useState(0);
  const [visibleNomCount, setVisibleNomCount] = useState(30);
  const suggestionGeneration = useRef(0);

  useEffect(() => setQuery(initial), [initial]);
  useEffect(() => setVisibleNomCount(30), [initial]);
  useEffect(() => {
    if (!initial) return;
    const controller = new AbortController();
    setState({ kind: 'loading', results: [] });
    if (nomQuery) {
      dataClient.nomSearch(initial, 10000, controller.signal)
        .then((found) => {
          if (controller.signal.aborted) return;
          const status = found.annex?.status;
          setState(status === 'available' || status === 'carried_forward'
            ? { kind: 'nom', ...found }
            : { kind: 'nom-unavailable', ...found });
        })
        .catch(() => { if (!controller.signal.aborted) setState({ kind: 'nom-unavailable', entries: [] }); });
      return () => controller.abort();
    }
    api(`/v1/search?q=${encodeURIComponent(initial)}&limit=10`, controller.signal)
      .then((results) => withHierarchyContext(selectPrimarySearchResults(results, initial), controller.signal))
      .then((primaryResults) => {
        setState(primaryResults.length ? { kind: 'results', results: primaryResults } : { kind: 'empty', results: [] });
      })
      .catch(() => {
        const results = searchExampleRecords(initial);
        setState(results.length ? { kind: 'results', results, fallback: true } : { kind: 'error', results: [] });
      });
    return () => controller.abort();
  }, [attempt, initial, nomQuery]);
  useEffect(() => {
    const candidate = query.trim();
    if (initial || !candidate) {
      suggestionGeneration.current += 1;
      setSuggestions([]);
      return undefined;
    }
    const generation = ++suggestionGeneration.current;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      api(`/v1/search?q=${encodeURIComponent(candidate)}&limit=5`, controller.signal)
        .then((results) => {
          if (generation === suggestionGeneration.current) setSuggestions(selectPrimarySearchResults(results, candidate).slice(0, 5));
        })
        .catch(() => {
          if (generation === suggestionGeneration.current) setSuggestions(searchExampleRecords(candidate).slice(0, 5));
        });
    }, 180);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [query, initial]);
  useEffect(() => setActiveSuggestion(-1), [suggestions, query]);

  const submit = (event) => {
    event.preventDefault();
    const normalized = query.replace(/\D/g, '');
    if (!query.trim()) return setState({ kind: 'idle', results: [] });
    if ([2, 4, 6, 8, 10].includes(normalized.length) && normalized.length === query.replace(/[.\s-]/g, '').length) return navigate(`/app/record/${normalized}`);
    navigate(`/app?q=${encodeURIComponent(query.trim())}`);
  };
  const selectSuggestion = (index) => {
    const record = suggestions[index]?.record || suggestions[index];
    if (record) navigate(`/app/record/${record.code}`);
  };
  const onQueryKeyDown = (event) => {
    if (event.key === 'Escape') {
      suggestionGeneration.current += 1;
      setSuggestions([]);
      setActiveSuggestion(-1);
      return;
    }
    if (!suggestions.length) return;
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveSuggestion((current) => Math.min(current + 1, suggestions.length - 1));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveSuggestion((current) => Math.max(current - 1, 0));
    } else if (event.key === 'Enter' && activeSuggestion >= 0) {
      event.preventDefault();
      selectSuggestion(activeSuggestion);
    }
  };
  const copy = {
    hero: language === 'en' ? { eyebrow: 'VERIFIED RELEASE EXPLORER', title: 'Explore a tariff reference without losing its path.', description: 'Inspect hierarchy, release context and recorded evidence without treating a search result as a legal determination.', disclaimer: 'Public data and documented evidence. This site does not classify merchandise or provide legal advice.' } : { eyebrow: 'EXPLORADOR DE RELEASES VERIFICADOS', title: 'Explora una referencia arancelaria sin perder su camino.', description: 'Revisa jerarquía, contexto de release y evidencia registrada sin tratar un resultado de búsqueda como una determinación legal.', disclaimer: 'Datos públicos y evidencia documentada. Este sitio no clasifica mercancías ni proporciona asesoría legal.' },
    label: localize(language, 'Código, descripción o NOM', 'Code, description or NOM'), placeholder: localize(language, 'p. ej. 8517.13.01 o NOM-024', 'e.g. 8517.13.01 or NOM-024'), submit: localize(language, 'Consultar release', 'Inspect release'), loading: localize(language, 'Buscando…', 'Searching…'), idle: localize(language, 'Ingresa un código arancelario, descripción o NOM.', 'Enter a tariff code, description or NOM.'), searching: localize(language, 'Buscando en la release verificada…', 'Searching the verified release…'), results: localize(language, 'Resultados verificados encontrados en la release registrada.', 'Verified results found in the recorded release presentation.'), empty: localize(language, 'No hay registros verificados que coincidan. Prueba 2, 4, 6, 8 o 10 dígitos, o una descripción más concreta.', 'No verified records match this search. Try 2, 4, 6, 8, or 10 digits, or a more specific description.'), error: localize(language, 'La release verificada no está disponible temporalmente.', 'The verified release is temporarily unavailable.'), retry: localize(language, 'Reintentar', 'Retry'), suggestions: localize(language, 'Rutas verificadas posibles', 'Possible verified paths'), noSuggestions: localize(language, 'Ninguna ruta verificada coincide con el texto actual.', 'No verified path matches the current text.'), verifiedResults: localize(language, 'resultados verificados', 'verified results'), inspect: localize(language, 'Ver ficha verificada', 'Inspect verified record'), activeRelease: localize(language, 'Resultado de la release verificada activa.', 'Active verified release result.'), fallback: localize(language, 'Ejemplo de presentación registrada mientras la release activa no está disponible.', 'Recorded presentation example while the active release is unavailable.'), tree: localize(language, 'Árbol de decisión progresivo', 'Progressive decision tree'), ready: localize(language, 'Ingresa un código completo o una descripción.', 'Enter a complete code or description.'), example: localize(language, 'Fracción de ejemplo · 85.17.13.01', 'Example fraction · 85.17.13.01'), exampleDescription: localize(language, 'IGI e IGE aparecen sólo cuando se recupera una fracción verificada.', 'IGI and IGE appear only when a verified fraction record is retrieved.'), try: localize(language, 'Probar teléfonos', 'Try phones'), browse: localize(language, 'Explorar árbol visual', 'Browse visual tree'), emptyTitle: localize(language, 'Estructura de ejemplo, no un resultado.', 'Example structure, not a result.'), emptyDescription: localize(language, 'Usa el Explorador para revisar sólo registros recuperados desde la release verificada activa.', 'Use the Explorer to inspect only records retrieved from the active verified release.')
  };
  const exactNom = state.kind === 'nom' ? state.entries.find((entry) => entry.nom === initial.trim().toUpperCase()) : null;
  const nomFractions = exactNom?.fractions || [];

  return <>
    <PageHero className="page-hero--explorer" page={{
      ...copy.hero,
    }} />
    <section className="workspace"><form onSubmit={submit} className="search-form"><label htmlFor="app-query">{copy.label}</label><div className="inline-form"><input data-testid="search-input" id="app-query" type="search" role="combobox" aria-autocomplete="list" aria-expanded={!initial && query.trim().length > 0 && suggestions.length > 0} aria-controls="live-suggestions-list" aria-activedescendant={activeSuggestion >= 0 ? `suggestion-${activeSuggestion}` : undefined} autoComplete="off" value={query} onKeyDown={onQueryKeyDown} onChange={(event) => setQuery(event.target.value)} placeholder={copy.placeholder}/><button data-testid="search-submit" className="button primary" type="submit" disabled={state.kind === 'loading'}>{state.kind === 'loading' ? copy.loading : copy.submit}</button></div><div role="status" aria-live="polite" className="status">{state.kind === 'idle' && copy.idle}{state.kind === 'loading' && copy.searching}{state.kind === 'results' && copy.results}{state.kind === 'empty' && copy.empty}{state.kind === 'nom' && localize(language, `Índice de NOM del Anexo 2.4.1 · ${state.dataset_tag || 'release sin identificador'}. Asociación por fracción, no determinación para un producto.`, `Annex 2.4.1 NOM index · ${state.dataset_tag || 'unidentified release'}. Fraction-level association, not a product determination.`)}{state.kind === 'nom-unavailable' && localize(language, 'Índice NOM no disponible en esta release. No se puede concluir aplicabilidad.', 'NOM index unavailable in this release. Applicability cannot be determined.')}{state.kind === 'error' && <>{copy.error} <button type="button" className="text-button" onClick={() => setAttempt((current) => current + 1)}>{copy.retry}</button></>}</div></form>
      {!initial && query.trim() && <section data-testid="live-suggestions" className="live-suggestions" aria-label={copy.suggestions}><p>{copy.suggestions}</p>{suggestions.length ? <div id="live-suggestions-list" role="listbox">{suggestions.map((item, index) => { const record = item.record || item; return <button id={`suggestion-${index}`} key={record.code} role="option" aria-selected={index === activeSuggestion} className={index === activeSuggestion ? 'is-active' : ''} type="button" onMouseEnter={() => setActiveSuggestion(index)} onClick={() => selectSuggestion(index)}><strong>{formatCode(record.code)}</strong><span lang={language === 'en' ? 'es-MX' : undefined}>{record.description}</span></button>; })}</div> : <small>{copy.noSuggestions}</small>}</section>}
      {state.kind === 'nom' && <section className="result-list" data-testid="nom-index-results" aria-label={localize(language, 'Resultados NOM del Anexo 2.4.1', 'Annex 2.4.1 NOM results')}>
        <h2>{exactNom ? exactNom.nom : localize(language, `${state.total} NOM coincidentes`, `${state.total} matching NOM identifiers`)}</h2>
        {state.annex?.status === 'carried_forward' && <p>{localize(language, `Datos conservados de la release ${state.annex.carried_from || 'anterior'}.`, `Data carried forward from release ${state.annex.carried_from || 'prior'}.`)}</p>}
        {!state.total && <p>{localize(language, 'Sin coincidencias en el índice de esta release. La ausencia aquí no confirma que una NOM no aplique a tu producto.', 'No matches in this release’s index. Absence here does not establish that a NOM does not apply to your product.')}</p>}
        {!exactNom && state.entries.map((entry) => <article key={entry.nom}><div><h3>{entry.nom}</h3><p>{localize(language, `${entry.fractions.length} fracciones listadas`, `${entry.fractions.length} listed fractions`)}</p></div><Link className="button" to={`/app?q=${encodeURIComponent(entry.nom)}`}>{localize(language, 'Ver fracciones', 'View fractions')}</Link></article>)}
        {exactNom && <><p>{localize(language, `${nomFractions.length} fracciones listadas en esta release. Revisa el alcance y las excepciones del anexo en cada ficha.`, `${nomFractions.length} fractions listed in this release. Inspect the annex scope and exceptions on each record.`)}</p>{nomFractions.slice(0, visibleNomCount).map((code) => <article key={code}><div><h3><code>{formatCode(code)}</code></h3></div><Link className="button" to={`/app/record/${code}`}>{copy.inspect}</Link></article>)}{visibleNomCount < nomFractions.length && <button className="button" type="button" onClick={() => setVisibleNomCount((count) => count + 30)}>{localize(language, 'Mostrar más fracciones', 'Show more fractions')}</button>}</>}
      </section>}
      {state.kind === 'results' && <><p className="status">{state.fallback ? copy.fallback : copy.activeRelease}</p><section className="result-list" aria-label={copy.results}><h2>{state.results.length} {copy.verifiedResults}</h2>{state.results.map((item) => { const record = item.record || item; return <article data-testid="result-card" key={record.code}><div><span>{item.match_kind || 'verified match'}</span><h3><code>{formatCode(record.code)}</code></h3>{item.context?.length > 0 && <p data-testid="result-context" className="result-context" lang="es-MX" title={item.context.join(' › ')}>{item.context.join(' › ')}</p>}<p data-testid="result-description" lang={language === 'en' ? 'es-MX' : undefined}>{highlightSegments(record.description, initial).map((segment, index) => (segment.match ? <mark key={index}>{segment.text}</mark> : segment.text))}</p><small>{record.dataset_version || 'active release'} · {record.level}</small></div><Link className="button" to={`/app/record/${record.code}`}>{copy.inspect}</Link></article>; })}</section><section data-testid="hierarchy-card" className="example-note"><h2>{copy.tree}</h2><p>{state.results[0] && (state.results[0].record || state.results[0]).code}</p><p data-testid="tree-filter-status">{formatCode(initial)}</p></section></>}
      {state.kind === 'idle' && <><h2>{copy.ready}</h2><aside data-testid="example-fraction" className="example-note"><strong>{copy.example}</strong><p>{copy.exampleDescription}</p><div className="hero-actions"><button className="button" type="button" onClick={() => navigate('/app?q=teléfonos')}>{copy.try}</button><Link to="/chapters">{copy.browse}</Link></div></aside></>}
      {state.kind === 'empty' && <aside className="example-note"><strong>{copy.emptyTitle}</strong><p>{copy.emptyDescription}</p><Link to="/chapters">{copy.browse}</Link></aside>}
    </section>
  </>;
}

// Long legal descriptions stay in the DOM but fold to two lines until the reader asks for more.
function HierarchyItem({ label, description, language, depth = 0 }) {
  const [expanded, setExpanded] = useState(false);
  const long = description.length > 150;
  return <li style={{ '--depth': depth }}><strong>{label}</strong> <span className={long && !expanded ? 'is-clamped' : undefined}>{description}</span>{long && <button className="text-button" type="button" aria-expanded={expanded} onClick={() => setExpanded((current) => !current)}>{expanded ? localize(language, 'Ver menos', 'Show less') : localize(language, 'Ver completo', 'Show full text')}</button>}</li>;
}
export function RecordPage() {
  const { code } = useParams();
  const { pathname } = useLocation();
  const { language } = useLocale();
  const [state, setState] = useState({ kind: 'loading' });
  const [retry, setRetry] = useState(0);
  const [saved, setSaved] = useState(false);
  const [snapshots, setSnapshots] = useState(() => { try { return JSON.parse(localStorage.getItem('arancel-mx-fichas-locales') || '[]'); } catch { return []; } });
  const [treeFilter, setTreeFilter] = useState('');
  const [allSiblings, setAllSiblings] = useState(false);
  useEffect(() => setAllSiblings(false), [code]);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!copied) return undefined;
    const timer = window.setTimeout(() => setCopied(false), 2000);
    return () => window.clearTimeout(timer);
  }, [copied]);
  // A printout should contain every section, so collapsed ones open for printing and close again after.
  useEffect(() => {
    let opened = [];
    const before = () => {
      opened = [...document.querySelectorAll('.record-page details:not([open])')];
      opened.forEach((element) => { element.open = true; });
    };
    const after = () => {
      opened.forEach((element) => { element.open = false; });
      opened = [];
    };
    window.addEventListener('beforeprint', before);
    window.addEventListener('afterprint', after);
    return () => {
      window.removeEventListener('beforeprint', before);
      window.removeEventListener('afterprint', after);
    };
  }, []);
  const [cited, setCited] = useState(false);
  useEffect(() => {
    if (!cited) return undefined;
    const timer = window.setTimeout(() => setCited(false), 2000);
    return () => window.clearTimeout(timer);
  }, [cited]);
  const copy = language === 'en' ? { breadcrumb: 'Breadcrumb', home: 'Home', explore: 'Explore', copyCode: 'Copy code', copied: 'Copied', levels: ['Chapter', 'Heading', 'Subheading', 'Fraction', 'NICO'], loading: 'Retrieving verified hierarchy and recorded evidence…', unavailable: 'The verified release is temporarily unavailable.', retry: 'Retry', explorer: 'Return to Explorer', ready: 'Verified record ready.', eyebrow: 'VERIFIED RECORD', context: 'Release context, not advice.', fallback: 'Recorded presentation example while the verified release is temporarily unavailable.', unit: 'Unit', release: 'Release', validity: 'Validity of the published rate', validitySince: 'since', validityUntil: 'until', validityUnknown: 'No dated range recorded', estimate: 'Estimate import contributions', estimateTitle: 'Estimate after selecting a fraction or NICO.', estimateDescription: 'This hierarchy level provides context, but the estimator needs an 8-digit fraction or a 10-digit NICO.', compatible: 'Find a compatible fraction', saved: 'Saved locally', save: 'Save locally', export: 'Export snapshots', generalRateNote: 'IGI and IGE are the general rates of the LIGIE as published in this release. A preferential rate under a trade agreement (T-MEC, EU, CPTPP and others) applies only when origin is proved under that agreement; this release does not include preferential rates.', agreements: 'Mexico’s trade agreements (Ministry of Economy)', downloadMd: 'Download record (.md)', print: 'Print or save as PDF', printSource: 'Printed from', printRelease: 'release', printNotice: 'Printed reference copy; not an official classification and no substitute for the DOF.', cite: 'Copy citation', cited: 'Citation copied', tree: 'Progressive decision tree', filter: 'Filter this hierarchy by a parent code', filterHint: 'Use a prefix such as 8517 to narrow this visible path; this does not run a new search.', provenance: 'Recorded provenance', siblings: 'Other fractions in heading', nomTitle: 'NOM listed for this fraction', nomNote: 'This lists what to check; it does not determine whether your product is subject. Each NOM can be limited to certain products: read the limit shown and confirm in the official annex.', nomLimit: 'Limit in the annex', nomSection: 'Section', nomSource: 'Annex 2.4.1, SE foreign-trade rules', nomPage: 'page', nomCarried: 'The current Annex 2.4.1 could not be read today, so this list comes from the annex as read in release', nomNone: 'This fraction is not listed in Annex 2.4.1 as read in this release. Other regulations may still apply.', nomUnavailable: 'The NOM data from Annex 2.4.1 is not available in this release. Check the official annex.', nomNoneCarried: 'This fraction is not listed in Annex 2.4.1 as read in an earlier release, because the current annex could not be read today. Other regulations may still apply. Annex read in release', nomUnknown: 'This release does not say whether it includes Annex 2.4.1, so it cannot tell whether this fraction is listed. Check the official annex; this is not a statement that no NOM applies.', nomNumerals: { 1: 'Imports subject to NOM (rule 2.4.3)', 2: 'Imports subject to NOM, without the rule 2.4.11 exemption', 3: 'Commercial and sanitary information on imports (rule 2.4.8)', 4: 'Exports subject to NOM (rule 2.4.9)', 5: 'Emergency NOM on imports (rule 2.4.3)' }, siblingsMore: 'Show the remaining', noProvenance: 'No provenance entries are currently available.', jumpLabel: 'Record sections', jumpSummary: 'Summary', jumpTree: 'Hierarchy', jumpProvenance: 'Provenance', source: 'Official source' } : { breadcrumb: 'Ruta de navegación', home: 'Inicio', explore: 'Explorar', copyCode: 'Copiar código', copied: 'Copiado', levels: ['Capítulo', 'Partida', 'Subpartida', 'Fracción', 'NICO'], loading: 'Recuperando jerarquía verificada y evidencia registrada…', unavailable: 'La release verificada no está disponible temporalmente.', retry: 'Reintentar', explorer: 'Volver al Explorador', ready: 'Registro verificado listo.', eyebrow: 'REGISTRO VERIFICADO', context: 'Contexto de release, no asesoría.', fallback: 'Ejemplo de presentación registrada mientras la release verificada no está disponible.', unit: 'Unidad', release: 'Release', validity: 'Vigencia de la tasa publicada', validitySince: 'desde', validityUntil: 'hasta', validityUnknown: 'Sin fecha registrada', estimate: 'Estimar contribuciones de importación', estimateTitle: 'Estima después de seleccionar una fracción o NICO.', estimateDescription: 'Este nivel jerárquico aporta contexto, pero el estimador requiere una fracción de 8 dígitos o un NICO de 10 dígitos.', compatible: 'Buscar una fracción compatible', saved: 'Guardado localmente', save: 'Guardar localmente', export: 'Exportar fichas', generalRateNote: 'El IGI y el IGE son las tasas generales de la LIGIE tal como las publica esta release. Una tasa preferencial de un tratado (T-MEC, Unión Europea, CPTPP y otros) sólo aplica si se acredita el origen conforme a ese tratado; esta release no incluye tasas preferenciales.', agreements: 'Tratados y acuerdos de México (Secretaría de Economía)', downloadMd: 'Descargar ficha (.md)', print: 'Imprimir o guardar PDF', printSource: 'Impreso desde', printRelease: 'release', printNotice: 'Copia impresa de consulta; no es una clasificación oficial ni sustituye el DOF.', cite: 'Copiar cita', cited: 'Cita copiada', tree: 'Árbol de decisión progresivo', filter: 'Filtrar esta jerarquía por un código padre', filterHint: 'Usa un prefijo como 8517 para acotar este camino visible; no realiza una búsqueda nueva.', provenance: 'Procedencia registrada', siblings: 'Otras fracciones de la partida', nomTitle: 'NOM que el anexo lista para esta fracción', nomNote: 'Esto señala qué revisar; no determina si tu producto está sujeto. Cada NOM puede limitarse a ciertos productos: lee la acotación que se muestra y confirma en el anexo oficial.', nomLimit: 'Acotación del anexo', nomSection: 'Sección', nomSource: 'Anexo 2.4.1 de las reglas de comercio exterior de la SE', nomPage: 'página', nomCarried: 'Hoy no se pudo leer el Anexo 2.4.1 vigente, así que esta lista viene del anexo tal como se leyó en la release', nomNone: 'Esta fracción no aparece en el Anexo 2.4.1 tal como se leyó en esta release. Otras regulaciones pueden aplicar.', nomUnavailable: 'Los datos de NOM del Anexo 2.4.1 no están disponibles en esta release. Consulta el anexo oficial.', nomNoneCarried: 'Esta fracción no aparece en el Anexo 2.4.1 tal como se leyó en una release anterior, porque hoy no se pudo leer el anexo vigente. Otras regulaciones pueden aplicar. Anexo leído en la release', nomUnknown: 'Esta release no indica si incluye el Anexo 2.4.1, así que no se puede saber si esta fracción aparece. Consulta el anexo oficial; esto no significa que no aplique ninguna NOM.', nomNumerals: { 1: 'Importación sujeta a NOM (regla 2.4.3)', 2: 'Importación sujeta a NOM, sin la exención de la regla 2.4.11', 3: 'Información comercial y sanitaria en importación (regla 2.4.8)', 4: 'Exportación sujeta a NOM (regla 2.4.9)', 5: 'NOM de emergencia en importación (regla 2.4.3)' }, siblingsMore: 'Mostrar las restantes', noProvenance: 'No hay entradas de procedencia disponibles actualmente.', jumpLabel: 'Secciones de la ficha', jumpSummary: 'Resumen', jumpTree: 'Jerarquía', jumpProvenance: 'Procedencia', source: 'Fuente oficial' };
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api(`/v1/ficha/${code}`, controller.signal), api(`/v1/codes/${code}/provenance`, controller.signal).catch(() => []), api(`/v1/codes/${code}/siblings`, controller.signal).catch(() => []), api(`/v1/codes/${code}/regulations`, controller.signal).catch(() => ({ requirements: [], sources: {}, annex: null })), api(`/v1/chapters/${String(code).replace(/\D/g, '').slice(0, 2)}/national-notes`, controller.signal).catch(() => null), api('/v1/meta', controller.signal).catch(() => null)])
      .then(([ficha, provenance, siblings, regulations, nationalNotes, meta]) => !controller.signal.aborted && setState({ kind: 'ready', ficha, provenance, siblings, regulations, nationalNotes, meta }))
      .catch(() => {
        if (controller.signal.aborted) return;
        const record = exampleRecordFor(code);
        setState(record ? { kind: 'ready', ficha: asExampleFicha(record), provenance: [], fallback: true } : { kind: 'error' });
      });
    return () => controller.abort();
  }, [code, retry]);
  // Once the record is known, the tab title and the shared preview name the fraction.
  useEffect(() => {
    if (state.kind !== 'ready') return;
    const loaded = state.ficha.record || state.ficha;
    const digits = String(loaded.code || '').replace(/[.\s-]/g, '');
    const withRates = loaded.level === 'fraccion8' || digits.length === 8;
    const meta = { path: pathname, ...describeRecord({ code: state.ficha.formatted_code || formatCode(loaded.code), description: loaded.description, rates: withRates ? `IGI ${localizedRate(loaded.igi, language)} · IGE ${localizedRate(loaded.ige, language)}` : '', language }) };
    setRecordMeta(meta);
    applyPageMeta({ pathname, title: meta.title, summary: meta.summary, locale: language === 'en' ? 'en_US' : 'es_MX' });
  }, [state, language, pathname]);
  if (state.kind === 'loading') return <><p className="status" role="status">{copy.loading}</p><div className="record-skeleton" aria-hidden="true"><span className="skeleton"/><span className="skeleton"/><div><span className="skeleton"/><span className="skeleton"/><span className="skeleton"/><span className="skeleton"/></div></div></>;
  if (state.kind === 'error') return <section className="empty-state"><h1>{copy.unavailable}</h1><button className="button primary" type="button" onClick={() => setRetry((current) => current + 1)}>{copy.retry}</button><Link to="/app">{copy.explorer}</Link></section>;
  const { ficha, provenance } = state;
  const siblings = state.siblings || [];
  const regulations = state.regulations || { requirements: [], sources: {}, annex: null };
  const record = ficha.record || ficha;
  const save = () => {
    const existing = JSON.parse(localStorage.getItem(RECORDS_KEY) || '[]');
    const next = [{ code: record.code, description: record.description, level: record.level, dataset_version: record.dataset_version, savedAt: new Date().toISOString() }, ...existing.filter((entry) => entry.code !== record.code)].slice(0, 50);
    localStorage.setItem(RECORDS_KEY, JSON.stringify(next));
    const nextSnapshots = [{ code: record.code, description: record.description, dataset_version: record.dataset_version, saved_at: new Date().toISOString() }, ...snapshots.filter((entry) => entry.code !== record.code)].slice(0, 50);
    localStorage.setItem('arancel-mx-fichas-locales', JSON.stringify(nextSnapshots));
    setSnapshots(nextSnapshots);
    setSaved(true);
  };
  const citation = state.fallback ? null : recordCitation({ meta: state.meta, record: { ...record, formatted_code: ficha.formatted_code || formatCode(record.code) }, pageUrl: typeof window === 'undefined' ? '' : `${window.location.origin}${pathname}`, consultedOn: new Date().toISOString(), language });
  const copyCitation = () => { copyText(citation).then((done) => { if (done) setCited(true); }); };
  const downloadMarkdown = () => {
    const text = fichaMarkdown({ record: { ...record, formatted_code: ficha.formatted_code || formatCode(record.code) }, hierarchy: ficha.hierarchy || record.hierarchy || [], provenance, regulations, generatedAt: new Date().toISOString(), language });
    const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown;charset=utf-8' }));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `arancel-mx-${String(record.code || '').replace(/\D/g, '')}.md`;
    anchor.click();
    URL.revokeObjectURL(url);
  };
  const exportSnapshots = () => {
    const blob = new Blob([JSON.stringify({ schema_version: 1, snapshots }, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'arancel-mx-fichas-locales.json';
    anchor.click();
    URL.revokeObjectURL(url);
  };
  const normalizedRecordCode = String(record.code || '').replace(/[.\s-]/g, '');
  const nomState = nomAnnexState(regulations, normalizedRecordCode);
  const parentDuty = parentFraction(record, ficha.hierarchy);
  const duties = parentDuty || record;
  const hasRates = !!parentDuty || record.level === 'fraccion8' || normalizedRecordCode.length === 8;
  const priorPermit = !state.fallback && normalizedRecordCode === AUTOMOTIVE_PRIOR_PERMIT.code
    ? AUTOMOTIVE_PRIOR_PERMIT[language === 'en' ? 'en' : 'es'] : null;
  const ruleEight = !state.fallback && normalizedRecordCode.length >= 8 && normalizedRecordCode.startsWith(RULE_EIGHT.prefix)
    ? RULE_EIGHT[language === 'en' ? 'en' : 'es'] : null;
  const nicoChildren = !state.fallback && record.level === 'fraccion8' && Array.isArray(ficha.children)
    ? ficha.children.filter((child) => child.level === 'nico10' && child.parent_code === record.code)
    : null;
  const publishedNicoCodes = nicoChildren && new Set(nicoChildren.map((child) => child.code.slice(-2)));
  const hasSupportedEstimateCode = /^\d{8}(?:\d{2})?$/.test(normalizedRecordCode);
  const estimateParams = new URLSearchParams({ code: normalizedRecordCode });
  const estimateRelease = state.fallback ? null : datasetTag(record);
  if (estimateRelease) estimateParams.set('release', estimateRelease);
  const formattedCode = ficha.formatted_code || formatCode(record.code);
  const hierarchy = ficha.hierarchy || record.hierarchy || [];
  const visibleHierarchy = hierarchy.filter((entry) => !treeFilter || String(entry.code || '').startsWith(treeFilter.replace(/\D/g, '')) || String(record.code || '').startsWith(treeFilter.replace(/\D/g, '')));
  const levelByLength = { 2: 0, 4: 1, 6: 2, 8: 3, 10: 4 };
  const ancestors = hierarchy.map((entry) => String(entry.code || entry).replace(/\D/g, '')).filter((entryCode) => entryCode && entryCode !== normalizedRecordCode);
  const copyCode = () => { copyText(formattedCode).then((done) => { if (done) setCopied(true); }); };
  return <section data-testid="result-card" className="record-page"><p className="sr-only" role="status" aria-live="polite">{state.fallback ? copy.fallback : copy.ready}</p><nav className="breadcrumb" aria-label={copy.breadcrumb}><ol><li><Link to="/">{copy.home}</Link></li><li><Link to="/app">{copy.explore}</Link></li>{ancestors.map((entryCode) => <li key={entryCode}><Link to={`/app/record/${entryCode}`}>{copy.levels[levelByLength[entryCode.length]]} {formatCode(entryCode)}</Link></li>)}<li aria-current="page">{formattedCode}</li></ol></nav><p className="eyebrow">{state.fallback ? localize(language, 'EJEMPLO DE CONSULTA', 'REFERENCE EXAMPLE') : copy.eyebrow}</p><div className="record-heading"><h1>{formattedCode}</h1><button type="button" className={copied ? 'button is-copied' : 'button'} onClick={copyCode}>{copied ? copy.copied : copy.copyCode}</button><span className="sr-only" aria-live="polite">{copied ? copy.copied : ''}</span></div><p lang={language === 'en' ? 'es-MX' : undefined}>{record.description}</p><nav className="record-jump" aria-label={copy.jumpLabel}><a href="#record-summary">{copy.jumpSummary}</a>{priorPermit && <a href="#record-prior-permit">{priorPermit.title}</a>}<a href="#record-hierarchy">{copy.jumpTree}</a>{nicoChildren && <a href="#record-nico">NICO</a>}<a href="#record-provenance">{copy.jumpProvenance}</a></nav><h2 id="record-summary">{copy.context}</h2>{state.fallback && <p className="example-note">{copy.fallback}</p>}{parentDuty && <p className="field-hint">{localize(language, 'IGI e IGE de la fracción', 'IGI and IGE of tariff fraction')} <Link to={`/app/record/${parentDuty.code}`}>{formatCode(parentDuty.code)}</Link></p>}<div className={`metric-grid record-metrics${hasRates ? '' : ' record-metrics--compact'}`}>{hasRates && <><article className="metric-tile metric-tile--explore"><strong>{localizedRate(duties.igi, language)}</strong><span>IGI</span></article><article className="metric-tile metric-tile--data"><strong>{localizedRate(duties.ige, language)}</strong><span>IGE</span></article></>}<article className="metric-tile metric-tile--learn"><strong>{record.unit_name || '—'}</strong><span>{copy.unit}</span></article>{hasRates && <article data-testid="rate-validity" className="metric-tile metric-tile--trust"><strong>{duties.effective_from ? `${copy.validitySince} ${duties.effective_from}${duties.effective_to ? ` ${copy.validityUntil} ${duties.effective_to}` : ''}` : copy.validityUnknown}</strong><span>{copy.validity}</span></article>}<article className="metric-tile"><strong>{record.dataset_version || '—'}</strong><span>{copy.release}</span></article></div>{hasRates && <p data-testid="general-rate-note" className="field-hint">{copy.generalRateNote} <External href={TRADE_AGREEMENTS_URL}>{copy.agreements}</External></p>}<div className="record-actions">{hasSupportedEstimateCode ? <a data-testid="open-estimate" className="button primary" href={`/trade?${estimateParams}`}>{copy.estimate}</a> : <aside data-testid="estimate-guidance" className="estimate-guidance"><strong>{copy.estimateTitle}</strong><p>{copy.estimateDescription}</p><Link className="button" to={`/app?q=${encodeURIComponent(record.code)}`}>{copy.compatible}</Link></aside>}<div className="record-actions__secondary"><button className="button" onClick={save}>{saved ? copy.saved : copy.save}</button><button data-testid="export-snapshots" className="button" type="button" onClick={exportSnapshots} disabled={!snapshots.length}>{copy.export}</button>{!state.fallback && <><button data-testid="download-ficha-md" className="button" type="button" onClick={downloadMarkdown}>{copy.downloadMd}</button><button data-testid="print-ficha" className="button" type="button" onClick={() => window.print()}>{copy.print}</button></>}{citation && <button data-testid="copy-citation" className="button" type="button" onClick={copyCitation}>{cited ? copy.cited : copy.cite}</button>}<a className="button" href={chapterDataUrl(record.code)} target="_blank" rel="noreferrer">API JSON</a></div></div><ul data-testid="snapshot-list" aria-live="polite" className="snapshot-list">{snapshots.map((snapshot) => <li key={snapshot.code}>{formatCode(snapshot.code)} · {snapshot.dataset_version}</li>)}</ul><section data-testid="hierarchy-card" id="record-hierarchy"><h2>{copy.tree}</h2><label htmlFor="tree-query">{copy.filter}</label><p className="field-hint">{copy.filterHint}</p><div className="inline-form"><input data-testid="search-input" id="tree-query" type="search" value={treeFilter} onChange={(event) => setTreeFilter(event.target.value)} placeholder="p. ej. 8517"/></div><p data-testid="tree-filter-status">{formatCode(treeFilter || record.code)}</p><ol className="hierarchy">{visibleHierarchy.map((entry, depth) => { const entryCode = String(entry.code || entry); const label = entryCode.length === 2 ? 'Capítulo HS2' : entryCode.length === 4 ? 'Partida · familia HS4' : entryCode.length === 6 ? 'Subpartida · HS6' : entryCode.length === 8 ? 'Fracción' : 'NICO'; return <HierarchyItem key={entryCode} label={`${label} · ${formatCode(entryCode)}`} description={entry.description || ''} language={language} depth={depth}/>; })}</ol></section>{siblings.length > 0 && <section data-testid="sibling-fractions" id="record-siblings"><h2>{copy.siblings} {formatCode(normalizedRecordCode.slice(0, 4))}</h2><ul className="sibling-list">{siblings.slice(0, allSiblings ? siblings.length : 12).map((entry) => <li key={entry.code}><Link to={`/app/record/${entry.code}`}><code>{formatCode(entry.code)}</code><span lang={language === 'en' ? 'es-MX' : undefined}>{entry.description}</span><strong>{localizedRate(entry.igi, language)}</strong></Link></li>)}</ul>{siblings.length > 12 && !allSiblings && <p><button type="button" className="button" data-testid="sibling-fractions-more" onClick={() => setAllSiblings(true)}>{copy.siblingsMore} ({siblings.length - 12})</button></p>}</section>}{regulations.requirements.length > 0 && <section data-testid="nom-requirements" id="record-nom"><h2>{copy.nomTitle}</h2><p className="field-hint">{copy.nomNote}</p>{regulations.annex && regulations.annex.status === 'carried_forward' && <p data-testid="nom-carried" className="field-hint">{copy.nomCarried} {regulations.annex.carried_from}.</p>}{[...new Set(regulations.requirements.map((item) => item.numeral))].map((numeral) => <div key={numeral}><h3>{copy.nomNumerals[numeral]}</h3><ul className="nom-list">{regulations.requirements.filter((item) => item.numeral === numeral).map((item, index) => { const source = regulations.sources[item.source_document_id]; return <li key={`${item.nom}-${item.section || ''}-${index}`}><strong>{item.nom}</strong>{item.section && <span className="nom-list__section"> · {copy.nomSection} {item.section}</span>}{item.scope && <p className="nom-list__scope"><em>{copy.nomLimit}:</em> {item.scope}</p>}
          {item.nico?.length > 0 && <ul className="nom-nico-list" aria-label={localize(language, 'NICO citados en el anexo', 'NICO cited in the annex')}>
            {item.nico.map((qualifier) => <li key={`${qualifier.nico}-${qualifier.description}`}>
              <strong>NICO {qualifier.nico}</strong> · <span lang={language === 'en' ? 'es-MX' : undefined}>{qualifier.description}</span>
              {publishedNicoCodes && !publishedNicoCodes.has(qualifier.nico) && <p className="field-hint">{localize(language, 'Citado en el anexo. Sin coincidencia en el catálogo NICO de este corte.', 'Cited in the annex. No matching entry in the NICO catalogue for this release.')}</p>}
            </li>)}
          </ul>}
          {source && <p className="nom-list__source"><External href={source.source_url}>{copy.nomSource}</External> · {copy.nomPage} {item.annex_page}</p>}</li>; })}</ul></div>)}</section>}{nomState === 'not_listed' && <p data-testid="nom-none" className="field-hint">{copy.nomNone}</p>}{nomState === 'not_listed_carried' && <p data-testid="nom-none-carried" className="field-hint">{copy.nomNoneCarried} {regulations.annex.carried_from}.</p>}{nomState === 'unavailable' && <p data-testid="nom-unavailable" className="field-hint">{copy.nomUnavailable}</p>}{nomState === 'unknown' && <p data-testid="nom-unknown" className="field-hint">{copy.nomUnknown}</p>}<NationalNotesSection notes={state.nationalNotes ?? null} code={normalizedRecordCode} language={language} /><ScianSection code={normalizedRecordCode} language={language} />
    {priorPermit && <section id="record-prior-permit" aria-labelledby="record-permit-title">
      <h2 id="record-permit-title">{priorPermit.title}</h2>
      <p>{priorPermit.text}</p>
      <External href={AUTOMOTIVE_PRIOR_PERMIT.url}>{priorPermit.source}</External>
    </section>}
    {ruleEight && <section id="record-rule-eight" data-testid="rule-eight" aria-labelledby="record-rule-eight-title">
      <h2 id="record-rule-eight-title">{ruleEight.title}</h2>
      <p>{ruleEight.text}</p>
      <p><External href={RULE_EIGHT.links.prosec}>{ruleEight.prosec}</External> · <External href={RULE_EIGHT.links.immex}>{ruleEight.immex}</External></p>
    </section>}
    {!state.fallback && hasSupportedEstimateCode && <Suspense fallback={null}>
      <ImmexAnnexSection code={normalizedRecordCode} language={language} />
      <TradeMeasuresSection code={normalizedRecordCode} language={language} />
    </Suspense>}
    {nicoChildren && <section id="record-nico" aria-labelledby="record-nico-title">
      <h2 id="record-nico-title">{localize(language, 'NICO en este corte', 'NICO in this release')}</h2>
      {nicoChildren.length ? <ul className="sibling-list nico-children">
        {nicoChildren.map((child) => <li key={child.code}>
          <Link to={`/app/record/${child.code}`}>
            <code>{formatCode(child.code)}</code>
            <span lang={language === 'en' ? 'es-MX' : undefined}>{child.description}</span>
          </Link>
        </li>)}
      </ul> : <p>{localize(language, 'Este corte no contiene NICO para esta fracción.', 'This release contains no NICO for this tariff fraction.')}</p>}
      <External href={OFFICIAL_LINKS.nico}>{localize(language, 'Consultar NICO en SNICE', 'Check NICO at SNICE')}</External>
    </section>}
    {hasRates && !state.fallback && duties.dataset_version && <LegalHistory key={duties.code + duties.dataset_version} code={duties.code} version={duties.dataset_version} language={language} />}
    <section id="record-provenance">
      <h2>{copy.provenance}</h2>
      {provenance.length ? <ul>{provenance.map((entry, index) => {
        const url = safeUrl(entry.source_url);
        const title = entry.title || entry.source_name || copy.source;
        return <li key={`${entry.source_document_id || index}-${entry.role || ''}`}>
          {url ? <External href={url}>{title}</External> : title}
          {entry.authority && entry.authority !== title && <span> · {entry.authority}</span>}
        </li>;
      })}</ul> : <p>{copy.noProvenance}</p>}
    </section>
    <footer data-testid="print-source" className="print-only"><p>{copy.printSource} {typeof window === 'undefined' ? '' : `${window.location.origin}${pathname}`} · {copy.printRelease} {record.dataset_version || '—'}</p><p>{copy.printNotice}</p></footer></section>;
}

const TREE_LABELS = { hs4: 'Partida · familia HS4', hs6: 'Subpartida · HS6', fraccion8: 'Fracción', nico10: 'NICO' };
const TREE_PARENT_LENGTH = { hs6: 4, fraccion8: 6, nico10: 8 };

// A chapter's data file lists every level; nest it by code prefix (HS4 > HS6 > fraction > NICO).
function buildChapterTree(records) {
  const nodes = new Map();
  records
    .filter((record) => TREE_LABELS[record.level] && record.is_current !== false)
    .sort((a, b) => (a.code < b.code ? -1 : a.code > b.code ? 1 : 0))
    .forEach((record) => nodes.set(record.code, { record, children: [] }));
  const roots = [];
  nodes.forEach((node) => {
    const length = TREE_PARENT_LENGTH[node.record.level];
    const parent = length ? nodes.get(node.record.code.slice(0, length)) : null;
    (parent ? parent.children : roots).push(node);
  });
  return roots;
}

function TreeNode({ node, depth, openNodes, onToggle }) {
  const { record, children } = node;
  const text = `${TREE_LABELS[record.level]} ${formatCode(record.code)} · ${record.description}`;
  const open = openNodes.has(record.code);
  return <li style={{ '--depth': depth }}>
    <div className="tree-row">
      {children.length ? <button type="button" aria-expanded={open} onClick={() => onToggle(record.code)}>{text}</button> : <span>{text}</span>}
      <Link to={`/app/record/${record.code}`} aria-label={`Ver ficha ${formatCode(record.code)}`}>Ver ficha</Link>
    </div>
    {children.length > 0 && open && <ul className="tree">{children.map((child) => <TreeNode key={child.record.code} node={child} depth={depth + 1} openNodes={openNodes} onToggle={onToggle}/>)}</ul>}
  </li>;
}

export function ChaptersPage() {
  const [sections, setSections] = useState(FALLBACK_SECTIONS);
  const [chapters, setChapters] = useState(FALLBACK_CHAPTERS);
  const [openSections, setOpenSections] = useState(new Set());
  const [openChapters, setOpenChapters] = useState(new Set());
  const [query, setQuery] = useState('');
  const [indexState, setIndexState] = useState('loading');
  const [chapterTrees, setChapterTrees] = useState({});
  const [openNodes, setOpenNodes] = useState(new Set());
  const requestedChapters = useRef(new Set());
  useEffect(() => {
    let active = true;
    setIndexState('loading');
    Promise.all([api('/v1/sections'), api('/v1/chapters')])
      .then(([nextSections, nextChapters]) => {
        if (!active) return;
        // Rows are keyed by section and chapter code, so replacing the packaged
        // fallback keeps the controls a person already focused.
        if (nextSections.length) setSections(nextSections.map((section) => ({ ...section, roman: /^sección/i.test(section.roman) ? section.roman : `Sección ${section.roman}` })));
        if (nextChapters.length) setChapters(nextChapters);
        setIndexState('ready');
      })
      .catch(() => {
        if (active) setIndexState('fallback');
      });
    return () => { active = false; };
  }, []);
  // Each chapter's data file is fetched the first time the chapter opens and holds every level of its tree.
  useEffect(() => {
    openChapters.forEach((code) => {
      if (requestedChapters.current.has(code)) return;
      requestedChapters.current.add(code);
      setChapterTrees((current) => ({ ...current, [code]: { status: 'loading' } }));
      fetch(chapterDataUrl(code))
        .then((response) => (response.ok ? response.json() : Promise.reject(new Error('chapter unavailable'))))
        .then((records) => setChapterTrees((current) => ({ ...current, [code]: { status: 'ready', roots: buildChapterTree(records) } })))
        .catch(() => setChapterTrees((current) => ({ ...current, [code]: { status: 'error' } })));
    });
  }, [openChapters]);
  const retryChapter = (code) => {
    requestedChapters.current.delete(code);
    setOpenChapters((current) => new Set(current));
  };
  const toggleNode = (code) => setOpenNodes((current) => { const next = new Set(current); next.has(code) ? next.delete(code) : next.add(code); return next; });
  const filtered = useMemo(() => chapters.filter((chapter) => `${chapter.code} ${chapter.description}`.toLowerCase().includes(query.toLowerCase())), [chapters, query]);
  useEffect(() => {
    if (!query.trim()) return;
    const matchingSections = new Set(sections.filter((section) => filtered.some((chapter) => Number(chapter.code) >= section.chapter_from && Number(chapter.code) <= section.chapter_to)).map((section) => section.roman));
    setOpenSections(matchingSections);
    setOpenChapters(new Set(filtered.slice(0, 8).map((chapter) => chapter.code)));
  }, [filtered, query, sections]);
  const toggle = (setter, key) => setter((current) => { const next = new Set(current); next.has(key) ? next.delete(key) : next.add(key); return next; });
  return <><PageHero page={EDITORIAL_PAGES['/chapters']}><Link className="button" to="/changes">Ver evidencia de fracciones</Link></PageHero><section className="workspace"><label htmlFor="chapter-query">Buscar capítulo, código o descripción</label><input id="chapter-query" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Buscar capítulo, código o descripción"/><p className="status" role="status">{query.trim() ? `${filtered.length} capítulos coinciden y se expandieron mientras escribes.` : indexState === 'loading' ? 'Cargando el índice verificado de capítulos…' : indexState === 'fallback' ? 'Índice verificado no disponible. Se muestra la navegación incluida en el paquete.' : 'Índice verificado de capítulos cargado.'}</p><div className="accordion">{sections.map((section) => { const isOpen = openSections.has(section.roman); const rows = filtered.filter((chapter) => Number(chapter.code) >= section.chapter_from && Number(chapter.code) <= section.chapter_to); return <article key={section.roman}><button aria-expanded={isOpen} onClick={() => toggle(setOpenSections, section.roman)}><span>{section.roman} · {section.name}</span><span><span>{section.chapter_from === section.chapter_to ? section.chapter_from : `${section.chapter_from}–${section.chapter_to}`}</span><span>{rows.length} {rows.length === 1 ? 'visible' : 'visibles'}</span></span></button>{isOpen && <div className="accordion-panel">{rows.length ? rows.map((chapter) => { const isChapterOpen = openChapters.has(chapter.code); const treeState = chapterTrees[chapter.code]; return <article key={chapter.code}><button aria-expanded={isChapterOpen} onClick={() => toggle(setOpenChapters, chapter.code)}>Capítulo {chapter.code} · {chapter.description}</button>{isChapterOpen && <div className="accordion-panel">{!treeState || treeState.status === 'loading' ? <p className="status" role="status">Cargando las partidas del capítulo {chapter.code}…</p> : treeState.status === 'error' ? <><p className="status" role="status">No se pudo cargar el detalle del capítulo {chapter.code}.</p>{(chapter.families || []).map((family) => <Link key={family.code} to={`/app?q=${encodeURIComponent(family.code)}`}>Partida · familia HS4 {family.code} · {family.description}</Link>)}<button type="button" onClick={() => retryChapter(chapter.code)}>Reintentar</button></> : <ul className="tree">{treeState.roots.map((node) => <TreeNode key={node.record.code} node={node} depth={0} openNodes={openNodes} onToggle={toggleNode}/>)}</ul>}</div>}</article>; }) : <p>Ningún capítulo verificado coincide con este filtro.</p>}</div>}</article>; })}</div></section></>;
}

const DofChangesPage = lazy(() => import('./dof-changes-page.jsx'));

export function ChangesPage() {
  const { language } = useLocale();
  return <Suspense fallback={<p className="status" role="status">{localize(language, 'Cargando los cambios publicados en el DOF…', 'Loading the changes published in the DOF…')}</p>}><DofChangesPage /></Suspense>;
}
export function MoaPage() { return <><PageHero page={EDITORIAL_PAGES['/moa']}><div className="hero-actions"><External href={OFFICIAL_LINKS.anamMoa}>Abrir Manual de ANAM</External><External href={OFFICIAL_LINKS.anamMoaPdf}>Ver documento enlazado por ANAM</External><External href={OFFICIAL_LINKS.anamMoaNotice}>Leer aviso oficial</External></div></PageHero><section className="card-grid">{MOA_GROUPS.map(([number, title, description, href]) => <article key={number}><span>{number}</span><h2>{title}</h2><p>{description}</p><External href={href}>Abrir fuente oficial</External></article>)}</section><section className="source-strip" aria-labelledby="moa-law-heading"><h2 id="moa-law-heading">Artículos de la Ley Aduanera</h2><p>Estos artículos enmarcan el despacho que describe el manual. El resumen orienta la lectura; el texto vigente es el de la Cámara de Diputados (última reforma revisada: DOF 19-11-2025, consultada el <time dateTime={LAW_ARTICLES_CHECKED}>21 de diciembre de 2026</time>).</p><ul className="moa-law-articles">{MOA_LAW_ARTICLES.map(([article, title, summary]) => <li key={article}><strong>Artículo {article}. {title}.</strong> {summary} <External href={OFFICIAL_LINKS.law}>{`Leer el artículo ${article}`}</External></li>)}</ul><p>Los pedimentos, sus anexos y la información del valor se transmiten por los sistemas que señala el SAT; la Ventanilla Digital Mexicana de Comercio Exterior (VUCEM) es la plataforma oficial de trámites de comercio exterior. <External href={OFFICIAL_LINKS.vucem}>Abrir VUCEM</External></p><p>Para una preferencia arancelaria, el texto de cada tratado y sus reglas de origen se consultan en el Sistema Nacional de Información de Comercio Exterior; la tasa preferencial de una fracción se confirma en el tratado y en el decreto que la aplica, no en este sitio. <External href={OFFICIAL_LINKS.sniceTreaties}>Tratados de comercio exterior en SNICE</External></p></section><section className="source-strip"><h2>Marco jurídico y versión</h2><External href={OFFICIAL_LINKS.law}>Ley Aduanera</External><External href={OFFICIAL_LINKS.anamNormativity}>Normatividad ANAM</External></section></>;
}

function ImmexGuide() {
  const decree = 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/DECRETO-IMMEX-BIBLIOTECA_20250925-20250925.08.2025%29.pdf';
  const presentation = 'https://www.miuraops.com/wp-content/uploads/2026/12/IMMEX-4.0-Secretaria-de-Economia-dic-2026.pdf';
  const dofHistory = 'https://www.snice.gob.mx/cs/avi/snice/historicos.dof.html';
  return <section id="immex" className="source-strip" aria-labelledby="immex-heading">
    <h2 id="immex-heading">IMMEX e IMMEX 4.0</h2>
    <p>IMMEX permite a empresas autorizadas importar temporalmente mercancías para manufactura o servicios de exportación. La Secretaría de Economía presentó en diciembre de 2026 una propuesta, IMMEX 4.0, para modernizar los programas de fomento. Fuentes revisadas el <time dateTime="2026-12-20">20 de diciembre de 2026</time>.</p>

    <h3>Programa IMMEX vigente</h3>
    <ul>
      <li>Revisa la modalidad, las actividades y domicilios autorizados, y los plazos de permanencia y retorno. El artículo 11 del Decreto prevé 15 días hábiles para resolver una solicitud de programa y 10 para los demás trámites relacionados. <External href={decree}>Decreto IMMEX en SNICE</External></li>
      <li>Consulta las mercancías excluidas del Anexo I y los requisitos para mercancías sensibles del Anexo II. En agosto de 2025 se añadieron fracciones de calzado al Anexo I. Confirma la fracción y la descripción exactas. <External href="https://sidof.segob.gob.mx/notas/docFuente/5766797">Reforma del Anexo I en el DOF</External></li>
      <li>Revisa el reporte anual y el control de inventarios del Anexo 24 de las RGCE. Si aplica a la empresa, revisa también sus obligaciones de certificación IVA e IEPS o garantías y el control de créditos y garantías. <External href="https://www.snice.gob.mx/cs/avi/snice/programasdefom.immex.html">Reporte anual y trámites en SNICE</External> · <External href="https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/normatividad_rmf_rgce2026.html">RGCE y anexos en el SAT</External></li>
    </ul>

    <h3>Ventanilla y expediente publicados en el DOF</h3>
    <p>El decreto del 4 de mayo de 2026 habilitó la Ventanilla Única de Trámites de Comercio Exterior y creó el Expediente Único de Comercio Exterior. Consulta la disponibilidad y los requisitos de cada trámite en la plataforma oficial. <External href="https://sidof.segob.gob.mx/notas/docFuente/5786598">Decreto de la Ventanilla Única</External> · <External href="https://www.ventanillaunica.gob.mx/vucem/index.html">Abrir VUCEM</External></p>

    <h3>Medidas anunciadas de IMMEX 4.0</h3>
    <p className="disclaimer" data-testid="immex40-status"><strong>Es una propuesta, no una norma vigente.</strong> Al <time dateTime="2026-12-15">15 de diciembre de 2026</time>, el histórico de publicaciones en el DOF de SNICE no registra ningún instrumento de IMMEX 4.0 ni de la Regla 8.ª. La última modificación del Acuerdo de reglas y criterios de comercio exterior de la Secretaría de Economía es del 24 de noviembre de 2026. Algunas presentaciones sectoriales citan un cambio del 3 de diciembre, pero ese cambio no aparece publicado. <External href={dofHistory}>Histórico del DOF en SNICE</External></p>
    <ul>
      <li>Evaluaciones periódicas de riesgo con tres niveles propuestos: Sobresaliente, Competente y En desarrollo. Las fuentes no coinciden en la frecuencia de la evaluación: la presentación habla de una evaluación semestral y otros resúmenes de una trimestral. La regla que se publique lo definirá.</li>
      <li>Ampliación de actividades productivas mediante los anexos 3.2.2 y 3.2.20; los resúmenes hablan de unas 30 actividades o sectores adicionales. También se proponen la trazabilidad de la fracción original en la Regla 8.ª y la actualización de PROSEC. Las fechas de la presentación son metas sujetas a publicación.</li>
      <li>Plazos de la Regla 8.ª: los resúmenes difieren en el plazo para la autorización temporal (13 o 15 días) y coinciden en 15 días para la definitiva. Ninguno está publicado. arancel-mx no fija ninguno de estos plazos hasta que la norma aparezca en el DOF.</li>
    </ul>
    <p><External href={presentation}>Presentación de la Secretaría de Economía (copia en Miura)</External></p>
    <p>La ficha arancelaria muestra la fracción, el NICO y las tasas generales. Para una operación IMMEX, coteja esos datos con el programa autorizado, el régimen, el origen y las reglas aplicables. <Link to="/app">Consultar fracción y NICO</Link></p>
    <p>Fichas con evidencia de los anexos. <Link to="/app/record/64011001">Calzado de protección</Link> · <Link to="/app/record/17011205">Azúcar de remolacha</Link> · <Link to="/app/record/71129102">Desechos de oro</Link></p>
  </section>;
}

export function WikiPage() {
  const { hash } = useLocation();
  useEffect(() => {
    if (hash === '#immex') document.getElementById('immex')?.scrollIntoView();
  }, [hash]);

  return <>
    <PageHero page={EDITORIAL_PAGES['/wiki']}>
      <div className="hero-actions">
        <a href="#immex">Consultar IMMEX e IMMEX 4.0</a>
        <External href={OFFICIAL_LINKS.anamNormativity}>Abrir normatividad ANAM</External>
        <External href={OFFICIAL_LINKS.anamGlossary}>Abrir glosario ANAM</External>
      </div>
    </PageHero>
    <ImmexGuide />
    <section className="card-grid">
      {WIKI_REFERENCES.map(([category, title, description, href]) => <article key={title}>
        <span>{category}</span><h2>{title}</h2><p>{description}</p><External href={href}>Abrir fuente</External>
      </article>)}
    </section>
    <aside className="example-note"><h2>Cómo usar esta wiki</h2><p>Lee la fuente primaria completa y verifica su vigencia antes de usarla como contexto.</p><Link to="/glossary">Explorar glosario</Link></aside>
  </>;
}

export function TradeContextPage() {
  const { language } = useLocale();
  const t = (spanish, english) => localize(language, spanish, english);
  const page = editorialPage('/trade-context', language);
  const pathways = [
    [t('Entender lo básico', 'Learn the basics'), t('Importación, exportación, balanza y cómo se mide el comercio de mercancías.', 'Imports, exports, balance, and how merchandise trade is measured.'), '/learn', t('Empezar a aprender', 'Start learning')],
    [t('Investigar una mercancía', 'Research a product'), t('Busca en la LIGIE/NICO y revisa jerarquía, tasas publicadas y evidencia de la release.', 'Search LIGIE/NICO and inspect hierarchy, published rates, and release evidence.'), '/app', t('Abrir explorador', 'Open explorer')],
    [t('Preparar una operación', 'Prepare an operation'), t('Explora preguntas de importación, exportación, origen, documentos y regulaciones.', 'Explore import, export, origin, document, and regulatory questions.'), '/trade', t('Abrir mesa', 'Open trade desk')],
    [t('Leer las reglas', 'Read the rules'), t('Encuentra el marco legal y las fuentes oficiales por tema y autoridad.', 'Find the legal framework and official sources by topic and authority.'), '/wiki', t('Ver normatividad', 'Browse regulations')],
    [t('Explorar cifras', 'Explore figures'), t('Separa los datos de la tarifa de las estadísticas de flujos comerciales.', 'Keep tariff data separate from trade-flow statistics.'), '/trade-analytics', t('Analizar comercio', 'Analyze trade')],
    [t('Seguir cambios', 'Track changes'), t('Consulta los decretos publicados en el Diario Oficial de la Federación.', 'Follow decrees published in the Official Gazette.'), '/changes', t('Ver cambios del DOF', 'View DOF changes')],
  ];
  const steps = [
    [t('01 · Describe', '01 · Describe'), t('Qué es, de qué está hecho y cómo se usa el producto.', 'What the product is, what it is made of, and how it is used.')],
    [t('02 · Clasifica', '02 · Classify'), t('Investiga la fracción en la TIGIE con reglas y notas; valida la decisión con evidencia.', 'Research the tariff fraction using the TIGIE rules and notes; validate the decision with evidence.')],
    [t('03 · Verifica medidas', '03 · Check measures'), t('Consulta aranceles, permisos, cupos, NOM y demás requisitos vigentes en fuentes oficiales.', 'Check current tariffs, permits, quotas, NOMs, and other requirements in official sources.')],
    [t('04 · Revisa origen y acuerdo', '04 · Review origin and agreement'), t('Una preferencia depende del tratado aplicable y de cumplir su regla de origen.', 'A preference depends on the applicable agreement and meeting its rule of origin.')],
    [t('05 · Planea operación y despacho', '05 · Plan the operation and clearance'), t('Revisa contribuciones, documentos, régimen, transporte y trámite con la autoridad competente.', 'Review taxes, documents, customs regime, transport, and procedures with the competent authority.')],
    [t('06 · Analiza resultados', '06 · Analyze outcomes'), t('Usa estadísticas agregadas para entender tendencias; no las confundas con el costo o requisito de una operación individual.', 'Use aggregate statistics to understand trends; do not treat them as the cost or requirements of an individual operation.')],
  ];
  const sources = [
    [t('INEGI · BCMM', 'INEGI · BCMM'), t('Balanza Comercial de Mercancías: exportaciones, importaciones, saldo y metodología.', 'Merchandise Trade Balance: exports, imports, balance, and methodology.'), 'https://www.inegi.org.mx/programas/comext/default.html'],
    [t('INEGI · API de Indicadores', 'INEGI · Indicators API'), t('Series y metadatos para integrar indicadores; requiere token de desarrollador.', 'Series and metadata for indicators; requires a developer token.'), 'https://www.inegi.org.mx/servicios/api_indicadores.html'],
    [t('SNICE · Secretaría de Economía', 'SNICE · Ministry of Economy'), t('TIGIE/LIGIE, NICO, tratados, medidas no arancelarias, estadísticas y programas de fomento.', 'TIGIE/LIGIE, NICO, agreements, non-tariff measures, statistics, and support programs.'), 'https://www.snice.gob.mx/cs/avi/snice/home.html'],
    [t('DOF', 'DOF'), t('Publicación oficial de leyes, decretos, acuerdos y modificaciones.', 'Official publication of laws, decrees, agreements, and amendments.'), 'https://www.dof.gob.mx/'],
    [t('SAT · RGCE y trámites', 'SAT · General rules and procedures'), t('Reglas Generales de Comercio Exterior y obligaciones fiscales/aduaneras.', 'General Foreign Trade Rules and tax/customs obligations.'), 'https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/'],
    [t('ANAM · Operación aduanera', 'ANAM · Customs operations'), t('Manual de Operación Aduanera y orientación para el despacho.', 'Customs Operation Manual and clearance guidance.'), 'https://www.anam.gob.mx/manual-de-operacion-aduanera-moa/'],
    [t('VUCEM', 'VUCEM'), t('Ventanilla Digital para trámites de comercio exterior.', 'Digital window for foreign-trade procedures.'), 'https://www.ventanillaunica.gob.mx/vucem/index.html'],
    [t('Secretaría de Economía · acuerdos', 'Ministry of Economy · agreements'), t('Tratados y acuerdos comerciales de México.', 'Mexico’s trade agreements.'), TRADE_AGREEMENTS_URL],
  ];
  return <>
    <PageHero page={page}>
      <div className="hero-actions">
        <External href="https://www.inegi.org.mx/programas/comext/default.html">{t('Abrir BCMM de INEGI', 'Open INEGI’s BCMM')}</External>
        <Link className="button" to="/maps">{t('Ver los mapas del comercio', 'See the trade maps')}</Link>
        <Link className="button" to="/learn">{t('Seguir una ruta de aprendizaje', 'Follow a learning path')}</Link>
      </div>
    </PageHero>
    <section className="data-section" aria-labelledby="trade-pathways-title">
      <h2 id="trade-pathways-title">{t('¿Qué quieres hacer?', 'What do you want to do?')}</h2>
      <div className="card-grid">{pathways.map(([title, description, href, action]) => <article key={href}><h3>{title}</h3><p>{description}</p><Link to={href}>{action} <span aria-hidden="true">→</span></Link></article>)}</div>
    </section>
    <section className="data-section" aria-labelledby="trade-flow-title">
      <h2 id="trade-flow-title">{t('Una operación, paso a paso', 'A trade operation, step by step')}</h2>
      <p>{t('El hub conecta cada pregunta con la herramienta y la fuente que pueden responderla. La secuencia orienta la investigación; no reemplaza la determinación de la autoridad.', 'The hub connects each question to the tool and source that can answer it. This sequence guides research; it does not replace an authority’s determination.')}</p>
      <ol className="result-list">{steps.map(([title, description]) => <li key={title}><strong>{title}</strong><p>{description}</p></li>)}</ol>
    </section>
    <section className="data-section" aria-labelledby="trade-sources-title">
      <h2 id="trade-sources-title">{t('Fuentes oficiales para profundizar', 'Official sources to explore')}</h2>
      <p>{t('Cada fuente tiene un papel distinto. Consulta el documento o servicio original y verifica su fecha y ámbito antes de aplicarlo.', 'Each source has a different role. Check the original document or service and verify its date and scope before applying it.')}</p>
      <div className="card-grid">{sources.map(([title, description, href]) => <article key={href}><h3>{title}</h3><p>{description}</p><External href={href}>{t('Consultar fuente oficial', 'Open official source')}</External></article>)}</div>
    </section>
    <Suspense fallback={<p className="status" role="status">{t('Cargando estadísticas de INEGI…', 'Loading INEGI statistics…')}</p>}>
      <TradeBalance />
      <TradeStructure />
      <StateExports />
    </Suspense>
    <aside className="example-note">
      <h2>{t('Qué muestran estas cifras', 'What these figures show')}</h2>
      <p>{t('La balanza de INEGI resume flujos agregados de mercancías. No identifica el arancel de una operación, no sustituye una consulta por fracción y no demuestra que una preferencia comercial aplique a un producto.', 'INEGI’s balance summarizes aggregate merchandise flows. It does not identify the tariff for a transaction, replace a tariff-fraction lookup, or establish that a trade preference applies to a product.')}</p>
      <p>{t('Esta sección ya consulta las series mensuales de la API de Indicadores del INEGI y conserva una copia pública si el servicio en vivo no responde. Revisa la fecha, unidad y condición de las cifras junto con la fuente.', 'This section already queries monthly series from INEGI’s Indicators API and keeps a public snapshot if the live service is unavailable. Read the date, unit, and figure status together with the source.')}</p>
      <External href="https://www.inegi.org.mx/servicios/api_indicadores.html">{t('Cómo funciona la API de INEGI', 'How INEGI’s API works')}</External>
    </aside>
  </>;
}
export function DocumentationPage() {
  const { language } = useLocale();
  const t = (spanish, english) => localize(language, spanish, english);
  const [query, setQuery] = useState('');
  const needle = query.trim().toLocaleLowerCase(language === 'en' ? 'en' : 'es');
  const pick = ([spanish, english]) => localize(language, spanish, english);
  const links = DOCUMENTATION_LINKS.filter((doc) => !needle || [doc.title, doc.audience, doc.summary].flatMap((pair) => pair).concat(doc.path).some((text) => text.toLocaleLowerCase().includes(needle)));
  return <><PageHero page={editorialPage('/documentation', language)}><External href={OFFICIAL_LINKS.pypi}>{t('Instalar desde PyPI', 'Install from PyPI')}</External></PageHero><section className="workspace"><label htmlFor="docs-query">{t('Buscar en la documentación', 'Search documentation')}</label><input id="docs-query" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t('Título, público o tema (p. ej. Parquet, NICO)', 'Title, audience or topic (e.g. Parquet, NICO)')}/><p className="sr-only" role="status">{links.length} {t('documentos', 'documents')}</p>{links.length ? <section className="card-grid">{links.map((doc) => <article key={doc.path} data-doc={doc.path}><h2>{pick(doc.title)}</h2><p><strong>{t('Para', 'For')}:</strong> {pick(doc.audience)}</p><p>{pick(doc.summary)}</p>{doc.example && <pre><code>{doc.example}</code></pre>}<p><External href={`${REPOSITORY}/blob/main/${doc.path}`}>{t('Abrir documento', 'Open document')}</External> · <External href={`${REPOSITORY}/commits/main/${doc.path}`}>{t('Historial de cambios', 'Change history')}</External></p></article>)}</section> : <aside className="empty-state" role="status"><h2>{t('Ninguna documentación coincide con', 'No documentation matches')} “{query}”.</h2><button className="button" type="button" onClick={() => setQuery('')}>{t('Borrar búsqueda', 'Clear search')}</button></aside>}<p><Link to="/">{t('Volver al inicio', 'Back to home')}</Link> · <External href={`${REPOSITORY}/blob/main/docs/README.md`}>{t('Índice completo de la documentación', 'Full documentation index')}</External></p></section></>;
}

export function TrustPage() {
  const release = usePublicRelease();
  const { language } = useLocale();
  const t = (spanish, english) => localize(language, spanish, english);
  const steps = [['01', t('Fuentes registradas', 'Registered sources'), t('Cada fuente tiene un rol declarado y una procedencia registrada.', 'Each source has a declared role and recorded provenance.')], ['02', t('Conciliación de evidencia', 'Evidence reconciliation'), t('Los datos publicados se comparan con su evidencia.', 'Published data is compared against its evidence.')], ['03', t('Build que falla cerrado', 'Fail-closed build'), t('Si falta evidencia requerida, la release se detiene.', 'When required evidence is incomplete, the release stops.')], ['04', t('Verificación independiente', 'Independent verification'), t('Los artefactos exponen manifests, checksums e identidades de release.', 'Artifacts expose manifests, checksums and release identities.')]];
  return <><PageHero page={editorialPage('/trust', language)}><External href={`${REPOSITORY}/blob/main/docs/production-certification.md`}>{t('Leer la guía de verificación', 'Read verification guide')}</External></PageHero>
    <section className="legal-history" aria-labelledby="audit-heading">
      <h2 id="audit-heading">{t('Estado de los datos', 'Data status')}</h2>
      <p role="status">{release?.dataset_version || '—'} · {verifiedRelease(release) ? t('Corte verificado', 'Verified release') : t('Verificación pendiente', 'Verification pending')}</p>
      <dl className="home-stats">
        <div><dt>{t('Fracciones', 'Tariff items')}</dt><dd>{countLabel(release, 'fraccion8')}</dd></div>
        <div><dt>NICO</dt><dd>{countLabel(release, 'nico10')}</dd></div>
        <div><dt>{t('Certificación jurídica', 'Legal certification')}</dt><dd data-testid="legal-certification">{release?.legal_certification?.status === 'certified' ? t('Certificada', 'Certified') : t('No certificada', 'Not certified')}</dd></div>
        <div><dt>{t('Anexo 2.4.1', 'Annex 2.4.1')}</dt><dd>{release?.nom_status === 'available' ? t('Disponible', 'Available') : release?.nom_status === 'carried_forward' ? t('Anterior', 'Previous') : '—'}</dd></div>
      </dl>
      <p>{t('“Verificado” significa integridad técnica (manifiesto, SHA-256 y estructura), no una certificación jurídica: ninguna release ha sido revisada jurídicamente como completa o vigente. La publicación con autoridad es el DOF.', '“Verified” means technical integrity (manifest, SHA-256 and structure), not a legal certification: no release has been legally reviewed as complete or in force. The DOF is the authoritative publication.')}</p>
      <p>{t('La verificación corresponde al corte publicado. Consulta las corridas para conocer fallos o cambios en revisión.', 'Verification applies to the published release. Check the runs for failures and changes under review.')}</p>
      <p><External href={`${REPOSITORY}/actions/workflows/source-monitor.yml`}>{t('Monitor de fuentes', 'Source monitor')}</External> · <External href={`${REPOSITORY}/actions/workflows/official-data-pipeline.yml`}>{t('Publicaciones', 'Publication runs')}</External> · <External href={`${REPOSITORY}/issues?q=is%3Aopen+label%3Adof-candidate`}>{t('Revisión del DOF', 'DOF review')}</External></p>
    </section>
    <AutomationStatus language={language} />
    <section className="card-grid">{steps.map(([number, title, description]) => <article key={number}><span>{number}</span><h2>{title}</h2><p>{description}</p></article>)}</section><External href={OFFICIAL_LINKS.releases}>{t('Consultar releases públicas', 'Inspect public releases')}</External></>;
}

export function RecordsPage() {
  const { language } = useLocale();
  const t = (spanish, english) => localize(language, spanish, english);
  const [code, setCode] = useState('');
  const [records, setRecords] = useState(() => { try { return JSON.parse(localStorage.getItem(RECORDS_KEY) || '[]'); } catch { return []; } });
  const [status, setStatus] = useState('');
  const check = async (event) => { event.preventDefault(); const clean = code.replace(/\D/g, ''); if (!clean) return setStatus(t('Ingresa una fracción, NICO o código verificado.', 'Enter a verified fraction, NICO, or code.')); try { const record = await api(`/v1/lookup/${clean}`); const next = [{ ...record, savedAt: new Date().toISOString() }, ...records.filter((item) => item.code !== record.code)].slice(0, 50); localStorage.setItem(RECORDS_KEY, JSON.stringify(next)); setRecords(next); setStatus(`${t('Se preparó', 'Prepared')} ${record.code} ${t('para investigación local.', 'for local research.')}`); } catch { setStatus(t('Registro no disponible. Revisa el código verificado e inténtalo de nuevo.', 'Record unavailable. Check the verified code and try again.')); } };
  return <><PageHero page={editorialPage('/records', language)} /><section className="metric-grid"><article><strong>{records.length}</strong><span>{t('Guardados', 'Saved')}</span></article><article><strong>{records.length}</strong><span>{t('Listos para consultar', 'Ready to inspect')}</span></article><article><strong>{t('Solo local', 'Local only')}</strong><span>{t('No se comparte', 'Not shared')}</span></article></section><section className="workspace"><form onSubmit={check}><label htmlFor="record-query">{t('Código arancelario verificado', 'Verified tariff code')}</label><div className="inline-form"><input id="record-query" value={code} onChange={(event) => setCode(event.target.value)} placeholder={t('Fracción, NICO o código verificado', 'Fraction, NICO, or verified code')}/><button className="button primary">{t('Comprobar registro verificado', 'Check verified record')}</button></div></form><p role="status" aria-live="polite">{status}</p>{records.length ? <section className="result-list">{records.map((record) => <article key={record.code}><div><h2>{record.code}</h2><p>{record.description}</p></div><Link className="button" to={`/app/record/${record.code}`}>{t('Consultar', 'Inspect')}</Link></article>)}</section> : <aside className="empty-state"><h2>{t('Aún no hay registros locales', 'No local records yet')}</h2><p>{t('Comprueba un código verificado para preparar tu investigación local.', 'Check a verified code to prepare local research.')}</p></aside>}</section></>;
}
export function TradeDeskPage() { return <section className="empty-state"><h1>Mesa de comercio exterior</h1><p>Esta ruta conserva una superficie independiente con simulación orientativa, T-MEC, RRNA y trazabilidad local.</p><a className="button primary" href="/trade">Abrir mesa</a></section>; }

// Secondary entry points (kept as routes for old links); each one points at the real pages.
// Their copy lives in marketing-copy.js so the static build can read it too.
function MarketingPage({ path }) {
  const { language } = useLocale();
  const t = (spanish, english) => localize(language, spanish, english);
  const page = MARKETING_COPY[path];
  const [href, actionEs, actionEn] = page.action;
  const disclaimer = t('Consulta la release, el repositorio y la documentación antes de basar una integración en estos materiales.', 'Check the release, the repository and the documentation before basing an integration on these materials.');
  return <><PageHero page={{ eyebrow: t(...page.eyebrow), title: t(...page.title), description: t(...page.description), disclaimer }}><Link className="button primary" to={href}>{t(actionEs, actionEn)}</Link></PageHero><section className="card-grid"><article><h2>{t('Evidencia del release', 'Release evidence')}</h2><p>{t('Inspecciona artefactos versionados, manifest y checksums.', 'Inspect versioned artifacts, the manifest and checksums.')}</p><External href={OFFICIAL_LINKS.releases}>{t('Abrir releases', 'Open releases')}</External></article><article><h2>{t('Contrato de fuentes', 'Source contract')}</h2><p>{t('Revisa los límites de la API pública y de los datos verificados.', 'Review the limits of the public API and of the verified data.')}</p><Link to="/documentation">{t('Leer la documentación', 'Read documentation')}</Link></article><article><h2>{t('Participación abierta', 'Open participation')}</h2><p>{t('El trabajo se organiza en el repositorio público y sus discusiones.', 'The work is organised in the public repository and its discussions.')}</p><External href={OFFICIAL_LINKS.github}>{t('Abrir GitHub', 'Open GitHub')}</External></article></section></>;
}

export const PAGE_COMPONENTS = {
  '/': HomePage,
  '/app': ExplorerPage,
  '/app/record/:code': RecordPage,
  '/chapters': ChaptersPage,
  '/changes': ChangesPage,
  '/moa': MoaPage,
  '/moa-guide': MoaPage,
  '/wiki': WikiPage,
  '/trade-context': TradeContextPage,
  '/documentation': DocumentationPage,
  '/trust': TrustPage,
  '/records': RecordsPage,
  '/trade': TradeDeskPage,
  '/features': () => <MarketingPage path="/features" />,
  '/releases': () => <MarketingPage path="/releases" />,
  '/community': () => <MarketingPage path="/community" />,
};
