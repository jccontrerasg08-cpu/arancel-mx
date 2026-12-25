import data from './trade-measures.json';
import { formatCode } from './verified-examples.js';

const DOF_NOTE = /^https:\/\/(?:www\.)?dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+(?:&fecha=\d{2}\/\d{2}\/\d{4})?$/;

export function measuresFor(code) {
  return (data.byFraction[String(code).slice(0, 8)] ?? []).map((index) => data.measures[index]);
}

export default function TradeMeasuresSection({ code, language }) {
  const measures = measuresFor(code);
  if (!measures.length) return null;
  const t = (es, en) => language === 'en' ? en : es;
  return <section id="record-trade-measures" aria-labelledby="record-trade-measures-heading">
    <h2 id="record-trade-measures-heading">{t('Medidas de comercio exterior publicadas en el DOF', 'Trade measures published in the Official Gazette')}</h2>
    <p className="field-hint">{t(
      'No certificado. Son resoluciones de cuotas compensatorias (antidumping, revisiones, exámenes de vigencia) cuyo texto cita la fracción ',
      'Not certified. These are countervailing-duty resolutions (antidumping, reviews, sunset reviews) whose text cites tariff fraction ',
    )}<strong>{formatCode(String(code).slice(0, 8))}</strong>{t(
      '. Son aparte de la tasa general IGI/IGE: no se suman ni la sustituyen. La cuota, el producto exacto, el origen y la vigencia están en la resolución oficial.',
      '. They are separate from the general IGI/IGE rate: they are not added to it or replace it. The duty, the exact product, the origin and whether it is in force are set by the official resolution.',
    )}</p>
    {measures.map((m) => <div key={m.note}>
      <h3>{m.procedure}{m.stage && ` · ${m.stage}`}{m.origin && ` · ${m.origin}`}</h3>
      <p lang="es-MX">{m.title}</p>
      <p>{DOF_NOTE.test(m.url)
        ? <a href={m.url} target="_blank" rel="noreferrer">{t('Nota en el DOF', 'Note in the Official Gazette')} {m.note}</a>
        : <span>{t('Nota DOF', 'DOF note')} {m.note}</span>}
        {' · '}<time dateTime={m.published}>{m.published}</time>
        {m.textSha256 && <> · {t('huella del texto', 'text fingerprint')} <code title={m.textSha256}>{m.textSha256.slice(0, 12)}</code></>}</p>
    </div>)}
    <p className="field-hint">{t('Descubierto con la captura independiente del DOF de dof-diff-lab', 'Found through dof-diff-lab\'s independent capture of the Official Gazette')} ({data.period.start} – {data.period.end}). {t('Una fracción puede citarse por contexto sin que la cuota la alcance.', 'A fraction may be cited for context without the duty covering it.')}</p>
  </section>;
}
