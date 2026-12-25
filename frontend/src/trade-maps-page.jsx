import { Suspense, use, useEffect, useId, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { useLocale } from './locale.jsx';
import { createStaticApi } from './static-api.js';
import { loadTradeMapsGeometry } from './trade-maps-data.js';
import {
  change, countryName, divergingClass, flowArc, flowWidth, formatMoney, formatShare, magnitudeClass, magnitudeLegend,
  measureValue, mexicoFlows, niceQuantileThresholds, PARTNER_THRESHOLDS, partnerFlows, partnerRank, rankPartners,
  stateSummary, toCsv, trendPoints, WORLD_THRESHOLDS,
} from './trade-maps.js';

// Official chapter names come from the current tariff release, so a chapter here reads exactly as in the explorer.
const dataClient = createStaticApi({ base: '/data/v1' });
// App.jsx downloads the JSON alongside this module. The figures arrive before the page renders (setTradeMapsFigures);
// the geometry may arrive later, so anything that draws a map reads it through useGeometry().
let stateGeometry, statesData, worldData, worldGeometry, partnersByIso3, economiesByIso3, stateShapes, centroid, LAST_YEAR, PERIOD_KEYS;
let iso2ByIso3 = new Map();

function useChapterNames() {
  const [names, setNames] = useState(new Map());
  useEffect(() => {
    let alive = true;
    dataClient.request('/v1/chapters').then((rows) => {
      if (alive && Array.isArray(rows)) setNames(new Map(rows.map((row) => [row.code, row.description])));
    }).catch(() => {});
    return () => { alive = false; };
  }, []);
  return names;
}

export function setTradeMapsFigures(figures) {
  worldData = figures;
  partnersByIso3 = new Map(worldData.partners.map((partner) => [partner.iso3, partner]));
  economiesByIso3 = new Map(worldData.world.economies.map((economy) => [economy.iso3, economy]));
  LAST_YEAR = worldData.years.length - 1;
  PERIOD_KEYS = [...worldData.years.map(String), 'ytd'];
}

// Suspends until the geometry is in; sets the lookups derived from it once.
function useGeometry() {
  const geometry = use(loadTradeMapsGeometry());
  if (worldGeometry !== geometry.worldGeometry) {
    ({ stateGeometry, statesData, worldGeometry } = geometry);
    iso2ByIso3 = new Map([...worldGeometry.countries, ...worldGeometry.points].filter((item) => item.iso3).map((item) => [item.iso3, item.iso2]));
    stateShapes = new Map(stateGeometry.states.map((shape) => [shape.cve_ent, shape]));
  centroid = new Map([...worldGeometry.countries.filter((item) => item.iso3).map((item) => [item.iso3, item.c]), ...worldGeometry.points.map((item) => [item.iso3, item.c])]);
  }
}

// A country's display name needs its ISO-2 code from the geometry; until then it reads the source name.
function GeoName({ iso3, language, children }) {
  useGeometry();
  return children(name(iso3, language));
}

function WithGeometry({ children }) {
  useGeometry();
  return children;
}
const MEXICO = 'MEX';

// Every control lives in the query string, so a copied link reopens the same view (as Our World in Data's charts do).
// Unknown values fall back to the default, and the default itself is left out of the URL to keep links short.
function useParam(key, fallback, allowed) {
  const [params, setParams] = useSearchParams();
  const raw = params.get(key);
  const value = raw !== null && allowed.includes(raw) ? raw : fallback;
  // `clear` drops other keys in the same update; two separate updates in one event could overwrite each other.
  const set = (next, clear = []) => setParams((current) => {
    const copy = new URLSearchParams(current);
    if (next === fallback) copy.delete(key); else copy.set(key, next);
    for (const other of clear) copy.delete(other);
    return copy;
  }, { replace: true, flushSync: true }); // flushSync: a controlled checkbox or select must not flash its old value
  return [value, set];
}
const FEDERAL_MEASURES = ['etef', 'etef_yoy', 'customs_exports', 'customs_imports', 'customs_balance'];
const WORLD_REGIONS = ['world', 'north_america', 'latin_america', 'europe', 'asia_pacific'];
const VIEW_KEYS = ['sel', 'capa', 'lente', 'medida', 'periodo', 'medida_mundial', 'region', 'flujos'];

function useT() {
  const { language } = useLocale();
  return { language, t: (spanish, english) => (language === 'en' ? english : spanish) };
}

const name = (iso3, language) => countryName(iso2ByIso3.get(iso3), partnersByIso3.get(iso3)?.name ?? economiesByIso3.get(iso3)?.name ?? iso3, language);

// A floating label that follows the pointer over a map; the same text is in each shape's accessible name.
function useTooltip() {
  const [tip, setTip] = useState(null);
  const box = useRef(null);
  const show = (event, text) => {
    const rect = box.current?.getBoundingClientRect();
    if (!rect) return;
    setTip({ text, x: event.clientX - rect.left, y: event.clientY - rect.top, flip: event.clientX - rect.left > rect.width * 0.62 });
  };
  const node = tip && <div className={`map-tooltip${tip.flip ? ' is-flipped' : ''}`} style={{ left: tip.x, top: tip.y }} role="presentation">{tip.text}</div>;
  return { box, show, hide: () => setTip(null), node };
}

function Segmented({ label, options, value, onChange }) {
  return <div className="state-modes" role="group" aria-label={label}>
    {options.map(([key, text]) => <button key={key} type="button" className="state-modes__button" aria-pressed={value === key} onClick={() => onChange(key)}>{text}</button>)}
  </div>;
}

// "Download the data" link, as Our World in Data and Datawrapper offer under every chart. The BOM makes Excel read
// the accents as UTF-8.
function CsvLink({ filename, header, rows, label }) {
  const href = `data:text/csv;charset=utf-8,${encodeURIComponent(`\uFEFF${toCsv(header, rows)}`)}`;
  return <p className="map-download"><a className="button" href={href} download={filename}>{label}</a></p>;
}

function Legend({ title, rows, kind, extra }) {
  return <div className="map-legend" aria-label={title} role="group">
    <span className="map-legend__title">{title}</span>
    <ul>{rows.map((row) => <li key={row.cls}><span className={`map-swatch ${kind}-${row.cls < 0 ? `n${-row.cls}` : row.cls}`} aria-hidden="true" />{row.label}</li>)}{extra}</ul>
  </div>;
}

// A small line chart: one or two series, the last value named at the end of each line, and a crosshair on hover.
function MiniTrend({ labels, series, language, caption }) {
  const width = 280;
  const height = 92;
  const all = series.flatMap((item) => item.values);
  const max = Math.max(...all, 1);
  const [hover, setHover] = useState(null);
  const ref = useRef(null);
  const step = labels.length > 1 ? width / (labels.length - 1) : 0;
  const onMove = (event) => {
    const rect = ref.current.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * width;
    setHover(Math.max(0, Math.min(labels.length - 1, Math.round(x / (step || 1)))));
  };
  return <figure className="mini-trend">
    <svg ref={ref} viewBox={`-2 -6 ${width + 4} ${height + 22}`} role="img" aria-label={caption} onPointerMove={onMove} onPointerLeave={() => setHover(null)}>
      <line x1="0" x2={width} y1={height} y2={height} className="mini-trend__axis" />
      {series.map((item) => <polyline key={item.key} className={`mini-trend__line ${item.className}`} points={trendPoints(item.values, width, height, { min: 0, max }).map((point) => point.join(',')).join(' ')} />)}
      {hover !== null && <line className="mini-trend__cross" x1={hover * step} x2={hover * step} y1="0" y2={height} />}
      {hover !== null && series.map((item) => { const [x, y] = trendPoints(item.values, width, height, { min: 0, max })[hover]; return <circle key={item.key} cx={x} cy={y} r="3.5" className={`mini-trend__dot ${item.className}`} />; })}
      <text x="0" y={height + 15} className="mini-trend__tick">{labels[0]}</text>
      <text x={width} y={height + 15} textAnchor="end" className="mini-trend__tick">{labels.at(-1)}</text>
    </svg>
    <figcaption>
      {hover === null
        ? series.map((item) => <span key={item.key} className="mini-trend__key"><i className={item.className} aria-hidden="true" />{item.label}: {formatMoney(item.values.at(-1), language)}</span>)
        : <><strong>{labels[hover]}</strong>{series.map((item) => <span key={item.key} className="mini-trend__key"><i className={item.className} aria-hidden="true" />{item.label}: {formatMoney(item.values[hover], language)}</span>)}</>}
    </figcaption>
  </figure>;
}

function ChapterList({ title, rows, names, total, language }) {
  if (!rows.length) return null;
  return <div className="map-list">
    <h4>{title}</h4>
    <ol>{rows.map(([code, value]) => <li key={code}>
      <Link to={`/app/chapter/${code}`} title={names.get(code)}><span className="map-list__code">{code}</span> {names.get(code) ?? (language === 'en' ? `Chapter ${code}` : `Capítulo ${code}`)}</Link>
      <span className="map-list__value">{formatMoney(value, language)}{total ? ` · ${formatShare(value / total, language)}` : ''}</span>
    </li>)}</ol>
  </div>;
}

function PartnerList({ title, rows, total, language, onPick }) {
  if (!rows.length) return null;
  return <div className="map-list">
    <h4>{title}</h4>
    <ol>{rows.map(([iso3, value]) => <li key={iso3}>
      {onPick ? <button type="button" className="text-button" onClick={() => onPick(iso3)}>{name(iso3, language)}</button> : <span>{name(iso3, language)}</span>}
      <span className="map-list__value">{formatMoney(value, language)}{total ? ` · ${formatShare(value / total, language)}` : ''}</span>
    </li>)}</ol>
  </div>;
}

// ---------------------------------------------------------------------------------------------------------------
// Federal map: the 32 states, by INEGI ETEF exports (latest quarter, yearly change) or by customs records for the year.
const STATE_MEASURES = ['etef', 'etef_yoy', 'customs_exports', 'customs_imports', 'customs_balance'];

function FederalMap({ selected, onSelect, chapterNames }) {
  const { language, t } = useT();
  const [measure, setMeasure] = useParam('capa', 'etef', FEDERAL_MEASURES);
  const tooltip = useTooltip();
  const { quarters, states } = statesData;
  const year = statesData.customs_year;
  const summaries = useMemo(() => new Map(states.map((state) => [state.cve_ent, stateSummary(state, quarters, states)])), [states, quarters]);
  const valueOf = (state) => {
    const summary = summaries.get(state.cve_ent);
    if (measure === 'etef') return summary.latest;
    if (measure === 'etef_yoy') return summary.yoy;
    if (measure === 'customs_exports') return state.customs.exports;
    if (measure === 'customs_imports') return state.customs.imports;
    return summary.balance;
  };
  const diverging = measure === 'etef_yoy' || measure === 'customs_balance';
  const thresholds = diverging ? [] : niceQuantileThresholds(states.map(valueOf), 6);
  const steps = measure === 'etef_yoy' ? [0.02, 0.1, 0.25] : [1_000, 5_000, 20_000];
  const classOf = (state) => (diverging ? divergingClass(valueOf(state), steps) : magnitudeClass(valueOf(state), thresholds));
  const format = (state) => (measure === 'etef_yoy' ? formatShare(valueOf(state), language).replace(/^/, valueOf(state) > 0 ? '+' : '') : formatMoney(valueOf(state), language));
  const active = states.find((state) => state.cve_ent === selected) ?? [...states].sort((a, b) => summaries.get(a.cve_ent).rank - summaries.get(b.cve_ent).rank)[0];
  const summary = summaries.get(active.cve_ent);
  const activeName = stateShapes.get(active.cve_ent).name;
  const options = [
    ['etef', t(`Exportaciones ${quarters.at(-1)}`, `Exports ${quarters.at(-1)}`)],
    ['etef_yoy', t('Cambio anual', 'Yearly change')],
    ['customs_exports', t(`Exportaciones ${year} (aduanas)`, `Exports ${year} (customs)`)],
    ['customs_imports', t(`Importaciones ${year} (aduanas)`, `Imports ${year} (customs)`)],
    ['customs_balance', t(`Balanza ${year} (aduanas)`, `Balance ${year} (customs)`)],
  ];
  const legendRows = diverging
    ? (measure === 'etef_yoy'
      ? [[-3, t('Cae 25 % o más', 'Falls 25% or more')], [-2, t('Cae 10 a 25 %', 'Falls 10 to 25%')], [-1, t('Cae 2 a 10 %', 'Falls 2 to 10%')], [0, t('Casi sin cambio (±2 %)', 'Nearly flat (±2%)')], [1, t('Sube 2 a 10 %', 'Rises 2 to 10%')], [2, t('Sube 10 a 25 %', 'Rises 10 to 25%')], [3, t('Sube 25 % o más', 'Rises 25% or more')]]
      : [[-3, t('Déficit de 20 mil millones o más', 'Deficit of 20 billion or more')], [-2, t('Déficit de 5 a 20 mil millones', 'Deficit of 5 to 20 billion')], [-1, t('Déficit de 1 a 5 mil millones', 'Deficit of 1 to 5 billion')], [0, t('Menos de mil millones de diferencia', 'Within 1 billion')], [1, t('Superávit de 1 a 5 mil millones', 'Surplus of 1 to 5 billion')], [2, t('Superávit de 5 a 20 mil millones', 'Surplus of 5 to 20 billion')], [3, t('Superávit de 20 mil millones o más', 'Surplus of 20 billion or more')]]
    ).map(([cls, label]) => ({ cls, label }))
    : magnitudeLegend(thresholds, language);
  const hint = measure.startsWith('customs')
    ? t(`Registros aduaneros de ${year} por entidad del exportador o importador (Secretaría de Economía).`, `${year} customs records by the exporter's or importer's state (Ministry of Economy).`)
    : t(`INEGI, Exportaciones por Entidad Federativa: el estado donde se produjo la mercancía, ${quarters.at(-1)}. Cifras preliminares; los estados no suman el total nacional de la balanza comercial.`, `INEGI state exports: the state where the goods were produced, ${quarters.at(-1)}. Preliminary figures; the states do not add up to the national trade balance total.`);
  return <div className="trade-map" data-testid="federal-map">
    <h2>{t('¿Desde qué estados exporta México?', 'Which states does Mexico export from?')}</h2>
    <div className="trade-map__controls"><Segmented label={t('Qué mide el mapa', 'What the map measures')} options={options} value={measure} onChange={setMeasure} /></div>
    <p className="trade-map__hint">{hint}</p>
    <div className="trade-map__layout">
      <div className="trade-map__canvas" ref={tooltip.box}>
        <svg className="state-map" viewBox={`0 0 ${stateGeometry.width} ${stateGeometry.height}`} role="group" aria-label={t('Mapa de México por estado', 'Map of Mexico by state')}>
          {stateGeometry.states.map((shape) => {
            const state = states.find((item) => item.cve_ent === shape.cve_ent);
            const cls = classOf(state);
            const label = `${shape.name}: ${format(state)}`;
            const isActive = active.cve_ent === shape.cve_ent;
            return <path key={shape.cve_ent} d={shape.d} className={`map-shape ${diverging ? 'div' : 'seq'}-${cls === null ? 'none' : cls < 0 ? `n${-cls}` : cls}${isActive ? ' is-active' : ''}`} role="button" tabIndex={0} aria-pressed={isActive} aria-label={label}
              onClick={() => onSelect(shape.cve_ent)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect(shape.cve_ent); } }}
              onPointerMove={(event) => tooltip.show(event, label)} onPointerLeave={tooltip.hide} />;
          })}
        </svg>
        {tooltip.node}
        <Legend title={options.find(([key]) => key === measure)[1]} rows={legendRows} kind={diverging ? 'div' : 'seq'} />
      </div>
      <aside className="state-card map-card" aria-live="polite" data-testid="state-card">
        <p className="eyebrow">{t(`Lugar ${summary.rank} de 32 en exportaciones`, `Rank ${summary.rank} of 32 in exports`)}</p>
        <h3>{activeName}</h3>
        <strong>{formatMoney(summary.latest, language)} <small>{t(`exportados en ${summary.quarter}`, `exported in ${summary.quarter}`)}</small></strong>
        <p>{t(`${formatShare(summary.share, language)} del total estatal; ${summary.yoy === null ? 'sin comparación anual' : `${summary.yoy >= 0 ? '+' : '−'}${formatShare(Math.abs(summary.yoy), language)} frente al mismo trimestre de un año antes`}.`, `${formatShare(summary.share, language)} of the state total; ${summary.yoy === null ? 'no yearly comparison' : `${summary.yoy >= 0 ? '+' : '−'}${formatShare(Math.abs(summary.yoy), language)} against the same quarter a year earlier`}.`)}</p>
        <MiniTrend language={language} labels={quarters} caption={t(`Exportaciones trimestrales de ${activeName}, ${quarters[0]} a ${quarters.at(-1)}`, `${activeName} quarterly exports, ${quarters[0]} to ${quarters.at(-1)}`)}
          series={[{ key: 'etef', label: t('Exportaciones', 'Exports'), values: active.etef, className: 'is-exports' }]} />
        <dl className="map-facts">
          <div><dt>{t(`Exportaciones ${year}`, `Exports ${year}`)}</dt><dd>{formatMoney(active.customs.exports, language)}</dd></div>
          <div><dt>{t(`Importaciones ${year}`, `Imports ${year}`)}</dt><dd>{formatMoney(active.customs.imports, language)}</dd></div>
          <div><dt>{t('Balanza', 'Balance')}</dt><dd className={summary.balance >= 0 ? 'is-surplus' : 'is-deficit'}>{summary.balance >= 0 ? t('Superávit ', 'Surplus ') : t('Déficit ', 'Deficit ')}{formatMoney(Math.abs(summary.balance), language)}</dd></div>
        </dl>
        <p className="state-card__hint">{t(`Cifras ${year} de registros aduaneros (Secretaría de Economía).`, `${year} figures from customs records (Ministry of Economy).`)}</p>
        <PartnerList title={t('A dónde exporta', 'Where it exports to')} rows={active.customs.partners.exports} total={active.customs.exports} language={language} />
        <ChapterList title={t('Qué exporta (capítulos de la tarifa)', 'What it exports (tariff chapters)')} rows={active.customs.chapters.exports} names={chapterNames} total={active.customs.exports} language={language} />
        <PartnerList title={t('De dónde importa', 'Where it imports from')} rows={active.customs.partners.imports} total={active.customs.imports} language={language} />
        <ChapterList title={t('Qué importa', 'What it imports')} rows={active.customs.chapters.imports} names={chapterNames} total={active.customs.imports} language={language} />
      </aside>
    </div>
    <details className="state-exports__table">
      <summary>{t('Ver la tabla de los 32 estados', 'See the table of all 32 states')}</summary>
      <div className="data-table-wrap"><table className="data-table">
        <caption>{t(`Exportaciones por estado (INEGI ETEF, ${quarters.at(-1)}) y comercio ${year} por registros aduaneros`, `Exports by state (INEGI ETEF, ${quarters.at(-1)}) and ${year} trade from customs records`)}</caption>
        <thead><tr><th scope="col">{t('Lugar', 'Rank')}</th><th scope="col">{t('Estado', 'State')}</th><th scope="col" className="is-numeric">{t(`ETEF ${quarters.at(-1)}`, `ETEF ${quarters.at(-1)}`)}</th><th scope="col" className="is-numeric">{t('Cambio anual', 'Yearly change')}</th><th scope="col" className="is-numeric">{t(`Exportaciones ${year}`, `Exports ${year}`)}</th><th scope="col" className="is-numeric">{t(`Importaciones ${year}`, `Imports ${year}`)}</th></tr></thead>
        <tbody>{[...states].sort((a, b) => summaries.get(a.cve_ent).rank - summaries.get(b.cve_ent).rank).map((state) => {
          const item = summaries.get(state.cve_ent);
          return <tr key={state.cve_ent}><td>{item.rank}</td><th scope="row">{stateShapes.get(state.cve_ent).name}</th><td className="is-numeric">{formatMoney(item.latest, language)}</td><td className={`is-numeric ${item.yoy >= 0 ? 'is-surplus' : 'is-deficit'}`}>{item.yoy === null ? '—' : `${item.yoy >= 0 ? '+' : '−'}${formatShare(Math.abs(item.yoy), language)}`}</td><td className="is-numeric">{formatMoney(state.customs.exports, language)}</td><td className="is-numeric">{formatMoney(state.customs.imports, language)}</td></tr>;
        })}</tbody>
      </table></div>
      <CsvLink filename={`arancel-mx-estados-${quarters.at(-1)}.csv`} label={t('Descargar CSV', 'Download CSV')}
        header={['cve_ent', t('estado', 'state'), `etef_${quarters.at(-1)}_musd`, 'etef_cambio_anual', `aduanas_exportaciones_${year}_musd`, `aduanas_importaciones_${year}_musd`]}
        rows={[...states].sort((a, b) => summaries.get(a.cve_ent).rank - summaries.get(b.cve_ent).rank).map((state) => [state.cve_ent, stateShapes.get(state.cve_ent).name, summaries.get(state.cve_ent).latest, summaries.get(state.cve_ent).yoy, state.customs.exports, state.customs.imports])} />
    </details>
  </div>;
}

// ---------------------------------------------------------------------------------------------------------------
// World map: Mexico's trade with each partner (INEGI BCMM), or each economy's own trade (World Bank, WTO data).
function WorldMap({ selected, onSelect, chapterNames }) {
  const { language, t } = useT();
  const [lens, setLens] = useParam('lente', 'mexico', ['mexico', 'world']);
  const [measure, setMeasure] = useParam('medida', 'total', ['total', 'exports', 'imports', 'balance']);
  const [periodKey, setPeriodKey] = useParam('periodo', String(worldData.years.at(-1)), PERIOD_KEYS);
  const period = periodKey === 'ytd' ? 'ytd' : worldData.years.map(String).indexOf(periodKey);
  const setPeriod = (value) => setPeriodKey(value === 'ytd' ? 'ytd' : String(worldData.years[value]));
  const [worldMeasure, setWorldMeasure] = useParam('medida_mundial', 'exports', ['exports', 'imports']);
  const [region, setRegion] = useParam('region', 'world', WORLD_REGIONS);
  const [flowsKey, setFlowsKey] = useParam('flujos', 'si', ['si', 'no']);
  const flows = flowsKey === 'si';
  const setFlows = (checked) => setFlowsKey(checked ? 'si' : 'no');
  const tooltip = useTooltip();
  const periodLabel = (value) => (value === 'ytd' ? t(`${worldData.ytd_period.year} (ene–${monthName(worldData.ytd_period.through_month, 'es')})`, `${worldData.ytd_period.year} (Jan–${monthName(worldData.ytd_period.through_month, 'en')})`) : String(worldData.years[value]));
  const ranked = useMemo(() => rankPartners(worldData.partners, period, measure), [period, measure]);
  const mexico = mexicoFlows(worldData.mexico, period);
  const world = economiesByIso3.get('WLD');
  const worldRanked = useMemo(() => worldData.world.economies.filter((item) => centroid.has(item.iso3) && item[worldMeasure]).sort((a, b) => b[worldMeasure] - a[worldMeasure]), [worldMeasure]);

  const valueFor = (iso3) => {
    if (lens === 'world') return economiesByIso3.get(iso3)?.[worldMeasure] ?? null;
    const partner = partnersByIso3.get(iso3);
    return partner ? measureValue(partnerFlows(partner, period), measure) : null;
  };
  const diverging = lens === 'mexico' && measure === 'balance';
  const classOf = (iso3) => {
    if (iso3 === MEXICO) return 'mexico';
    const value = valueFor(iso3);
    if (value === null || (!diverging && value <= 0)) return 'none';
    if (diverging) { const cls = divergingClass(value, [100, 1_000, 10_000]); return `div-${cls < 0 ? `n${-cls}` : cls}`; }
    return `seq-${magnitudeClass(value, lens === 'world' ? WORLD_THRESHOLDS : PARTNER_THRESHOLDS)}`;
  };
  const measureNames = { exports: t('Exportaciones de México', 'Mexico’s exports'), imports: t('Importaciones de México', 'Mexico’s imports'), total: t('Comercio total con México', 'Total trade with Mexico'), balance: t('Balanza de México', 'Mexico’s balance') };
  const labelFor = (iso3, fallbackName) => {
    const display = iso3 ? name(iso3, language) : fallbackName;
    if (iso3 === MEXICO) return `${display}: ${lens === 'world' ? formatMoney(economiesByIso3.get(MEXICO)?.[worldMeasure], language) : t('origen de los flujos', 'origin of the flows')}`;
    const value = iso3 ? valueFor(iso3) : null;
    if (value === null || (!diverging && value <= 0)) return `${display}: ${t('sin comercio registrado', 'no recorded trade')}`;
    if (diverging) return `${display}: ${value >= 0 ? t('superávit de ', 'surplus of ') : t('déficit de ', 'deficit of ')}${formatMoney(Math.abs(value), language)}`;
    return `${display}: ${formatMoney(value, language)}`;
  };

  const defaultSelection = lens === 'world' ? worldRanked[0]?.iso3 : ranked[0]?.partner.iso3;
  const activeIso3 = selected && (partnersByIso3.has(selected) || economiesByIso3.has(selected)) ? selected : defaultSelection;
  const partner = partnersByIso3.get(activeIso3);
  const economy = economiesByIso3.get(activeIso3);
  const activeFlows = partnerFlows(partner, period);
  const topFlows = lens === 'mexico' && flows ? ranked.slice(0, 10).filter((item) => centroid.has(item.partner.iso3)) : [];
  const largest = Math.max(...topFlows.map((item) => Math.abs(item.value)), 1);
  const origin = centroid.get(MEXICO);
  const viewBox = worldGeometry.regions[region].join(' ');
  const legendRows = diverging
    ? [[-3, t('Déficit de 10 mil millones o más', 'Deficit of 10 billion or more')], [-2, t('Déficit de mil a 10 mil millones', 'Deficit of 1 to 10 billion')], [-1, t('Déficit de 100 a mil millones', 'Deficit of 100 million to 1 billion')], [0, t('Menos de 100 millones de diferencia', 'Within 100 million')], [1, t('Superávit de 100 a mil millones', 'Surplus of 100 million to 1 billion')], [2, t('Superávit de mil a 10 mil millones', 'Surplus of 1 to 10 billion')], [3, t('Superávit de 10 mil millones o más', 'Surplus of 10 billion or more')]].map(([cls, label]) => ({ cls, label }))
    : magnitudeLegend(lens === 'world' ? WORLD_THRESHOLDS : PARTNER_THRESHOLDS, language);
  const pick = (iso3) => { if (iso3 && iso3 !== MEXICO) onSelect(iso3); };
  const shape = (iso3, fallbackName) => ({
    // Mexico and the few shapes without a country code are named but not pickable.
    role: iso3 && iso3 !== MEXICO ? 'button' : 'img',
    tabIndex: iso3 && iso3 !== MEXICO ? 0 : undefined,
    'aria-pressed': iso3 && iso3 !== MEXICO ? activeIso3 === iso3 : undefined,
    'aria-label': labelFor(iso3, fallbackName),
    onClick: () => pick(iso3),
    onKeyDown: (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); pick(iso3); } },
    onPointerMove: (event) => tooltip.show(event, labelFor(iso3, fallbackName)),
    onPointerLeave: tooltip.hide,
  });

  const yearOptions = [...worldData.years.map((year, index) => [index, String(year)]), ['ytd', periodLabel('ytd')]];
  const mexicoTotal = mexico ? (measure === 'imports' ? mexico.imports : measure === 'exports' ? mexico.exports : mexico.exports + mexico.imports) : null;
  return <div className="trade-map" data-testid="world-map">
    <h2>{lens === 'mexico' ? t('¿Con quién comercia México?', 'Who does Mexico trade with?') : t('¿Cuánto comercia cada país?', 'How much does each country trade?')}</h2>
    <div className="trade-map__controls">
      <Segmented label={t('Qué muestra el mapa', 'What the map shows')} value={lens} onChange={(value) => setLens(value, ['sel'])} options={[['mexico', t('México con el mundo', 'Mexico and the world')], ['world', t('Comercio de cada país', 'Each country’s trade')]]} />
      {lens === 'mexico'
        ? <>
          <Segmented label={t('Medida', 'Measure')} value={measure} onChange={setMeasure} options={[['total', t('Comercio total', 'Total trade')], ['exports', t('Exportaciones', 'Exports')], ['imports', t('Importaciones', 'Imports')], ['balance', t('Balanza', 'Balance')]]} />
          <label className="trade-map__select">{t('Periodo', 'Period')} <select value={String(period)} onChange={(event) => setPeriod(event.target.value === 'ytd' ? 'ytd' : Number(event.target.value))}>{yearOptions.map(([key, text]) => <option key={key} value={String(key)}>{text}</option>)}</select></label>
          <label className="trade-map__check"><input type="checkbox" checked={flows} onChange={(event) => setFlows(event.target.checked)} /> {t('Flujos a los 10 mayores socios', 'Flows to the 10 largest partners')}</label>
        </>
        : <Segmented label={t('Medida', 'Measure')} value={worldMeasure} onChange={setWorldMeasure} options={[['exports', t('Exportaciones', 'Exports')], ['imports', t('Importaciones', 'Imports')]]} />}
      <label className="trade-map__select">{t('Región', 'Region')} <select value={region} onChange={(event) => setRegion(event.target.value)}>
        {[['world', t('Mundo', 'World')], ['north_america', t('América del Norte', 'North America')], ['latin_america', t('América Latina y el Caribe', 'Latin America and the Caribbean')], ['europe', t('Europa', 'Europe')], ['asia_pacific', t('Asia y el Pacífico', 'Asia and the Pacific')]].map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select></label>
    </div>
    <p className="trade-map__hint">{lens === 'mexico'
      ? t(`${measureNames[measure]} con cada país, ${periodLabel(period)}. Exportaciones al país del último destino conocido; importaciones del país de origen (INEGI).`, `${measureNames[measure]} with each country, ${periodLabel(period)}. Exports by country of last known destination; imports by country of origin (INEGI).`)
      : t('Exportaciones o importaciones de mercancías de cada economía con todo el mundo, último año publicado (Banco Mundial con datos de la OMC).', 'Each economy’s merchandise exports or imports with the whole world, latest published year (World Bank, WTO data).')}</p>
    <div className="trade-map__layout">
      <div className="trade-map__canvas" ref={tooltip.box}>
        <svg className="world-map" viewBox={viewBox} role="group" aria-label={t('Mapa del mundo por país', 'World map by country')}>
          {worldGeometry.countries.map((country) => <path key={country.iso3 ?? country.name} d={country.d} className={`map-shape ${classOf(country.iso3)}${activeIso3 === country.iso3 ? ' is-active' : ''}`} {...shape(country.iso3, country.name)} />)}
          {worldGeometry.points.filter((point) => valueFor(point.iso3) !== null).map((point) => <circle key={point.iso3} cx={point.c[0]} cy={point.c[1]} r={region === 'world' ? 3.2 : 2.2} className={`map-shape map-point ${classOf(point.iso3)}${activeIso3 === point.iso3 ? ' is-active' : ''}`} {...shape(point.iso3, point.iso3)} />)}
          {origin && topFlows.map((item) => <path key={`flow-${item.partner.iso3}`} d={flowArc(origin, centroid.get(item.partner.iso3))} className={`map-flow${activeIso3 === item.partner.iso3 ? ' is-active' : ''}`} style={{ strokeWidth: flowWidth(Math.abs(item.value), largest) * (region === 'world' ? 1 : 0.6) }} aria-hidden="true" />)}
        </svg>
        {tooltip.node}
        <Legend title={lens === 'mexico' ? measureNames[measure] : (worldMeasure === 'exports' ? t('Exportaciones de cada economía', 'Each economy’s exports') : t('Importaciones de cada economía', 'Each economy’s imports'))} rows={legendRows} kind={diverging ? 'div' : 'seq'}
          extra={<><li><span className="map-swatch mexico" aria-hidden="true" />México</li><li><span className="map-swatch none" aria-hidden="true" />{t('Sin comercio registrado o sin dato', 'No recorded trade or no data')}</li></>} />
      </div>
      <aside className="state-card map-card" aria-live="polite" data-testid="country-card">
        {lens === 'mexico' && partner && activeFlows ? <>
          <p className="eyebrow">{(() => { const rank = partnerRank(worldData.partners, period, measure, activeIso3); return rank ? t(`Socio número ${rank} de México · ${measureNames[measure].toLowerCase()}`, `Mexico’s partner number ${rank} · ${measureNames[measure].toLowerCase()}`) : measureNames[measure]; })()}</p>
          <h3>{name(activeIso3, language)}</h3>
          <dl className="map-facts">
            <div><dt>{t('México le vende', 'Mexico sells it')}</dt><dd>{formatMoney(activeFlows.exports, language)}</dd></div>
            <div><dt>{t('México le compra', 'Mexico buys from it')}</dt><dd>{formatMoney(activeFlows.imports, language)}</dd></div>
            <div><dt>{t('Balanza', 'Balance')}</dt><dd className={activeFlows.exports - activeFlows.imports >= 0 ? 'is-surplus' : 'is-deficit'}>{activeFlows.exports - activeFlows.imports >= 0 ? t('Superávit ', 'Surplus ') : t('Déficit ', 'Deficit ')}{formatMoney(Math.abs(activeFlows.exports - activeFlows.imports), language)}</dd></div>
          </dl>
          <p>{t(`${formatShare(activeFlows.exports / mexico.exports, language)} de lo que exporta México y ${formatShare(activeFlows.imports / mexico.imports, language)} de lo que importa, ${periodLabel(period)}.`, `${formatShare(activeFlows.exports / mexico.exports, language)} of what Mexico exports and ${formatShare(activeFlows.imports / mexico.imports, language)} of what it imports, ${periodLabel(period)}.`)}
            {' '}{(() => { const x = change(activeFlows.exports, activeFlows.exportsBefore); const m = change(activeFlows.imports, activeFlows.importsBefore); if (x === null && m === null) return null; const fmt = (r) => (r === null ? '—' : `${r >= 0 ? '+' : '−'}${formatShare(Math.abs(r), language)}`); return period === 'ytd' ? t(`Frente a los mismos meses de ${worldData.ytd_period.year - 1}: exportaciones ${fmt(x)}, importaciones ${fmt(m)}.`, `Against the same months of ${worldData.ytd_period.year - 1}: exports ${fmt(x)}, imports ${fmt(m)}.`) : t(`Frente al año anterior: exportaciones ${fmt(x)}, importaciones ${fmt(m)}.`, `Against the year before: exports ${fmt(x)}, imports ${fmt(m)}.`); })()}</p>
          <MiniTrend language={language} labels={worldData.years.map(String)} caption={t(`Comercio de México con ${name(activeIso3, language)}, ${worldData.years[0]} a ${worldData.years.at(-1)}`, `Mexico’s trade with ${name(activeIso3, language)}, ${worldData.years[0]} to ${worldData.years.at(-1)}`)}
            series={[{ key: 'x', label: t('Exportaciones', 'Exports'), values: partner.exports, className: 'is-exports' }, { key: 'm', label: t('Importaciones', 'Imports'), values: partner.imports, className: 'is-imports' }]} />
          <ChapterList title={t(`Qué le vende México (capítulos, ${worldData.years.at(-1)})`, `What Mexico sells it (chapters, ${worldData.years.at(-1)})`)} rows={partner.chapters.exports} names={chapterNames} total={partner.exports[LAST_YEAR]} language={language} />
          <ChapterList title={t(`Qué le compra México (capítulos, ${worldData.years.at(-1)})`, `What Mexico buys from it (chapters, ${worldData.years.at(-1)})`)} rows={partner.chapters.imports} names={chapterNames} total={partner.imports[LAST_YEAR]} language={language} />
        </> : null}
        {lens === 'world' && economy ? <>
          <p className="eyebrow">{(() => { const rank = worldRanked.findIndex((item) => item.iso3 === activeIso3) + 1; return rank ? t(`Lugar ${rank} del mundo en ${worldMeasure === 'exports' ? 'exportaciones' : 'importaciones'}`, `Rank ${rank} in the world in ${worldMeasure}`) : ''; })()}</p>
          <h3>{name(activeIso3, language)}</h3>
          <dl className="map-facts">
            <div><dt>{t('Exporta al mundo', 'Exports to the world')}</dt><dd>{formatMoney(economy.exports, language)} <small>{economy.exports_year}</small></dd></div>
            <div><dt>{t('Importa del mundo', 'Imports from the world')}</dt><dd>{formatMoney(economy.imports, language)} <small>{economy.imports_year}</small></dd></div>
            {world?.[worldMeasure] && economy[worldMeasure] ? <div><dt>{worldMeasure === 'exports' ? t('Parte de las exportaciones mundiales', 'Share of world exports') : t('Parte de las importaciones mundiales', 'Share of world imports')}</dt><dd>{formatShare(economy[worldMeasure] / world[worldMeasure], language)}</dd></div> : null}
          </dl>
          {partner && <p>{t(`Con México: le compra ${formatMoney(partner.exports[LAST_YEAR], language)} y le vende ${formatMoney(partner.imports[LAST_YEAR], language)} en ${worldData.years.at(-1)} (INEGI).`, `With Mexico: it buys ${formatMoney(partner.exports[LAST_YEAR], language)} and sells ${formatMoney(partner.imports[LAST_YEAR], language)} in ${worldData.years.at(-1)} (INEGI).`)} <button type="button" className="text-button" onClick={() => setLens('mexico')}>{t('Ver en «México con el mundo»', 'See in “Mexico and the world”')}</button></p>}
          {(() => { const mx = economiesByIso3.get(MEXICO); const rank = worldRanked.findIndex((item) => item.iso3 === MEXICO) + 1; return mx && rank ? <p className="state-card__hint">{t(`México: lugar ${rank} del mundo, ${formatMoney(mx[worldMeasure], language)} (${formatShare(mx[worldMeasure] / world[worldMeasure], language)} del total mundial).`, `Mexico: rank ${rank} in the world, ${formatMoney(mx[worldMeasure], language)} (${formatShare(mx[worldMeasure] / world[worldMeasure], language)} of the world total).`)}</p> : null; })()}
        </> : null}
        {lens === 'mexico' && !partner && <p>{t('Elige un país en el mapa.', 'Pick a country on the map.')}</p>}
      </aside>
    </div>
    <details className="state-exports__table">
      <summary>{lens === 'mexico' ? t(`Ver la tabla de socios (${ranked.length})`, `See the table of partners (${ranked.length})`) : t(`Ver la tabla de economías (${worldRanked.length})`, `See the table of economies (${worldRanked.length})`)}</summary>
      <div className="data-table-wrap"><table className="data-table">
        {lens === 'mexico' ? <>
          <caption>{t(`Comercio de México por país, ${periodLabel(period)}, ordenado por ${measureNames[measure].toLowerCase()}`, `Mexico’s trade by country, ${periodLabel(period)}, sorted by ${measureNames[measure].toLowerCase()}`)}</caption>
          <thead><tr><th scope="col">#</th><th scope="col">{t('País', 'Country')}</th><th scope="col" className="is-numeric">{t('Exportaciones', 'Exports')}</th><th scope="col" className="is-numeric">{t('Importaciones', 'Imports')}</th><th scope="col" className="is-numeric">{t('Balanza', 'Balance')}</th><th scope="col" className="is-numeric">{t('Parte del total', 'Share of total')}</th></tr></thead>
          <tbody>{ranked.map((item, index) => { const f = partnerFlows(item.partner, period); const balance = f.exports - f.imports; return <tr key={item.partner.iso3}><td>{index + 1}</td><th scope="row">{name(item.partner.iso3, language)}</th><td className="is-numeric">{formatMoney(f.exports, language)}</td><td className="is-numeric">{formatMoney(f.imports, language)}</td><td className={`is-numeric ${balance >= 0 ? 'is-surplus' : 'is-deficit'}`}>{formatMoney(balance, language)}</td><td className="is-numeric">{mexicoTotal && measure !== 'balance' ? formatShare(item.value / mexicoTotal, language) : '—'}</td></tr>; })}</tbody>
        </> : <>
          <caption>{t(`${worldMeasure === 'exports' ? 'Exportaciones' : 'Importaciones'} de mercancías de cada economía, último año publicado (Banco Mundial)`, `Each economy’s merchandise ${worldMeasure}, latest published year (World Bank)`)}</caption>
          <thead><tr><th scope="col">#</th><th scope="col">{t('Economía', 'Economy')}</th><th scope="col" className="is-numeric">{t('Valor', 'Value')}</th><th scope="col" className="is-numeric">{t('Año', 'Year')}</th><th scope="col" className="is-numeric">{t('Parte del mundo', 'World share')}</th></tr></thead>
          <tbody>{worldRanked.map((item, index) => <tr key={item.iso3} className={item.iso3 === MEXICO ? 'is-highlight' : undefined}><td>{index + 1}</td><th scope="row">{name(item.iso3, language)}</th><td className="is-numeric">{formatMoney(item[worldMeasure], language)}</td><td className="is-numeric">{item[`${worldMeasure}_year`]}</td><td className="is-numeric">{world ? formatShare(item[worldMeasure] / world[worldMeasure], language) : '—'}</td></tr>)}</tbody>
        </>}
      </table></div>
      {lens === 'mexico'
        ? <CsvLink filename={`arancel-mx-socios-${period === 'ytd' ? `${worldData.ytd_period.year}-ytd` : worldData.years[period]}.csv`} label={t('Descargar CSV', 'Download CSV')}
          header={['iso3', t('pais', 'country'), 'exportaciones_musd', 'importaciones_musd', 'balanza_musd']}
          rows={ranked.map((item) => { const f = partnerFlows(item.partner, period); return [item.partner.iso3, name(item.partner.iso3, language), f.exports, f.imports, f.exports - f.imports]; })} />
        : <CsvLink filename={`arancel-mx-economias-${worldMeasure}.csv`} label={t('Descargar CSV', 'Download CSV')}
          header={['iso3', t('economia', 'economy'), `${worldMeasure}_musd`, t('anio', 'year')]}
          rows={worldRanked.map((item) => [item.iso3, name(item.iso3, language), item[worldMeasure], item[`${worldMeasure}_year`]])} />}
    </details>
  </div>;
}

const MONTHS = { es: ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'], en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] };
const monthName = (month, language) => MONTHS[language][month - 1];

function Sources() {
  const { t } = useT();
  const all = { ...worldData.sources, states: statesData.sources.states };
  return <section className="data-section" aria-labelledby="maps-sources-title">
    <h2 id="maps-sources-title">{t('Fuentes y cómo leerlas', 'Sources and how to read them')}</h2>
    <ul className="map-sources">
      {['partners', 'states', 'chapters', 'world'].map((key) => <li key={key}><strong>{all[key].publisher}</strong> · <a href={all[key].url} target="_blank" rel="noreferrer">{all[key].dataset} <span aria-hidden="true">↗</span></a>. {all[key].note}</li>)}
      <li>{t(`Contornos: ${stateGeometry.source} y ${worldGeometry.source}. Proyecciones: ${stateGeometry.projection}; ${worldGeometry.projection}.`, `Outlines: ${stateGeometry.source} and ${worldGeometry.source}. Projections: ${stateGeometry.projection}; ${worldGeometry.projection}.`)}</li>
    </ul>
    <p className="disclaimer">{t(`Cifras en dólares corrientes, consultadas el ${worldData.retrieved}. Las tres series oficiales miden cosas distintas y no se suman entre sí: la BCMM es el total nacional, ETEF el origen productivo por estado y los registros aduaneros la entidad del contribuyente. Son estadísticas agregadas: no determinan la clasificación, el arancel ni los requisitos de una operación.`, `Figures in current dollars, retrieved on ${worldData.retrieved}. The three official series measure different things and do not add up: BCMM is the national total, ETEF the state of production and customs records the taxpayer's state. They are aggregate statistics: they do not determine the classification, duty or requirements of an operation.`)}</p>
  </section>;
}

export function TradeMapsPage() {
  const { language, t } = useT();
  const [params, setParams] = useSearchParams();
  const view = params.get('vista') === 'mundo' ? 'mundo' : 'federal';
  const selection = params.get('sel');
  const chapterNames = useChapterNames();
  const tabsId = useId();
  const setQuery = (next) => setParams((current) => {
    const copy = new URLSearchParams(current);
    for (const [key, value] of Object.entries(next)) { if (value === null || value === undefined) copy.delete(key); else copy.set(key, value); }
    return copy;
  }, { replace: true });
  const mexico = mexicoFlows(worldData.mexico, LAST_YEAR);
  const ytd = mexicoFlows(worldData.mexico, 'ytd');
  const top = rankPartners(worldData.partners, LAST_YEAR, 'total');
  const usShare = (top[0]?.value ?? 0) / (mexico.exports + mexico.imports);
  const year = worldData.years.at(-1);
  const shareLabel = (partnerName) => t(`del comercio total de ${year} fue con ${partnerName}`, `of total ${year} trade was with ${partnerName}`);
  const tabs = [['federal', t('Mapa federal', 'Federal map')], ['mundo', t('Mapa mundial', 'World map')]];
  return <>
    <section className="page-hero">
      <p className="eyebrow">{t('INEGI · SECRETARÍA DE ECONOMÍA · BANCO MUNDIAL', 'INEGI · MINISTRY OF ECONOMY · WORLD BANK')}</p>
      <h1>{t('Mapas del comercio exterior de México.', 'Maps of Mexico’s foreign trade.')}</h1>
      <p>{t('Cuánto vende y compra México, a quién, desde qué estados y en qué capítulos de la tarifa, con cifras oficiales y la fuente a la vista.', 'How much Mexico sells and buys, to whom, from which states and in which tariff chapters, with official figures and the source in view.')}</p>
      <div className="metric-grid map-metrics">
        <article><strong>{formatMoney(mexico.exports, language)}</strong><span>{t(`dólares en exportaciones de mercancías, ${year}`, `US dollars of merchandise exports, ${year}`)}</span></article>
        <article><strong>{formatMoney(mexico.imports, language)}</strong><span>{t(`dólares en importaciones de mercancías, ${year}`, `US dollars of merchandise imports, ${year}`)}</span></article>
        <article><strong className={mexico.exports - mexico.imports >= 0 ? 'is-surplus' : 'is-deficit'}>{formatMoney(mexico.exports - mexico.imports, language)}</strong><span>{mexico.exports - mexico.imports >= 0 ? t(`dólares de superávit comercial, ${year}`, `US dollars of trade surplus, ${year}`) : t(`dólares de déficit comercial, ${year}`, `US dollars of trade deficit, ${year}`)}</span></article>
        <article><strong>{formatShare(usShare, language)}</strong><span><Suspense fallback={shareLabel(name(top[0]?.partner.iso3, language))}><GeoName iso3={top[0]?.partner.iso3} language={language}>{shareLabel}</GeoName></Suspense></span></article>
      </div>
      <p className="disclaimer">{t(`En ${worldData.ytd_period.year}, de enero a ${monthName(worldData.ytd_period.through_month, 'es')}: exportaciones ${formatMoney(ytd.exports, language)} (${change(ytd.exports, ytd.exportsBefore) >= 0 ? '+' : '−'}${formatShare(Math.abs(change(ytd.exports, ytd.exportsBefore)), language)}) e importaciones ${formatMoney(ytd.imports, language)} (${change(ytd.imports, ytd.importsBefore) >= 0 ? '+' : '−'}${formatShare(Math.abs(change(ytd.imports, ytd.importsBefore)), language)}) frente a los mismos meses de ${worldData.ytd_period.year - 1}.`, `In ${worldData.ytd_period.year}, January to ${monthName(worldData.ytd_period.through_month, 'en')}: exports ${formatMoney(ytd.exports, language)} (${change(ytd.exports, ytd.exportsBefore) >= 0 ? '+' : '−'}${formatShare(Math.abs(change(ytd.exports, ytd.exportsBefore)), language)}) and imports ${formatMoney(ytd.imports, language)} (${change(ytd.imports, ytd.importsBefore) >= 0 ? '+' : '−'}${formatShare(Math.abs(change(ytd.imports, ytd.importsBefore)), language)}) against the same months of ${worldData.ytd_period.year - 1}.`)}</p>
    </section>
    <section className="data-section trade-maps" aria-label={t('Mapas', 'Maps')}>
      <div className="map-tabs" role="tablist" aria-label={t('Elige un mapa', 'Pick a map')}>
        {tabs.map(([key, text]) => <button key={key} id={`${tabsId}-${key}`} type="button" role="tab" aria-selected={view === key} aria-controls={`${tabsId}-panel`} tabIndex={view === key ? 0 : -1} className="map-tabs__tab"
          onClick={() => setQuery({ vista: key === 'federal' ? null : key, ...Object.fromEntries(VIEW_KEYS.map((key) => [key, null])) })}
          onKeyDown={(event) => { if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') { event.preventDefault(); const next = view === 'federal' ? 'mundo' : 'federal'; setQuery({ vista: next === 'federal' ? null : next, ...Object.fromEntries(VIEW_KEYS.map((key) => [key, null])) }); document.getElementById(`${tabsId}-${next}`)?.focus(); } }}>{text}</button>)}
      </div>
      <div id={`${tabsId}-panel`} role="tabpanel" aria-labelledby={`${tabsId}-${view}`}>
        <Suspense fallback={<p className="status map-loading" role="status">{t('Cargando mapa…', 'Loading map…')}</p>}><WithGeometry>
          {view === 'federal'
            ? <FederalMap selected={selection} onSelect={(value) => setQuery({ sel: value })} chapterNames={chapterNames} />
            : <WorldMap selected={selection?.toUpperCase()} onSelect={(value) => setQuery({ sel: value })} chapterNames={chapterNames} />}
        </WithGeometry></Suspense>
      </div>
    </section>
    <Suspense fallback={null}><WithGeometry><Sources /></WithGeometry></Suspense>
  </>;
}

export default TradeMapsPage;
