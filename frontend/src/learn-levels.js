// The five levels of a Mexican tariff code, read left to right. The facts come from the LIGIE text
// (DOF 2022-06-07) and from the SNICE page "LIGIE: Acerca de".
// Kept apart from the page so scripts/route-text.mjs can write the same text into learn.html for readers
// without JavaScript.
export const LEVELS = [
  { digits: '85', size: 2, es: ['Capítulo', 'Agrupa las mercancías por su naturaleza. El 85 reúne las máquinas, aparatos y material eléctrico.'], en: ['Chapter', 'Groups goods by their nature. Chapter 85 holds electrical machinery, apparatus and equipment.'] },
  { digits: '17', size: 4, es: ['Partida', 'Cuatro dígitos. La 85.17 es la de teléfonos, incluidos los teléfonos inteligentes, y otros aparatos de comunicación.'], en: ['Heading', 'Four digits. Heading 85.17 covers telephones, smartphones included, and other communication apparatus.'] },
  { digits: '13', size: 6, es: ['Subpartida', 'Seis dígitos: el nivel del Sistema Armonizado, la nomenclatura internacional que comparten los países. La 85.17.13 son los teléfonos inteligentes.'], en: ['Subheading', 'Six digits: the Harmonized System level, the international nomenclature countries share. 85.17.13 is smartphones.'] },
  { digits: '01', size: 8, es: ['Fracción arancelaria', 'Ocho dígitos: el nivel propio de México, donde la Tarifa fija el IGI y el IGE de la mercancía.'], en: ['Tariff fraction', 'Eight digits: Mexico’s own level, where the Tariff sets the import (IGI) and export (IGE) rates.'] },
  { digits: 'NN', size: 10, es: ['NICO', 'Diez dígitos: el número de identificación comercial que publica la Secretaría de Economía para afinar la fracción. Aquí se muestra como NN porque cambia con cada fracción.'], en: ['NICO', 'Ten digits: the trade identification number the Ministry of Economy publishes to refine a fraction. Shown as NN because it differs for each fraction.'] },
];
