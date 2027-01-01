# Inventario y medición de las expresiones regulares que leen el DOF

Corte: 2026-12-26. Las expresiones que leen texto del DOF ya están en un solo módulo, `src/arancel_mx/domain/patterns.py`. `scripts/regex_benchmark.py` mide el antes y el después; los casos de prueba están en `tests/fixtures/regex_cases.json`.

## Inventario

### Leen texto del DOF (fracciones, NICO, tasas, fechas, referencias)

| Archivo | Función | Expresión | Uso | Cambio |
|---|---|---|---|---|
| `pipeline/dof_extract.py` | `extract` | fracción en el cuerpo | lista de fracciones mencionadas, para revisión | usa `patterns.FRACTION` |
| `scripts/extract_legal_instruments.py` | lectura de PDF | fracción en cada página | fracciones de un instrumento | usa `patterns.FRACTION` |
| `pipeline/dof_confirm.py` | `corroborate` | fracción compacta o separada | comprobar que el parser vio todas las filas | se movió a `patterns.FRACTION_COVERAGE`, **sin cambio** |
| `pipeline/dof_confirm.py` | `corroborate` | `Ex\.\|\d{1,3}(?:\.\d+)?%?` | tasa de una celda | sin cambio |
| `pipeline/dof_dates.py` | `resolve` | fecha completa | entrada en vigor y vigencia | usa `patterns.DATE` (acepta 1o., 1.°, 1º y «primero») |
| `pipeline/dof_extract.py` | `extract` | celda `\d{4}\.?\d{2}\.?\d{2}`, NICO `\d{2}` | filas de tablas HTML | sin cambio (celda completa) |
| `parsers/decrees.py` | `parse_decree_rows` | fracción, partida, guiones | filas de tablas en PDF | sin cambio (celda completa) |
| `parsers/decree_transitory.py` | lectura de transitorios | «día siguiente», «a los N días», excepciones | entrada en vigor relativa | sin cambio |
| `pipeline/dof_confirm.py` | `explicit_window` | «se modifica la tarifa», «artículo único», excepciones | decide si un decreto es simple | sin cambio |
| `pipeline/dof_extract.py` | `extract` | cuotas compensatorias, excepciones, fe de erratas, prórroga, cupos | banderas para revisión | sin cambio |
| `parsers/nom_annex.py` | anexo de NOM | fracción, NICO, NOM, numerales | anexos de NOM | sin cambio (celda completa) |
| `parsers/documents.py` | notas de la LIGIE | capítulo, sección, nota, encabezados repetidos | notas legales | sin cambio |
| `domain/normalization.py` | normalización | código numérico, tasa con `%` | normaliza códigos y tasas de la Tarifa | sin cambio |

### No leen texto del DOF

Hay otras 70 expresiones aproximadamente que validan identificadores, hashes, URLs, etiquetas o tablas Markdown del propio repositorio. Algunos ejemplos: `certification/legal_shadow.py` (hash, identificador de operación), `scripts/review_signoff.py`, `scripts/decree_second_reading.py`, `scripts/build_trade_measures.py` y `sources/*`. Quedaron fuera de esta medición.

## Medición en casos (aciertos, falsos positivos, faltantes)

Son 25 casos: 18 fragmentos literales de notas reales, con número de nota y `text_sha256` de la captura en dof-diff-lab, y 7 casos sintéticos para formas que no aparecieron en el corpus.

| Familia | Versión | Casos | Correctos | Aciertos | Falsos positivos | Faltantes |
|---|---|---:|---:|---:|---:|---:|
| fracción | antes | 15 | 14 | 7 | 1 | 0 |
| fracción | después | 15 | 15 | 7 | 0 | 0 |
| NICO | antes | 3 | 2 | 0 | 0 | 2 |
| NICO | después | 3 | 3 | 2 | 0 | 0 |
| fecha | antes | 7 | 3 | 1 | 0 | 4 |
| fecha | después | 7 | 7 | 5 | 0 | 0 |

Casos negativos que ambas versiones aciertan:
- números de página, montos, fechas con puntos o guiones, NOM;
- NICO compacto de 10 dígitos;
- subpartidas con la partida en la línea siguiente;
- monto de arancel específico (`0.01377928`);
- fracción partida por un salto de línea, que no se une y queda para revisión humana.

## Medición en el corpus

Son 9,601 notas: las capturas diarias de dof-diff-lab del 2026-09-02 al 2026-12-16, más los días de 15 decretos de la Tarifa 2022-2026 (con tarifa12, tarifa13 y tarifa14, del 2024-12-31, 2025-11-10 y 2025-12-31) y de los 3 decretos T-MEC.

| Medida | Antes | Después |
|---|---:|---:|
| Fracciones encontradas | 32,806 | 32,805 |
| Diferencias | | 1 falso positivo quitado: «clave 080.889.2533.01.00» (nota 5798199) |
| NICO reconocidos | 0 | 200 |
| «entrará en vigor el \<fecha\>» leídas | 74 | 81 |

Las 7 fechas nuevas: notas 5595803 (dos), 5676523, 5777376, 5799677, 5801266 y 5808931. Las 3 que siguen sin leerse van a revisión: años escritos en palabras (5799445, dos) y «primero de enero del año siguiente» (5724114).

## Decisiones

- **`FRACTION_COVERAGE` se queda amplia.** Cuenta códigos compactos o separados para comprobar que el parser vio todas las filas. Sus coincidencias de más llevan el decreto a revisión, nunca a una publicación. En los 15 decretos difiere de la versión estricta solo en 14 montos del decreto 5671926.
- **No se unen fracciones partidas por un salto de línea.** En las tablas del DOF el salto separa celdas; unirlas leería «8415.83.» más «84.16» como una fracción.
- **«Ex» sin punto** aparece 8 veces en tablas de decretos y sigue yendo a revisión: no se interpreta como «Ex.».

## Fuentes que faltan

Tarifa01, tarifa03, tarifa05 y tarifa08 no entran en el corpus: sus títulos no dicen «Tarifa», y este corte no los buscó por número de nota.

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Arquitectura](../architecture.md)
- [Modelo de datos](../data-model.md)
