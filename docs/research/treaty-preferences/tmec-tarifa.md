# T-MEC en toda la tarifa: qué artículo del decreto aplica a cada fracción

**Estado:** borrador de investigación. Nada de esto se publica en la ficha, en `/data/v1` ni en la API, y nada está certificado. Fusionar este documento es la firma de quien revisó las filas dudosas; publicar tasas T-MEC es una decisión aparte de Juca.

**Revisor:** ____________________  **Fecha:** __________

## Fuente y método

- **Decreto:** DOF 05-09-2022 (vespertina), nota SIDOF 5663487, el mismo de la muestra de 15 fracciones (PR #513). Captura de dof-diff-lab con SHA-256 del texto `caf5d95fae2879047caeebc965b753d26302127e80acc05b87f7b704eb09e0ad`, recalculado en cada corrida.
- **Release:** `arancel_mx.csv` con SHA-256 `5544ce6ae21cd4fdd25efae4b93413ca9e2c97b34b9690c3aa7da045b97fbc90`; 8183 fracciones de 8 dígitos.
- **Regla, sin IA:** el art. 1 exenta toda mercancía originaria salvo lo indicado en el decreto; las excepciones de tasa son las fracciones listadas en los arts. 4 y 5. `scripts/tmec_tariff_layer.py` busca cada fracción en esas listas.
- **Resultado por fracción:** [`tmec-tarifa.csv`](tmec-tarifa.csv), con artículo, renglón del texto, tasa citada del decreto, observaciones y estado.
- **Fuera de alcance:** reglas de origen (art. 2), certificados textiles (art. 3), remedios y cuotas (arts. 6 y 7), regulaciones no arancelarias (art. 8) y las reglas propias de autos usados.

## Conteo

| Listas del decreto (1 = ninguna, exenta por el art. 1) | Fracciones |
|---|---:|
| 1 | 8,059 |
| 4 | 75 |
| 4 y 5 | 15 |
| 5 | 34 |
| **Total** | **8,183** |

- **Listadas en los arts. 4 o 5:** 124.
- **Dudosas:** 42. Van en la tabla de abajo y piden nota de una persona.
- **Fracciones del decreto que no existen en la release:** 0.

## Fracciones con texto tras la descripción

Texto literal de la captura (SHA-256 `caf5d95f…e0ad`). «Qué cubre» es una lectura literal por la primera palabra de ese texto, no una decisión: el estado de estas filas sigue siendo `dudosa` y lo resuelve la nota de una persona en la tabla de abajo.

| Fracción | Descripción (release) | Descripción en el decreto | Artículo | Texto tras la descripción (renglón) | Qué cubre la excepción |
|---|---|---|---|---|---|
| 0105.11.03 | Recién nacidos, de tres días o menos. | Recién nacidos, de tres días o menos. | 4 | «Únicamente cuando no necesiten alimento durante su transporte.» (25) | Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción no está listado. |
| 0207.60.03 | De pintada. | De pintada. | 4 | «Excepto sin trocear, congeladas.» (66) | Toda la fracción está en la lista del art. 4, salvo lo que nombra la observación. |
| 0210.99.99 | Los demás. | Los demás. | 4 | «Excepto vísceras o labios de bovinos, salados o salpresos.» (71) | Toda la fracción está en la lista del art. 4, salvo lo que nombra la observación. |
| 1601.00.03 | Embutidos y productos similares de carne, despojos, sangre o de insectos; preparaciones alimenticias a base de estos productos. | Embutidos y productos similares de carne, despojos, sangre o de insectos; preparaciones alimenticias a base de estos productos. | 4 | «Únicamente de gallo, gallina o pavo (gallipavo).» (156) | Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción no está listado. |
| 1602.10.02 | Preparaciones homogeneizadas. | Preparaciones homogeneizadas. | 4 | «Únicamente de gallo, gallina o pavo (gallipavo).» (159) | Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción no está listado. |
| 1602.20.02 | De hígado de cualquier animal. | De hígado de cualquier animal. | 4 | «Únicamente de gallo, gallina o pavo (gallipavo).» (162) | Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción no está listado. |
| 1901.90.04 | Preparaciones a base de productos lácteos con un contenido de sólidos lácteos superior al 10%, acondicionadas en envases para la venta al por menor cuya etiqueta contenga indicaciones para la utilización directa del producto en la preparación de alimentos o postres, por ejemplo. | Preparaciones a base de productos lácteos con un contenido de sólidos lácteos superior al 10%, acondicionadas en envases para la venta al por menor cuya etiqueta contenga indicaciones para la utilización directa del producto en la preparación de | 4 | «alimentos o postres, por ejemplo.» (187) | No parece observación: empieza en minúscula y continúa la descripción. La lista del art. 4 cubriría toda la fracción. |
| 2309.90.99 | Las demás. | Las demás. | 4 | «Únicamente alimentos preparados con un contenido de sólidos lácteos superior al 50%, en peso.» (198) | Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción no está listado. |

## Filas para revisión humana

| Fracción | Listas | Renglones | Texto tras la descripción | Estado | Correcto (persona) |
|---|---|---|---|---|---|
| 0105.11.03 | 4 | art. 4: 23 | Únicamente cuando no necesiten alimento durante su transporte. | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción va por el art. 1. |
| 0207.60.03 | 4 | art. 4: 64 | Excepto sin trocear, congeladas. | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Toda la fracción está en la lista del art. 4, salvo lo que nombra la observación. |
| 0210.99.99 | 4 | art. 4: 69 | Excepto vísceras o labios de bovinos, salados o salpresos. | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Toda la fracción está en la lista del art. 4, salvo lo que nombra la observación. |
| 0403.20.01 | 5 | art. 5: 222 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 0811.10.01 | 5 | art. 5: 228 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 0811.20.01 | 5 | art. 5: 230 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 0811.90.99 | 5 | art. 5: 232 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1601.00.03 | 4 | art. 4: 154 | Únicamente de gallo, gallina o pavo (gallipavo). | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción va por el art. 1. |
| 1602.10.02 | 4 | art. 4: 157 | Únicamente de gallo, gallina o pavo (gallipavo). | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción va por el art. 1. |
| 1602.20.02 | 4 | art. 4: 160 | Únicamente de gallo, gallina o pavo (gallipavo). | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción va por el art. 1. |
| 1703.10.01 | 5 | art. 5: 246 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1703.90.99 | 5 | art. 5: 248 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1704.10.01 | 5 | art. 5: 250 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1704.90.99 | 5 | art. 5: 252 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1806.10.99 | 5 | art. 5: 256 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1806.20.91 | 5 | art. 5: 258 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1806.31.01 | 5 | art. 5: 260 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1806.32.01 | 5 | art. 5: 262 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1806.90.99 | 5 | art. 5: 264 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1901.20.99 | 5 | art. 5: 266 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1901.90.04 | 4 | art. 4: 185 | alimentos o postres, por ejemplo. | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Correcto, la lista del art. 4 cubre toda la fracción. |
| 1901.90.99 | 5 | art. 5: 268 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1904.10.01 | 5 | art. 5: 270 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1904.20.01 | 5 | art. 5: 272 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1905.31.01 | 5 | art. 5: 274 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 1905.32.01 | 5 | art. 5: 276 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2006.00.99 | 5 | art. 5: 278 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2007.10.01 | 5 | art. 5: 280 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2007.91.01 | 5 | art. 5: 282 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2007.99.99 | 5 | art. 5: 284 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2106.90.99 | 5 | art. 5: 290 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2202.10.01 | 5 | art. 5: 292 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2202.99.99 | 5 | art. 5: 294 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2207.10.01 | 5 | art. 5: 296 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2207.20.01 | 5 | art. 5: 298 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2309.90.99 | 4 | art. 4: 196 | Únicamente alimentos preparados con un contenido de sólidos lácteos superior al 50%, en peso. | dudosa: la entrada tiene texto después de la descripción (observación que acota la excepción, o descripción partida en dos renglones) | Juca: Solo lo que nombra la observación está en la lista del art. 4; el resto de la fracción va por el art. 1. |
| 2404.91.01 | 5 | art. 5: 300 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2918.15.01 | 5 | art. 5: 302 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 2918.15.02 | 5 | art. 5: 304 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 3006.93.01 | 5 | art. 5: 306 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 3006.93.02 | 5 | art. 5: 308 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
| 3006.93.03 | 5 | art. 5: 310 | — | dudosa: el art. 5 no dice qué aplica a una mercancía de Canadá de esta fracción | Juca: Desde Canadá, o sin la declaración del Sugar Reexport Program, paga tasa general; libre solo para mercancía calificada de EE. UU. o México con esa declaración. |
