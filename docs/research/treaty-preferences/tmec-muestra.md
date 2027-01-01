# Muestra T-MEC: tasas preferenciales leídas del decreto oficial

**Estado:** borrador de investigación. Nada de esta tabla se publica en la ficha, en `/data/v1` ni en la API, y nada está certificado. Fusionar este documento es la firma de quien lo revisó; no decide publicar tasas, eso es una decisión aparte de Juca.

**Revisor:** @jccontrerasg08-cpu (fusionó el PR #513)  **Fecha:** 2026-12-26

## Para qué

Medir cuánto cuesta verificar tasas preferenciales del T-MEC contra la copia oficial del DOF, con una muestra de 15 fracciones de capítulos distintos. Así se puede decidir con datos si vale cubrir toda la tarifa. Esquema de referencia: [`treaty-preferences-spike.md`](../treaty-preferences-spike.md).

## Fuente

**Decreto vigente:** «Decreto por el que se establece la Tasa Aplicable del Impuesto General de Importación para las mercancías originarias de América del Norte», DOF 05-09-2022, edición vespertina, nota SIDOF **5663487**. URL oficial: https://dof.gob.mx/nota_detalle.php?codigo=5663487&fecha=05/09/2022

- **Copia leída:** captura de dof-diff-lab `texto-2022-09/2022-09-05.jsonl.gz`. El campo `text` tiene 18,327 caracteres y **SHA-256 `caf5d95fae2879047caeebc965b753d26302127e80acc05b87f7b704eb09e0ad`**; lo recalculé y coincide con `text_sha256`. Esta sesión no abre dof.gob.mx.
- **Ya usa la TIGIE 2022.** Sus fracciones son las de la tarifa vigente, así que no hace falta la correlación 2012→2022.
- **Vigencia** (transitorio primero, renglón 316): entra en vigor el mismo día que la LIGIE publicada el 7 de junio de 2022. Esa fecha es **2022-12-12**, según `docs/research/ligie-instrument-inventory.md`, que da su fuente.
- **Renglón** es la línea del campo `text`, contando desde 1. Los artículos 1 a 5 están en los renglones 16, 17, 18, 19 y 211; los transitorios, en el 315.
- **Listas de excepción:** el artículo 4 lista 90 fracciones y el 5, 49; son 124 distintas y 15 están en ambos. Cada fila trae fracción, descripción y, a veces, observaciones.

**Cadena de decretos** (cada uno abroga al anterior; los tres están en dof-diff-lab con su huella recalculada):

| Nota | DOF | Vigencia | SHA-256 del texto | Estado |
|---|---|---|---|---|
| 5595803 | 30-06-2020 | desde 2020-07-01 | `c9ef8526f239ca08b71dd68c3085d664591e920f3abd3a8a5c58575933bd6f3c` | abrogado por 5608713 |
| 5608713 | 24-12-2020 | — | `dc4f7bb068e92c9afeda7571b1fa37d67c5e7d0ad2d38241f1fe4ab8eafd0f24` | abrogado por 5663487 (transitorio segundo) |
| 5663487 | 05-09-2022 (vespertina) | desde la entrada en vigor de la LIGIE 2022 | `caf5d95fae2879047caeebc965b753d26302127e80acc05b87f7b704eb09e0ad` | **el que se usa aquí** |

**Cambios posteriores al 05-09-2022:** no se encontró ninguna reforma a este decreto. Es una ausencia en las fuentes revisadas, no una prueba de que no exista.

- **Histórico DOF de SNICE.** Revisé la página https://www.snice.gob.mx/cs/avi/snice/historicos.dof.html el 2026-12-26 (SHA-256 de la página descargada: `c091af704b0aa5c1145ef2e95c540f1b70c9d0c440a41ed3df9bd3274d1df283`). Lista avisos del 2020-01-21 al 2026-12-15. De este decreto solo aparecen la versión del 24-12-2020 y la del 05-09-2022, sin ninguna que las modifique.
  - Los acuerdos de tasa que sí se modifican varias veces son los de otros tratados, como el CPTPP.
  - **El índice no está completo:** no lista el decreto del 30-06-2020, que sí existe (nota 5595803, en dof-diff-lab). Que falte una reforma ahí no prueba que no exista.
- **dof-diff-lab:** en las 81 fechas capturadas desde sep-2026 ninguna nota toca este decreto.
- **La Tarifa sí cambió después de 2022** (varias notas de la LIGIE y de NICO). Eso no reforma el decreto, pero podría crear o suprimir fracciones de sus listas. Lo comprobé contra la release vigente `2026.12.26`: **las 124 fracciones de los arts. 4 y 5 y las 15 de la muestra siguen existiendo con el mismo código.**

## Cómo se llena cada fila

1. **Ubicar la fracción en el texto oficial.** El decreto de 2022 usa la misma nomenclatura que la release, así que el código se busca tal cual.
2. **Copiar la tasa tal como aparece** («Ex.», un porcentaje o una nota del artículo 4), sin reescribirla.
3. **Anotar el artículo y la ubicación.** La captura es texto, no PDF: la ubicación va como artículo y número de renglón. Si hace falta la página del PDF, se toma de la copia oficial en papel o PDF.
4. **Revisar las notas posteriores que modificaron el decreto de 2022.** La fecha «Vigente desde» es la de la última modificación que toca la fila.
5. **Llenar «Estado» y «Minutos».** «Estado» es la lectura de la IA, `limpia` o `dudosa`. No usa `corroborada`, para que ninguna fila se desbloquee sin la nota de una persona. «Minutos» es el tiempo que llevó la fila.
6. **«Captura independiente (dof-diff-lab)» la llena un script, sin IA.** `python -m scripts.treaty_capture_check` descarga la captura, comprueba su SHA-256 y busca cada fracción en las listas de los arts. 4 y 5. Escribe `coincide` si las listas donde aparece son las que dice «Artículo» y la fila cita cada renglón donde aparece; si no, escribe `difiere`.
7. **«Correcto (persona)» lo llena quien revisa, cuando hace falta.** El CI no deja fusionar mientras una fila `difiere` de la captura, o su «Estado» es `dudosa` o `discrepa`, y esa columna está vacía (`scripts/review_signoff.py`, la misma compuerta de los borradores de decreto). Hoy solo pide nota la 8703.23.02.

## Muestra

«Tasa general» es la IGI de la release verificada `2026.12.26`, solo como contexto: no es la tasa T-MEC.

| Fracción (TIGIE 2022) | Descripción (release) | Capítulo | Tasa general (release) | Tasa T-MEC (texto oficial) | Artículo | Ubicación en el texto | Vigente desde | Modificaciones posteriores | Estado | Captura independiente (dof-diff-lab) | Correcto (persona) | Minutos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0207.14.02 | Hígados | 02 | 10 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | art. 1: renglón 16; lista art. 4: renglón 38 («Hígados.») | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia: mismo código y descripción que la release | coincide: art. 4, renglón 38 |  | <1 |
| 0402.21.01 | Leche en polvo o en pastillas | 04 | 45 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | renglón 16; lista art. 4: renglón 84 («Leche en polvo o en pastillas.») | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia: mismo código y descripción | coincide: art. 4, renglón 84 |  | <1 |
| 0406.10.01 | Queso fresco (sin madurar), incluido el del lactosuero, y requesón | 04 | 45 | art. 1 (exenta) y art. 4: si proviene de Canadá o no es mercancía calificada de EE. UU., «estará sujeta a la tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna» | 1 y 4 | renglón 16; lista art. 4: renglón 116 («Queso fresco (sin madurar)…») | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia: mismo código y descripción | coincide: art. 4, renglón 116 |  | <1 |
| 0701.90.99 | Las demás | 07 | 75 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 07.01 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 0808.10.01 | Manzanas | 08 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 08.08 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 1005.90.04 | Maíz blanco (harinero) | 10 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 10.05 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 1701.99.99 | Los demás | 17 | 156 | art. 4 (Canadá o no calificada de EE. UU.): «tasa prevista en el artículo 1o. de la [LIGIE], sin reducción alguna»; art. 5 (calificada de EE. UU. o de México): «libre de arancel» con declaración escrita del exportador sobre el Sugar Reexport Program, sin ella la tasa de la LIGIE | 4 y 5 | lista art. 4: renglón 177; lista art. 5: renglón 242 («Los demás.») | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia: mismo código TIGIE 2022 y descripción; ya no depende de una correlación | coincide: art. 4, renglón 177; art. 5, renglón 242 |  | <1 |
| 2203.00.01 | Cerveza de malta | 22 | 20 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 22.03 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 3004.90.01 | Preparaciones a base de cal sodada | 30 | Ex. | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 30.04 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 3917.23.04 | De polímeros de cloruro de vinilo | 39 | 5 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 39.17 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 6109.10.03 | De algodón | 61 | 35 | «estará exenta del pago de arancel» (art. 1); si no es originaria, el art. 3 la exenta con certificado de elegibilidad (anexo 6-A) | 1 y 3 | renglones 16 y 18 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 7208.51.04 | De espesor superior a 10 mm | 72 | 35 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 72.08 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 8471.30.01 | Máquinas automáticas para tratamiento o procesamiento de datos, portátiles, de peso inferi | 84 | Ex. | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 84.71 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |
| 8703.23.02 | Usados | 87 | 50 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 87.03 no aparece en las listas de los arts. 4 y 5 | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | dudosa: el decreto la exenta si es originaria, pero los autos usados tienen reglas de importación propias fuera de este decreto (art. 8, renglón 314); no verificadas aquí | coincide: no está en las listas de los arts. 4 y 5 | Tasa correcta según el art. 1; las reglas de autos usados quedan fuera | <1 |
| 9403.60.01 | Mesas, reconocibles como diseñadas exclusivamente para dibujo o trazado (restiradores), si | 94 | 35 | «estará exenta del pago de arancel» (art. 1) | 1 | renglón 16; la partida 94.03 no aparece en las listas de los arts. 4 y 5 (el art. 3 menciona 9404.40 y 9404.90, no 9403) | 2022-12-12 (transitorio primero: entrada en vigor de la LIGIE 2022) | sin reforma encontrada en el histórico DOF de SNICE (corte 2026-12-15); la fracción sigue en la release 2026.12.26 | limpia | coincide: no está en las listas de los arts. 4 y 5 |  | <1 |

**Por qué estas fracciones:**
- Hay una por capítulo.
- Varias son agrícolas que podrían caer en el artículo 4: hígados de ave, leche en polvo, queso fresco, papa, manzana, maíz blanco y azúcar.
- Las demás son industriales que, por el artículo 1, deberían quedar exentas.
- Los autos usados (8703.23.02) sirven para probar una posible excepción.

## Informe

- **Resultado:** 14 limpias, 1 dudosa y 0 en discrepancia. La captura independiente coincide en las 15.
  - La única dudosa es 8703.23.02: los autos usados tienen reglas propias fuera de este decreto.
  - La primera versión de esta muestra se leyó del decreto de 2020, que ya no rige. Al cambiar al de 2022, la 1701.99.99 dejó de ser dudosa: ese decreto usa los mismos códigos que la release.
- **Por artículo:** 4 filas caen en las listas de excepción (hígados, leche en polvo y queso fresco en el art. 4; azúcar en los arts. 4 y 5). Las otras 11 quedan exentas por el art. 1.
- **Tiempo:** menos de 1 minuto por fracción. Es tiempo de máquina: buscar el código en el texto y ver en qué artículo cae. El tiempo de revisión de una persona está por medirse.
- **Por qué es barato:** el decreto funciona por excepción. Solo 124 fracciones distintas aparecen en los arts. 4 y 5; todo lo demás que sea originario queda exento por el art. 1.
- **Qué falta para cubrir toda la tarifa:**
  1. **Confirmar la ausencia de reformas con el DOF mismo.** SNICE no encontró ninguna, pero su índice no está completo. Quedaría cerrado con una búsqueda en el DOF, o con capturas de dof-diff-lab, del periodo sep-2022 a ago-2026.
  2. **Las demás condiciones del T-MEC**, que no son la tasa: reglas de origen (art. 2), certificado textil (art. 3) y remedios, cuotas y regulaciones no arancelarias (arts. 6 a 8). Quedan fuera de esta muestra.

## Relacionado

- [Capa T-MEC en toda la tarifa](tmec-tarifa.md)
- [Exploración de preferencias arancelarias por tratado](../treaty-preferences-spike.md)
