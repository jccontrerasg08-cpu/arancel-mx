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
- **Pendiente:** la captura de esa fecha todavía no existe. dof-diff-lab la subirá con su PR #18 (corrida manual del historial para el 2020-06-30). Hasta entonces **ninguna fila tiene tasa**.

## Cómo se llena cada fila

1. **Ubicar la fracción en el texto oficial.** El decreto de 2020 usa la nomenclatura de la TIGIE de 2012; la tarifa vigente es la de 2022. Si el código cambió, se anota la fracción de 2020 que le corresponde y la tabla de correlación usada.
2. **Copiar la tasa tal como aparece** («Ex.», un porcentaje o una nota del artículo 4), sin reescribirla.
3. **Anotar el artículo y la ubicación.** La captura es texto, no PDF: la ubicación va como artículo y número de renglón. Si hace falta la página del PDF, se toma de la copia oficial en papel o PDF.
4. **Revisar las notas posteriores que modificaron el decreto** (por ejemplo, las que lo adecuaron a la TIGIE de 2022). La fecha «Vigente desde» es la de la última modificación que toca la fila.
5. **Llenar «Estado» y «Minutos».** «Estado» queda en `corroborada`, `dudosa` o `discrepa`; «Minutos» es el tiempo que llevó la fila.
6. **«Correcto (persona)» lo llena quien revisa.** Mientras una fila no esté `corroborada` y esa columna esté vacía, el CI no deja fusionar (`scripts/review_signoff.py`, la misma compuerta de los borradores de decreto).

## Muestra

«Tasa general» es la IGI de la release verificada `2026.12.26`, solo como contexto: no es la tasa T-MEC.

| Fracción (TIGIE 2022) | Descripción (release) | Capítulo | Tasa general (release) | Tasa T-MEC (texto oficial) | Artículo | Ubicación en el texto | Vigente desde | Modificaciones posteriores | Estado | Correcto (persona) | Minutos |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0207.14.02 | Hígados | 02 | 10 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 0402.21.01 | Leche en polvo o en pastillas | 04 | 45 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 0406.10.01 | Queso fresco (sin madurar), incluido el del lactosuero, y requesón | 04 | 45 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 0701.90.99 | Las demás | 07 | 75 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 0808.10.01 | Manzanas | 08 | 20 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 1005.90.04 | Maíz blanco (harinero) | 10 | 20 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 1701.99.99 | Los demás | 17 | 156 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 2203.00.01 | Cerveza de malta | 22 | 20 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 3004.90.01 | Preparaciones a base de cal sodada | 30 | Ex. |  |  |  |  |  | pendiente de texto oficial |  |  |
| 3917.23.04 | De polímeros de cloruro de vinilo | 39 | 5 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 6109.10.03 | De algodón | 61 | 35 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 7208.51.04 | De espesor superior a 10 mm | 72 | 35 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 8471.30.01 | Máquinas automáticas para tratamiento o procesamiento de datos, portátiles, de peso inferi | 84 | Ex. |  |  |  |  |  | pendiente de texto oficial |  |  |
| 8703.23.02 | Usados | 87 | 50 |  |  |  |  |  | pendiente de texto oficial |  |  |
| 9403.60.01 | Mesas, reconocibles como diseñadas exclusivamente para dibujo o trazado (restiradores), si | 94 | 35 |  |  |  |  |  | pendiente de texto oficial |  |  |

**Por qué estas fracciones:**
- Hay una por capítulo.
- Varias son agrícolas que podrían caer en el artículo 4: hígados de ave, leche en polvo, queso fresco, papa, manzana, maíz blanco y azúcar.
- Las demás son industriales que, por el artículo 1, deberían quedar exentas.
- Los autos usados (8703.23.02) sirven para probar una posible excepción.

## Informe (se llena al terminar)

- Fracciones limpias, dudosas y en discrepancia:
- Tiempo medio por fracción:
- Qué haría falta para cubrir toda la tarifa (unas 12,000 fracciones):
