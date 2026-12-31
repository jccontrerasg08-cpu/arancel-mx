import data from './trade-measures.json';
import basket from './basket-exemptions.json';
import { formatCode } from './verified-examples.js';

const DOF_NOTE = /^https:\/\/(?:www\.)?dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+(?:&fecha=\d{2}\/\d{2}\/\d{4})?$/;

// Label for each kind of measure; the note itself says what it requires.
const KIND = {
  trade_remedy: ['Remedio comercial', 'Trade remedy'],
  estimated_price: ['Precio estimado (garantía)', 'Estimated price (guarantee)'],
  quota: ['Cupo', 'Quota'],
  permit: ['Permiso o regulación', 'Permit or regulation'],
  nom: ['Cambio en el anexo de NOM (2.4.1)', 'Change to the NOM annex (2.4.1)'],
  treaty: ['Decisión de comisión de tratado', 'Treaty commission decision'],
  tigie_amendment: ['Decreto que modifica la TIGIE (la tasa de esta ficha sale del release)', 'Decree amending the TIGIE (the rate on this page comes from the release)'],
  nico: ['Cambio de NICO', 'NICO change'],
  sector_register: ['Cambio al padrón de importadores sectorial (Anexo 10 de las RGCE)', 'Change to the sector importer register (RGCE Annex 10)'],
  rgce_amendment: ['Modificación de las RGCE (varios anexos)', 'RGCE amendment (multiple annexes)'],
  multi_instrument_amendment: ['Decreto que modifica varios instrumentos', 'Decree amending multiple instruments'],
  prosec: ['Decreto PROSEC', 'PROSEC decree'],
};

const DEFAULT_PROCEDURE = {
  estimated_price: 'precios estimados',
  quota: 'cupo',
  permit: 'permiso o regulación',
  nom: 'modificación del Anexo 2.4.1',
  treaty: 'decisión de comisión de tratado',
  tigie_amendment: 'decreto que modifica la TIGIE',
  nico: 'cambio de NICO',
  sector_register: 'modificación del Anexo 10 de las RGCE',
  rgce_amendment: 'modificación de RGCE',
  prosec: 'decreto PROSEC',
  multi_instrument_amendment: 'modificación de varios instrumentos',
};

export function measuresFor(code) {
  return (data.byFraction[String(code).slice(0, 8)] ?? []).map((index) => data.measures[index]);
}

export function basketExemptionFor(code, today = new Date().toISOString().slice(0, 10)) {
  const item = basket.byFraction[String(code).slice(0, 8)];
  // A published change that starts later carries its date: list the fraction only from or until that day.
  if (!item || (item.from && today < item.from) || (item.removedFrom && today >= item.removedFrom)) return null;
  // The term is read from the decree; past its end the exemption is shown as ended, whatever the build date.
  return today > basket.until.date ? { ...item, status: 'vencida' } : item;
}

function BasketExemption({ item, t }) {
  const STATUS = { vigente: t('vigente', 'in force'), 'por confirmar': t('por confirmar', 'to be confirmed'), vencida: t('vencida', 'ended') };
  return <div id="record-basket-exemption">
    <h3>{t('Exención de arancel de importación · canasta básica', 'Import duty exemption · basic basket')} · {STATUS[item.status] ?? item.status}</h3>
    <p>{t('IGI', 'Import duty')} <strong>{item.igi}</strong>{item.qualifier && <> · <span lang="es-MX">{item.qualifier}</span></>}{' · '}
      {t('vigente hasta el ', 'in force until ')}<time dateTime={basket.until.date}>{basket.until.date}</time>
      {' ('}{t('nota', 'note')} {basket.until.note}, {t('línea', 'line')} {basket.until.line})</p>
    <p>{DOF_NOTE.test(item.url)
      ? <a href={item.url} target="_blank" rel="noreferrer">{t('Nota en el DOF', 'Note in the Official Gazette')} {item.note}</a>
      : <span>{t('Nota DOF', 'DOF note')} {item.note}</span>}
      {' · '}{item.article}, {t('línea', 'line')} {item.line}{' · '}<time dateTime={item.published}>{item.published}</time>
      {' · '}{t('huella del texto', 'text fingerprint')} <code title={item.textSha256}>{item.textSha256.slice(0, 12)}</code></p>
    <p className="field-hint">{t(
      'No certificado. Es una medida temporal aparte: la tasa general de esta ficha no cambia. Aplica a quien cumpla el decreto 5676565 y sus modificaciones.',
      'Not certified. It is a separate temporary measure: the general rate on this page does not change. It applies to whoever meets decree 5676565 and its amendments.',
    )}</p>
  </div>;
}

export default function TradeMeasuresSection({ code, language }) {
  const measures = measuresFor(code);
  const exemption = basketExemptionFor(code);
  if (!measures.length && !exemption) return null;
  const t = (es, en) => language === 'en' ? en : es;
  return <section id="record-trade-measures" aria-labelledby="record-trade-measures-heading">
    <h2 id="record-trade-measures-heading">{t('Medidas de comercio exterior publicadas en el DOF', 'Trade measures published in the Official Gazette')}</h2>
    <p className="field-hint">{t('No certificado. Notas del DOF cuyo texto cita la fracción ', 'Not certified. Official Gazette notes whose text cites tariff fraction ')}<strong>{formatCode(String(code).slice(0, 8))}</strong>{t(
      '. Son aparte de la tasa general IGI/IGE: no se suman ni la sustituyen. La cifra, el producto exacto, el origen y la vigencia de cada medida están en la publicación oficial.',
      '. They are separate from the general IGI/IGE rate: they are not added to it or replace it. The figure, the exact product, the origin and whether each measure is in force are set by the official publication.',
    )}</p>
    {exemption && <BasketExemption item={exemption} t={t} />}
    {measures.map((m) => <div key={m.note}>
      <h3>{KIND[m.kind]?.[language === 'en' ? 1 : 0] ?? m.kind}{(m.kind === 'trade_remedy' || (m.procedure && m.procedure !== DEFAULT_PROCEDURE[m.kind])) && ` · ${m.procedure}`}{(m.relatedKinds ?? []).map((kind) => KIND[kind]?.[language === 'en' ? 1 : 0] ?? kind).map((label) => ` · ${label}`)}{m.stage && ` · ${m.stage}`}{m.origin && ` · ${m.origin}`}</h3>
      {m.scopeNote && <p className="field-hint">{language === 'en' ? (m.scopeNoteEn ?? m.scopeNote) : m.scopeNote}</p>}
      <p lang="es-MX">{m.title}</p>
      <p>{DOF_NOTE.test(m.url)
        ? <a href={m.url} target="_blank" rel="noreferrer">{t('Nota en el DOF', 'Note in the Official Gazette')} {m.note}</a>
        : <span>{t('Nota DOF', 'DOF note')} {m.note}</span>}
        {' · '}<time dateTime={m.published}>{m.published}</time>
        {m.textSha256 && <> · {t('huella del texto', 'text fingerprint')} <code title={m.textSha256}>{m.textSha256.slice(0, 12)}</code></>}</p>
    </div>)}
    <p className="field-hint">{t('Descubierto con la captura independiente del DOF de dof-diff-lab', 'Found through dof-diff-lab\'s independent capture of the Official Gazette')} ({data.period.start} – {data.period.end}). {t('Una fracción puede citarse por contexto sin que la medida la alcance.', 'A fraction may be cited for context without the measure covering it.')}</p>
  </section>;
}
