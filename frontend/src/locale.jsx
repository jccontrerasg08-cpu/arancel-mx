import { createContext, useContext, useEffect, useMemo, useState } from 'react';

const LOCALES = {
  es: {
    navigation: { '/app': 'Explorar', '/chapters': 'Capítulos', '/changes': 'Cambios en el DOF', '/data': 'Cifras', '/learn': 'Guía para empezar', '/moa': 'Guía MOA', '/wiki': 'Wiki', '/glossary': 'Glosario', '/maps': 'Mapas del comercio', '/trade-context': 'Contexto comercial', '/trade-analytics': 'Análisis comercial', '/documentation': 'Documentación', '/trust': 'Confianza', '/records': 'Mis registros', '/releases': 'Releases', '/release-analytics': 'Análisis de releases', '/features': 'Funciones', '/community': 'Comunidad', '/trade': 'Estimador' },
    navGroups: { explore: 'Tarifa y NOM', trade: 'Simulador', data: 'Datos y cambios', learn: 'MOA y leyes', trust: 'Confianza', project: 'Proyecto' },
    header: { search: 'Búsqueda rápida', searchVerb: 'Abrir', skip: 'Saltar al contenido', open: 'Abrir menú de navegación', close: 'Cerrar menú de navegación', navigation: 'Navegación principal', language: 'Idioma de la interfaz', themeLight: 'Usar tema claro', themeDark: 'Usar tema oscuro' },
    footer: { description: 'Datos arancelarios mexicanos verificables con evidencia de release visible.' },
    home: { verified: 'verificada', title: 'La tarifa de México, abierta y comprobable', titleEmphasis: '', description: 'Las fracciones de la LIGIE y sus códigos NICO, para consultarlas tú o para que las lea un agente de IA. Cada una lleva su release, su jerarquía y su fuente oficial.', tabPeople: 'Para personas', tabAgents: 'Para agentes de IA', tabsLabel: 'Cómo consultar', agentsLead: 'Los mismos datos como archivos estáticos: JSON por capítulo, sumas SHA-256 y un índice llms.txt. Sin llave ni registro.', agentsDocs: 'Ver la documentación', mosaicLabel: 'Cada cuadro es una de las {n} fracciones de la tarifa, en el orden de sus capítulos.', mosaicHint: 'Pasa el cursor para ver el capítulo y haz clic para abrirlo.', mosaicMore: 'Ver los 97 capítulos', searchLabel: 'Busca un código o descripción', searchPlaceholder: 'p. ej. 8517.13.01 o teléfonos', submit: 'Buscar', tryWith: 'Prueba con', metrics: [['—', 'Fracciones mexicanas'], ['—', 'Códigos NICO'], ['Diario', 'verificación de release'], ['Apache-2.0', 'núcleo abierto']], startTitle: 'Elige por dónde empezar', tiles: [['Busca un código y recorre su jerarquía.', '/app', 'explore'], ['Glosario, wiki y guía MOA, con índice A–Z.', '/glossary', 'learn'], ['Cifras del arancel, releases y cambios.', '/data', 'data'], ['De dónde sale cada dato y cómo se verifica.', '/trust', 'trust']] },
  },
  en: {
    navigation: { '/app': 'Explorer', '/chapters': 'Chapters', '/changes': 'DOF changes', '/data': 'Figures', '/learn': 'Start here', '/moa': 'MOA guide', '/wiki': 'Wiki', '/glossary': 'Glossary', '/maps': 'Trade maps', '/trade-context': 'Trade context', '/trade-analytics': 'Trade analytics', '/documentation': 'Documentation', '/trust': 'Trust', '/records': 'My records', '/releases': 'Releases', '/release-analytics': 'Release analytics', '/features': 'Features', '/community': 'Community', '/trade': 'Estimator' },
    navGroups: { explore: 'Tariffs and NOMs', trade: 'Simulator', data: 'Data and changes', learn: 'MOA and laws', trust: 'Trust', project: 'Project' },
    header: { search: 'Quick search', searchVerb: 'Open', skip: 'Skip to content', open: 'Open navigation menu', close: 'Close navigation menu', navigation: 'Primary navigation', language: 'Interface language', themeLight: 'Use light theme', themeDark: 'Use dark theme' },
    footer: { description: 'Verified Mexican tariff data with visible release evidence.' },
    home: { verified: 'verified', title: 'Mexico’s tariff, open and verifiable', titleEmphasis: '', description: 'Every LIGIE tariff line and NICO code, for you to look up or for an AI agent to read. Each one carries its release, hierarchy and official source.', tabPeople: 'For people', tabAgents: 'For AI agents', tabsLabel: 'How to look it up', agentsLead: 'The same data as static files: JSON per chapter, SHA-256 sums and an llms.txt index. No key, no sign-up.', agentsDocs: 'Read the documentation', mosaicLabel: 'Each square is one of the {n} tariff lines, in the order of their chapters.', mosaicHint: 'Hover to see the chapter and click to open it.', mosaicMore: 'See the 97 chapters', searchLabel: 'Search a code or description', searchPlaceholder: 'e.g. 8517.13.01 or teléfonos', submit: 'Search', tryWith: 'Try', metrics: [['—', 'Mexican fractions'], ['—', 'NICO codes'], ['Daily', 'release checks'], ['Apache-2.0', 'open-source core']], startTitle: 'Choose where to start', tiles: [['Search a code and walk its hierarchy.', '/app', 'explore'], ['Glossary, wiki and MOA guide, with an A–Z index.', '/glossary', 'learn'], ['Tariff figures, releases and changes.', '/data', 'data'], ['Where each datum comes from and how it is verified.', '/trust', 'trust']] },
  },
};

const LocaleContext = createContext(null);

export function LocaleProvider({ children }) {
  const [language, setLanguage] = useState(() => localStorage.getItem('arancel-mx-language') || 'es');
  useEffect(() => {
    localStorage.setItem('arancel-mx-language', language);
  }, [language]);
  const value = useMemo(() => ({ language, setLanguage, copy: LOCALES[language] }), [language]);
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale() {
  const value = useContext(LocaleContext);
  if (!value) throw new Error('useLocale must be used inside LocaleProvider');
  return value;
}
