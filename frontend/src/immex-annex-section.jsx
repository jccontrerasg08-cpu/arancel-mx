import { Link } from 'react-router-dom';

import annexes from './immex-annexes.json';
import { formatCode } from './verified-examples.js';

const SNICE_SCOPE = 'https://www.snice.gob.mx/~oracle/SNICE_DOCS/BOLETIN006-ALCANCES-BOLETIN_20250829-20250829.pdf';

function Source({ source, label, revised }) {
  return <p><a href={source.url} target="_blank" rel="noreferrer">{label}</a>{' · '}
    <time dateTime={source.published}>{source.published}</time>
    {source.effectiveFrom && <> · {revised} <time dateTime={source.effectiveFrom}>{source.effectiveFrom}</time></>}
  </p>;
}

export default function ImmexAnnexSection({ code, language }) {
  const fraction = code.slice(0, 8);
  const excluded = annexes.annexI[fraction];
  const sensitive = annexes.annexII[fraction];
  if (!excluded && !sensitive) return null;

  const t = (es, en) => language === 'en' ? en : es;
  const isSugarException = excluded && ['17', '18', '21'].includes(fraction.slice(0, 2));
  const appliesFrom = t('Texto de la reforma aplicable desde', 'Amendment text applies from');

  return <section id="record-immex" aria-labelledby="record-immex-heading">
    <h2 id="record-immex-heading">{t('Anexos IMMEX', 'IMMEX annexes')}</h2>
    <p>{t('Fracción consultada', 'Tariff fraction reviewed')} <strong>{formatCode(fraction)}</strong> · {t('Fuentes revisadas', 'Sources reviewed')} <time dateTime={annexes.reviewedOn}>{annexes.reviewedOn}</time>.</p>
    {excluded && <div>
      <h3>{isSugarException
        ? t('Anexo I · Restricción con excepción', 'Annex I · Restriction with an exception')
        : t('Anexo I · Mercancía excluida', 'Annex I · Excluded goods')}</h3>
      <p lang="es-MX">{excluded}</p>
      {isSugarException
        ? <p>{t('El Anexo I conserva una excepción para las mercancías de los capítulos 17, 18 y 21 si la empresa con programa cumple el Apartado A del Anexo II.', 'Annex I retains an exception for goods in Chapters 17, 18 and 21 if the program holder complies with Section A of Annex II.')}{' '}
          <a href={SNICE_SCOPE} target="_blank" rel="noreferrer">{t('Aclaración de SNICE', 'SNICE clarification')}</a></p>
        : <p>{t('La lista restringe la importación temporal al amparo de IMMEX. Consulta el artículo 4 del Decreto para las excepciones que se publiquen por contingencia.', 'The list restricts temporary imports under IMMEX. See Article 4 of the decree for exceptions published in response to a contingency.')}</p>}
      <Source source={annexes.sources.annexI} label={t('Reforma del Anexo I en el DOF', 'Annex I amendment in the Official Gazette')} revised={appliesFrom} />
    </div>}
    {sensitive && <div>
      <h3>{t('Anexo II · Apartado', 'Annex II · Section')} {sensitive[0]}</h3>
      <p lang="es-MX">{sensitive[1]}</p>
      <p>{sensitive[0] === 'A'
        ? t('La excepción exige cumplir los requisitos de la Secretaría de Economía y excluye mercancías beneficiadas por el programa de reexportación de azúcar o uno similar, en los términos del Apartado A.', 'The exception requires compliance with Ministry of Economy requirements and excludes goods covered by the sugar re-export program or a similar program, under Section A.')
        : t('Este apartado exige revisar requisitos específicos para la importación temporal. La modalidad de servicios está restringida para estas mercancías, salvo las excepciones que establezca la Secretaría de Economía.', 'This entry requires checking specific temporary import requirements. The service modality is restricted for these goods, subject to exceptions established by the Ministry of Economy.')}</p>
      <Source source={sensitive[0] === 'G' ? annexes.sources.rule8 : annexes.sources.annexII} label={t('Publicación del apartado en el DOF', 'Section as published in the Official Gazette')} revised={appliesFrom} />
      {sensitive[0] === 'A' && <Source source={annexes.sources.sugar} label={t('Condiciones del Apartado A en el DOF', 'Section A conditions in the Official Gazette')} revised={appliesFrom} />}
      {sensitive[0] === 'C' && <Source source={annexes.sources.textile} label={t('Bajas del Apartado C en el DOF', 'Section C removals in the Official Gazette')} revised={appliesFrom} />}
    </div>}
    <p className="field-hint">{t('La coincidencia es por fracción. Confirma la descripción de tu mercancía, el régimen y las condiciones del programa autorizado.', 'This is a match by tariff fraction. Confirm the description of your goods, the customs regime and the terms of the authorized program.')}</p>
    <Link to="/wiki#immex">{t('Guía IMMEX e IMMEX 4.0', 'IMMEX and IMMEX 4.0 guide')}</Link>
  </section>;
}
