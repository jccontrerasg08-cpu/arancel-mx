# Muestra T-MEC: tasas preferenciales leídas del decreto oficial

**Estado:** borrador de investigación. Nada de esta tabla se publica en la ficha, en `/data/v1` ni en la API, y nada está certificado. Fusionar este documento es la firma de quien lo revisó; no decide publicar tasas, eso es una decisión aparte de Juca.

**Revisor:** ____________________  **Fecha:** __________

## Para qué

Medir cuánto cuesta verificar tasas preferenciales del T-MEC contra la copia oficial del DOF, con una muestra de 15 fracciones de capítulos distintos. Así se puede decidir con datos si vale cubrir toda la tarifa. Esquema de referencia: [`treaty-preferences-spike.md`](../treaty-preferences-spike.md).

## Fuente

- **Decreto por el que se establece la Tasa Aplicable del Impuesto General de Importación para las mercancías originarias de América del Norte.** DOF 30-06-2020, edición matutina, sección primera. Nota SIDOF 5595803.
- **Copia leída:** el texto de esa nota en la captura de dof-diff-lab (`texto-2020-06/2020-06-30.jsonl.gz`, campo `text_sha256`). Esta sesión no abre dof.gob.mx.
- **Estructura del decreto, según el encargo** (se confirma al leer el texto):
  - el artículo 1 exenta las mercancías originarias, salvo lo indicado;
  - el artículo 4 lista fracciones agrícolas que no tienen reducción si vienen de Canadá o no califican como de EE. UU.
- **Captura leída:** `texto-2020-06/2020-06-30.jsonl.gz` de dof-diff-lab (su PR #18, corrida manual). La nota 5595803 tiene 19,117 caracteres y **SHA-256 `c9ef8526f239ca08b71dd68c3085d664591e920f3abd3a8a5c58575933bd6f3c`**; lo recalculé sobre el campo `text` y coincide con `text_sha256`. URL oficial: https://dof.gob.mx/nota_detalle.php?codigo=5595803&fecha=30/06/2020
- **Renglón** es el número de línea del campo `text` partido por saltos de línea, contando desde 1. El artículo 1 está en el renglón 12, el 4 en el 15, el 5 en el 260 y los transitorios en el 380.
- **El texto confirma la estructura del encargo.** Además:
  - el artículo 5 lista fracciones de azúcar y sus derivados, libres de arancel solo con la declaración del exportador sobre el Sugar Reexport Program;
  - el artículo 3 exenta textiles no originarios que tengan certificado de elegibilidad;
  - el decreto entra en vigor el 1o. de julio de 2020 y abroga el decreto de 2003.

## Cómo se llena cada fila

1. **Ubicar la fracción en el texto oficial.** El decreto de 2020 usa la nomenclatura de la TIGIE de 2012; la tarifa vigente es la de 2022. Si el código cambió, se anota la fracción de 2020 que le corresponde y la tabla de correlación usada.
2. **Copiar la tasa tal como aparece** («Ex.», un porcentaje o una nota del artículo 4), sin reescribirla.
3. **Anotar el artículo y la ubicación.** La captura es texto, no PDF: la ubicación va como artículo y número de renglón. Si hace falta la página del PDF, se toma de la copia oficial en papel o PDF.
4. **Revisar las notas posteriores que modificaron el decreto** (por ejemplo, las que lo adecuaron a la TIGIE de 2022). La fecha «Vigente desde» es la de la última modificación que toca la fila.
5. **Llenar «Estado» y «Minutos».** «Estado» es la lectura de la IA, `limpia` o `dudosa`. No usa `corroborada`, para que ninguna fila se desbloquee sin la nota de una persona. «Minutos» es el tiempo que llevó la fila.
6. **«Correcto (persona)» lo llena quien revisa.** Mientras una fila no esté `corroborada` y esa columna esté vacía, el CI no deja fusionar (`scripts/review_signoff.py`, la misma compuerta de los borradores de decreto).

## Muestra

«Tasa general» es la IGI de la release verificada `2026.12.26`, solo como contexto: no es la tasa T-MEC.

| Fracción (TIGIE 2022) | Descripción (release) | Capítulo | Tasa general (release) | Tasa T-MEC (texto oficial) | Artículo | Ubicación en el texto | Vigente desde | Modificaciones posteriores | Estado | Correcto (persona) | Minutos |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0207.14.02 | Hígados | 02 | 10 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | art. 1: renglón 12; lista art. 4: renglón 40 («Hígados.») | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: mismo código y descripción en el decreto y en la release; correlación oficial 2012→2022 no consultada |  | <1 |
| 0402.21.01 | Leche en polvo o en pastillas | 04 | 45 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | renglón 12; lista art. 4: renglón 108 («Leche en polvo o en pastillas.») | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: mismo código y descripción; correlación oficial no consultada |  | <1 |
| 0406.10.01 | Queso fresco (sin madurar), incluido el del lactosuero, y requesón | 04 | 45 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | renglón 12; lista art. 4: renglón 142 («Queso fresco (sin madurar)…») | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: mismo código y descripción; correlación oficial no consultada |  | <1 |
| 0701.90.99 | Las demás | 07 | 75 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; la partida 07.01 no aparece en las listas de los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: la exención del art. 1 aplica «independientemente de su clasificación» |  | <1 |
| 0808.10.01 | Manzanas | 08 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; la partida 08.08 no aparece en los arts. 4 y 5 (solo 08.11) | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 1005.90.04 | Maíz blanco (harinero) | 10 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; la partida 10.05 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 1701.99.99 | Los demás | 17 | 156 | art. 4 (Canadá o no calificada de EE. UU.): «tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna»; art. 5 (calificada de EE. UU. o de México): «libre de arancel» con declaración escrita del exportador sobre el Sugar Reexport Program, sin ella la tasa de la LIGIE | 4 y 5 | lista art. 4: renglón 226; lista art. 5: renglón 299 («Los demás.») | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | dudosa: «Los demás» es genérico: sin la correlación oficial no se puede asegurar que la 1701.99.99 de 2012 cubra lo mismo que la de 2022 |  | <1 |
| 2203.00.01 | Cerveza de malta | 22 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; el art. 5 lista 22.02 y 22.07, no 22.03 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 3004.90.01 | Preparaciones a base de cal sodada | 30 | Ex. | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 30 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 3917.23.04 | De polímeros de cloruro de vinilo | 39 | 5 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 39 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 6109.10.03 | De algodón | 61 | 35 | «estará exenta del pago de arancel» (art. 1); si no es originaria, el art. 3 la exenta con certificado de elegibilidad (Anexo 6-A) | 1 y 3 | renglones 12 y 14 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 7208.51.04 | De espesor superior a 10 mm | 72 | 35 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 72 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 8471.30.01 | Máquinas automáticas para tratamiento o procesamiento de datos, portátiles, de peso inferi | 84 | Ex. | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 84 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |
| 8703.23.02 | Usados | 87 | 50 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 87 no aparece en los arts. 4 y 5 | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | dudosa: el decreto la exenta si es originaria, pero los autos usados tienen reglas de importación propias fuera de este decreto (art. 8); no verificadas aquí |  | <1 |
| 9403.60.01 | Mesas, reconocibles como diseñadas exclusivamente para dibujo o trazado (restiradores), si | 94 | 35 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 12; capítulo 94 no aparece en los arts. 4 y 5 (el art. 3 menciona 9404.90, no 9403) | 2020-07-01 (transitorio primero) | pendiente: notas 2020–2026 no capturadas | limpia: idem |  | <1 |

**Por qué estas fracciones:**
- Hay una por capítulo.
- Varias son agrícolas que podrían caer en el artículo 4: hígados de ave, leche en polvo, queso fresco, papa, manzana, maíz blanco y azúcar.
- Las demás son industriales que, por el artículo 1, deberían quedar exentas.
- Los autos usados (8703.23.02) sirven para probar una posible excepción.

## Informe (se llena al terminar)

- **Resultado:** 13 limpias, 2 dudosas y 0 en discrepancia.
  - Dudosa 1701.99.99: «Los demás» es genérico y falta la correlación oficial.
  - Dudosa 8703.23.02: los autos usados tienen reglas propias fuera de este decreto.
- **Tiempo:** menos de 1 minuto por fracción. Es tiempo de máquina: buscar el código en el texto y ver en qué artículo cae. No es el tiempo de revisión de una persona, que está por medirse.
- **Por qué es rápido:** el decreto funciona por excepción. El artículo 1 exenta todo lo originario; solo 158 fracciones distintas aparecen en los artículos 4 y 5 (121 en el 4 y 57 en el 5; 20 están en ambos), y la mayoría de las 12,000 fracciones de la tarifa cae en el artículo 1.
- **Qué falta para cubrir toda la tarifa:**
  1. **Modificaciones del decreto de 2020 a la fecha** (por ejemplo, la adecuación a la TIGIE 2022). No están en dof-diff-lab: su historial va del 1-sep-2026 hacia atrás. Sin ellas, «Vigente desde» y las listas de los artículos 4 y 5 pueden estar desactualizadas; por eso la columna «Modificaciones posteriores» dice *pendiente* en las 15 filas.
  2. **Correlación oficial TIGIE 2012 → 2022** para las fracciones de los artículos 4 y 5.
  3. **Las demás condiciones del T-MEC**, que no son la tasa: reglas de origen (art. 2), certificado de elegibilidad textil (art. 3) y remedios, cuotas y regulaciones no arancelarias (arts. 6 a 8). Quedan fuera de esta muestra.
