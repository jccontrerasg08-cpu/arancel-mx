import { useEffect, useState } from 'react';

// INEGI's TIGIE-SCIAN correlation (2025 update, SCIAN 2023 classes), packaged and hash-checked by
// scripts/build_scian_crosswalk.py. It is loaded only when a fraction or NICO page is opened.
const SOURCE_URL = 'https://www.inegi.org.mx/contenidos/app/tigie/tabla-correlacion-actualizacion-2025.xlsx?v=0.0.1';
const loadCrosswalk = () => import('../../src/arancel_mx/sources/scian_2025.json').then((module) => module.default);

const COPY = {
  es: {
    title: 'Actividad económica (SCIAN)',
    intro: 'Correlación estadística de INEGI entre la Tarifa y las clases del SCIAN 2023. Sirve para cruzar con estadísticas económicas; no es una clasificación arancelaria ni regulatoria.',
    exact: 'Clase SCIAN',
    children: 'Clases SCIAN de los NICO de esta fracción',
    nico: (count) => `${count} NICO`,
    missing: (cutoff) => `Este código no aparece en la tabla de INEGI, con corte al ${cutoff}. No se infiere una clase.`,
    loading: 'Cargando la correlación de INEGI…',
    failed: 'No se pudo cargar la correlación de INEGI.',
    source: 'Fuente: INEGI, tabla de correlación TIGIE-SCIAN, actualización 2025',
  },
  en: {
    title: 'Economic activity (SCIAN)',
    intro: 'INEGI’s statistical correlation between the Tariff and SCIAN 2023 classes. Use it to cross with economic statistics; it is not a tariff or regulatory classification.',
    exact: 'SCIAN class',
    children: 'SCIAN classes of this fraction’s NICO',
    nico: (count) => `${count} NICO`,
    missing: (cutoff) => `This code is not in INEGI’s table, cut off on ${cutoff}. No class is inferred.`,
    loading: 'Loading INEGI’s correlation…',
    failed: 'INEGI’s correlation could not be loaded.',
    source: 'Source: INEGI, TIGIE-SCIAN correlation table, 2025 update',
  },
};

// Exact match for the code; for an 8-digit fraction without its own row, the classes its NICO carry.
export function scianFor(crosswalk, digits) {
  const exact = crosswalk.mappings[digits];
  if (exact) return { kind: 'exact', classes: [{ code: exact, title: crosswalk.classes[exact] ?? '', count: 1 }] };
  if (digits.length === 8) {
    const counts = new Map();
    for (const [code, scian] of Object.entries(crosswalk.mappings)) {
      if (code.length === 10 && code.startsWith(digits)) counts.set(scian, (counts.get(scian) ?? 0) + 1);
    }
    if (counts.size) {
      const classes = [...counts].map(([code, count]) => ({ code, title: crosswalk.classes[code] ?? '', count })).sort((a, b) => b.count - a.count || a.code.localeCompare(b.code));
      return { kind: 'children', classes };
    }
  }
  return { kind: 'missing', classes: [] };
}

export function ScianSection({ code, language }) {
  const copy = COPY[language === 'en' ? 'en' : 'es'];
  const digits = String(code || '').replace(/\D/g, '');
  const eligible = digits.length === 8 || digits.length === 10;
  const [state, setState] = useState({ kind: 'loading' });
  useEffect(() => {
    if (!eligible) return undefined;
    let active = true;
    setState({ kind: 'loading' });
    loadCrosswalk()
      .then((crosswalk) => active && setState({ kind: 'ready', crosswalk }))
      .catch(() => active && setState({ kind: 'failed' }));
    return () => { active = false; };
  }, [eligible]);
  if (!eligible) return null;
  let body;
  if (state.kind === 'loading') body = <p className="field-hint" aria-busy="true">{copy.loading}</p>;
  else if (state.kind === 'failed') body = <p className="field-hint">{copy.failed}</p>;
  else {
    const result = scianFor(state.crosswalk, digits);
    const cutoff = state.crosswalk.source.tigie_cutoff;
    body = result.kind === 'missing'
      ? <p className="field-hint" data-testid="scian-missing">{copy.missing(cutoff)}</p>
      : <>
        <h3>{result.kind === 'exact' ? copy.exact : copy.children}</h3>
        <ul className="scian-list" data-testid="scian-classes">
          {result.classes.map((item) => <li key={item.code}><code>{item.code}</code> {item.title}{result.kind === 'children' && <span className="field-hint"> · {copy.nico(item.count)}</span>}</li>)}
        </ul>
      </>;
  }
  return (
    <section id="record-scian" className="national-notes" data-testid="scian">
      <h2>{copy.title}</h2>
      <p className="field-hint">{copy.intro}</p>
      {body}
      <p className="field-hint"><a href={SOURCE_URL} target="_blank" rel="noreferrer">{copy.source} <span aria-hidden="true">↗</span></a></p>
    </section>
  );
}
