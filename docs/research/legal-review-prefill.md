# Lista de la fase 02 prellenada con tres lecturas

Generada con `python -m scripts.legal_review_prefill`. Compara, fila por fila, tres lecturas independientes de cada decreto:

1. el **extractor** local, que lee el texto del PDF;
2. una **segunda lectura** transcrita de la imagen de cada página, sin usar el texto del extractor ([método y datos](legal-review-second-reading.json));
3. el IGI y el IGE de la **primera release publicada después** del decreto.

**Resultado:** 20 filas corroboradas, 0 discrepan y 0 dudosas. Quedan 0 filas para revisión fila por fila.

## Qué cubre esto y qué no

- «Corroborada» significa que tres lecturas hechas por métodos distintos coinciden. Reduce lo que la persona revisa primero; **no certifica** la fila.
- La segunda lectura la hizo un modelo de lenguaje a partir de imágenes. Un modelo de lenguaje no es autoridad jurídica en este proyecto, y la fase 02 exige una anotación humana independiente y firmada. Esta lista no la sustituye.
- La release posterior no es independiente del todo: el pipeline pudo haberse alimentado del mismo DOF. Corrobora el valor, no la lectura.
- Las tres lecturas no prueban que el decreto no tenga más tablas o anexos, ni interpretan transitorios, vigencias o notas. Eso sigue siendo de la persona.
- Nada aquí cambia datos, flujos ni compuertas: `publishable` y `release_gate_passed` siguen en `false`.

**Revisor:** @jccontrerasg08-cpu (fusionó el PR #563)  **Fecha:** 2026-12-29

## LIGIE_2022_ref01_21jul25.pdf

- Publicación en el DOF: 2025-07-21 · release posterior comparada: `data-2026.08.11`
- Filas: extractor 11, segunda lectura 11
- Transitorio (pág. 2, segunda lectura): «Único. El presente Decreto entrará en vigor a los 180 días de su publicación en el Diario Oficial de la Federación.»
- Otros cambios del decreto que no son filas de la tabla: Artículo Único (pág. 1): además de reformar y adicionar los códigos, adiciona una nota 4 al Capítulo 03; no es una fila de la tabla.

| # | Estado | Cita de la segunda lectura (pág.: fracción · descripción · unidad · IGI · IGE) | Motivo | Correcto (persona) |
|---|---|---|---|---|
| 1 | corroborada | pág. 2: 0301.99.01 · Depredadores, en sus estados de alevines, juveniles, adultos y material reproductivo (germoplasma). · Prohibida · Prohibida · Prohibida | — | ☑ |
| 2 | corroborada | pág. 2: 0302.89.01 · Totoabas en vida libre. · Kg · 15 · Prohibida | — | ☑ |
| 3 | corroborada | pág. 2: 0302.89.02 · Totoabas de manejo intensivo · Kg · 15 · Ex | — | ☑ |
| 4 | corroborada | pág. 2: 0302.99.03 · De Totoabas en vida libre. · Kg · 15 · Prohibida | — | ☑ |
| 5 | corroborada | pág. 2: 0302.99.04 · Totoabas de manejo intensivo (excluyendo huevas y lechas) · Kg · 15 · Ex | — | ☑ |
| 6 | corroborada | pág. 2: 0303.89.01 · Totoabas en vida libre. · Kg · 15 · Prohibida | — | ☑ |
| 7 | corroborada | pág. 2: 0303.89.02 · Totoabas de manejo intensivo · Kg · 15 · Ex | — | ☑ |
| 8 | corroborada | pág. 2: 0303.99.03 · De Totoabas en vida libre. · Kg · 15 · Prohibida | — | ☑ |
| 9 | corroborada | pág. 2: 0303.99.04 · De Totoabas de manejo intensivo (excluyendo huevas y lechas) · Kg · 15 · Ex | — | ☑ |
| 10 | corroborada | pág. 2: 0304.89.01 · Totoabas en vida libre · Kg · 15 · Prohibida | — | ☑ |
| 11 | corroborada | pág. 2: 0304.89.02 · Totoabas de manejo intensivo · Kg · 15 · Ex | — | ☑ |

## LIGIE_2022_tarifa13_10nov25.pdf

- Publicación en el DOF: 2025-11-10 · release posterior comparada: `data-2026.08.11`
- Filas: extractor 8, segunda lectura 8
- Transitorio (pág. 2, segunda lectura): «Único. El presente decreto entra en vigor al día siguiente de su publicación en el Diario Oficial de la Federación.»

| # | Estado | Cita de la segunda lectura (pág.: fracción · descripción · unidad · IGI · IGE) | Motivo | Correcto (persona) |
|---|---|---|---|---|
| 1 | corroborada | pág. 2: 1701.12.05 · De remolacha. · Kg · 156 · Ex. | — | ☑ |
| 2 | corroborada | pág. 2: 1701.13.01 · Azúcar de caña mencionado en la Nota 2 de subpartida de este Capítulo. · Kg · 156 · Ex. | — | ☑ |
| 3 | corroborada | pág. 2: 1701.14.91 · Los demás azúcares de caña. · Kg · 156 · Ex. | — | ☑ |
| 4 | corroborada | pág. 2: 1701.91.04 · Con adición de aromatizante o colorante. · Kg · 156 · Ex. | — | ☑ |
| 5 | corroborada | pág. 2: 1701.99.99 · Los demás. · Kg · 156 · Ex. | — | ☑ |
| 6 | corroborada | pág. 2: 1702.90.01 · Azúcar líquida refinada y azúcar invertido. · Kg · 210.44 · Ex. | — | ☑ |
| 7 | corroborada | pág. 2: 1806.10.01 · Con un contenido de azúcar superior o igual al 90%, en peso. · Kg · 156 · Ex. | — | ☑ |
| 8 | corroborada | pág. 2: 2106.90.05 · Jarabes aromatizados o con adición de colorantes. · Kg · 156 · Ex. | — | ☑ |

## LIGIE_2022_tarifa16_13oct26.pdf

- Publicación en el DOF: 2026-10-13 · release posterior comparada: `data-2026.10.19`
- Filas: extractor 1, segunda lectura 1
- Transitorio (pág. 2, segunda lectura): «ÚNICO. El presente decreto entra en vigor al día siguiente de su publicación en el Diario Oficial de la Federación y tendrá una vigencia de cinco años contados a partir de su entrada en vigor.»
- Otros cambios del decreto que no son filas de la tabla: Artículo Único: modifica temporalmente el arancel a la importación.

| # | Estado | Cita de la segunda lectura (pág.: fracción · descripción · unidad · IGI · IGE) | Motivo | Correcto (persona) |
|---|---|---|---|---|
| 1 | corroborada | pág. 2: 9803.00.01 · Partes y componentes para el ensamble de automóviles cuando se trate de empresas de la industria automotriz terminal que cuenten con autorización de depósito fiscal para ensamble y fabricación de vehículos conforme a la Ley Aduanera, siempre que se ajusten a los lineamientos que establezca la Secretaría de Economía. · Kg · Ex. · Ex. | — | ☑ |

## Relacionado

- [Lista en blanco de la fase 02](legal-review-checklist.md)
- [Decretos de prueba frente a las releases](decree-snapshot-check.md)
- [Estado de la automatización jurídica](../roadmap/legal-automation-status.md)
