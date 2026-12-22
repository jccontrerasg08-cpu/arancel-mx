import { useState } from 'react';
import data from './scian-trade.json';

// Trade by SCIAN class, built by scripts/build_scian_trade.py from DataMéxico (BCMM, HS6) and INEGI's
// TIGIE-SCIAN table. An HS6 subheading counts toward a class only when all its TIGIE codes share it.
const wording = (language, spanish, english) => language === 'en' ? english : spanish;
const share = (part, total) => total > 0 ? Math.round((part / total) * 1000) / 10 : 0;

export function ScianTradeSection({ language }) {
  const [flow, setFlow] = useState('exports');
  const current = data.flows[flow];
  const { coverage, classes } = current;
  const number = new Intl.NumberFormat(language === 'en' ? 'en-US' : 'es-MX', { maximumFractionDigits: 1 });
  const percent = (value) => `${number.format(value)} %`;
  const maximum = Math.max(...classes.map((row) => row[2]), 1);
  return (
    <section className="data-section trade-analytics__ranking" aria-labelledby="scian-trade-title" data-testid="scian-trade">
      <h2 id="scian-trade-title">{wording(language, `Comercio por actividad económica (SCIAN), ${data.year}`, `Trade by economic activity (SCIAN), ${data.year}`)}</h2>
      <p>{wording(language,
        'Cruza el comercio de mercancías por subpartida con la tabla TIGIE-SCIAN de INEGI. Una subpartida cuenta para una clase solo si todos sus códigos de la Tarifa corresponden a esa clase; el resto no se reparte.',
        'Crosses merchandise trade by subheading with INEGI’s TIGIE-SCIAN table. A subheading counts toward a class only if all its Tariff codes map to that class; the rest is not split.')}</p>
      <div className="trade-analytics__filter">
        <label htmlFor="scian-trade-flow">{wording(language, 'Flujo comercial', 'Trade flow')}</label>
        <select id="scian-trade-flow" value={flow} onChange={(event) => setFlow(event.target.value)}>
          <option value="exports">{wording(language, 'Exportaciones', 'Exports')}</option>
          <option value="imports">{wording(language, 'Importaciones', 'Imports')}</option>
        </select>
      </div>
      <p className="field-hint" data-testid="scian-trade-coverage">{wording(language,
        `Asignado a una sola clase: ${percent(share(coverage.assigned, coverage.total))} del valor. Subpartidas con varias clases: ${percent(share(coverage.ambiguous, coverage.total))}. Fuera de la tabla de INEGI: ${percent(share(coverage.unmatched, coverage.total))}.`,
        `Assigned to a single class: ${percent(share(coverage.assigned, coverage.total))} of value. Subheadings with several classes: ${percent(share(coverage.ambiguous, coverage.total))}. Outside INEGI’s table: ${percent(share(coverage.unmatched, coverage.total))}.`)}</p>
      <ol className="trade-analytics__bars">
        {classes.map(([code, title, value, subheadings]) => (
          <li key={code}>
            <span><strong>{code} · {title}</strong><small>{subheadings} {wording(language, subheadings === 1 ? 'subpartida' : 'subpartidas', subheadings === 1 ? 'subheading' : 'subheadings')}</small></span>
            <span className="data-bar" aria-hidden="true"><span style={{ width: Math.max(2, (value / maximum) * 100) + '%' }}/></span>
            <output>{number.format(value)} {wording(language, 'mdd', 'USD M')}</output>
          </li>
        ))}
      </ol>
      <p className="field-hint">{wording(language, 'Millones de dólares corrientes. Fuentes: ', 'Millions of current US dollars. Sources: ')}
        <a href={data.sources.trade.url} target="_blank" rel="noreferrer">{data.sources.trade.publisher}, {data.sources.trade.dataset}</a>{' · '}
        <a href={data.sources.classes.url} target="_blank" rel="noreferrer">{data.sources.classes.publisher}, {data.sources.classes.dataset} (SCIAN {data.sources.classes.scian_version})</a>.
        {' '}{wording(language, `Consultado el ${data.retrieved}.`, `Retrieved ${data.retrieved}.`)}</p>
    </section>
  );
}
