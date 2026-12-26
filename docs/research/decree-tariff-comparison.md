# Decretos de la Tarifa 2022-2026 frente a la tarifa publicada

**Estado: borrador para revisión humana.** Este informe no cambia ninguna tasa publicada. Lo genera `scripts/decree_tariff_comparison.py` a partir del texto oficial de cada nota del DOF capturado en dof-diff-lab (releases `texto-AAAA-MM`, campos `text` y `text_sha256`) y de la release `data-2026.12.26`.

## Resumen

- **16 notas revisadas.** 13 tienen tablas de tasas que se leyeron; 5712635 solo prorroga la canasta básica; 5724097 y 5783297 son aranceles-cupo. Sus tablas suman **1,766 fracciones**.
- **1,651 coinciden** con la última modificación vigente al 2026-12-26, y **0 difieren** con vigencia cierta.
- **88 difieren, pero su vigencia está por confirmar:**
  - 87 son de la canasta básica: 86 del decreto 5676565 y la tilapia que agregó 5689268. El decreto fija «Ex.» y la release publica la tasa general.
  - 1 es la 3002.41.06 (artículo Quinto de 5671926), vigente hasta que se declare terminada la contingencia por COVID-19.
- **19 van a revisión humana:**
  - 9 filas de la canasta tienen una acotación que limita la exención a parte de la fracción («Únicamente sardina», «Únicamente pan de caja»…).
  - 5 filas de la reforma de la totoaba (5763398) traen «Ex» sin punto.
  - 5 fracciones aparecen a la vez en la reforma de 2026 (5777376), que está vigente, y en la canasta, cuya vigencia está por confirmar.
- **8 fracciones** solo las tocaron decretos ya vencidos o derogados, así que su tasa vigente viene de la LIGIE 2022 original. Ese texto no está en las capturas (5654292 trae una sola línea).

## Cómo se decide

1. Por cada nota se leyeron a mano los encabezados de artículo y los transitorios: qué artículos cambian tasas de la Tarifa, desde cuándo y hasta cuándo, y qué artículos quitan fracciones de listas anteriores. Eso quedó en la tabla `ARTICLES` del script, con el número de línea del texto.
2. **No se leen** los artículos que cambian otros instrumentos (IMMEX, PROSEC, región fronteriza, Chetumal, vehículos usados), descripciones o aranceles-cupo.
3. El script lee las filas (fracción, unidad, IGI, IGE) de esas líneas y, por fracción, toma la última modificación vigente al corte.
   - Cuando una modificación temporal ya venció, cuenta la anterior que siga vigente.
   - Una tasa solo se compara si el texto da exactamente un IGI y un IGE simples («Ex.», «Prohibida» o un número). Todo lo demás va a revisión.
4. Antes de leer cada nota se comprueba que el SHA-256 de su texto coincida con su `text_sha256`.

## Qué queda abierto

- **Canasta básica.** El decreto 5676565 dice que «se modifican temporalmente los aranceles de las fracciones arancelarias de la Tarifa». El inventario de instrumentos (`ligie-instrument-inventory.md`) la trata como una exención aparte, igual que los aranceles-cupo, y por eso la release publica la tasa general. Además faltan las prórrogas de 2024-12-31 y 2025-12-31 en las capturas. Decidir si la release debe mostrar esta exención, y cómo, le toca a una persona.
- **Contingencia por COVID-19 (3002.41.06).** Falta la cita del instrumento que la dio por terminada.
- **Decretos sin texto capturado.** tarifa12 (2024-12-31), tarifa13 (2025-11-10, azúcar) y tarifa14 (2025-12-31) no están en dof-diff-lab. Tampoco está el texto de la LIGIE 2022 original. Las fracciones que solo dependen de ellos no se pueden comparar aquí.
- **Escalonamientos y cupos.** El escalonamiento del acero de 5671926 (artículo Segundo, transitorio SEGUNDO) quedó derogado por 5698661 y no se evalúa. Las tasas de cupo (Décimo Tercero a Décimo Quinto, 5724097, 5783297) no se comparan.

## Cómo repetirlo

```sh
python scripts/decree_tariff_comparison.py \
  --captures <capturas AAAA-MM-DD.jsonl.gz de dof-diff-lab> \
  --csv arancel_mx.csv --as-of 2026-12-26
```

Capturas usadas: 2022-11-18, 2023-01-06, 2023-01-16, 2023-05-18, 2023-06-23, 2023-08-15, 2023-12-27, 2024-04-22, 2024-05-08, 2024-12-19, 2025-07-21, 2025-12-29, 2026-03-26, 2026-04-23 y 2026-10-13.

## Resultado generado

Corte: 2026-12-26. Release comparada: `arancel_mx.csv` con sha256 `5544ce6ae21cd4fdd25efae4b93413ca9e2c97b34b9690c3aa7da045b97fbc90`.

## Artículos leídos

| Nota | Fecha DOF | Artículo | Líneas | Filas | Estado al corte | Base |
|---|---|---|---|---:|---|---|
| 5671926 | 2022-11-18 | Segundo | 86–656 | 112 | vencido | derogado por el transitorio Segundo de 5698661 (L2002) desde el 2023-08-16 |
| 5671926 | 2022-11-18 | Tercero | 657–1122 | 91 | vencido | derogado por el transitorio Segundo de 5698661 (L2002) |
| 5671926 | 2022-11-18 | Cuarto | 1123–1158 | 5 | vencido | transitorio CUARTO (L21595): hasta el 30 de septiembre de 2024 |
| 5671926 | 2022-11-18 | Quinto | 1159–1180 | 2 | por confirmar | transitorio QUINTO (L21596): hasta el instrumento que declare terminada la contingencia por COVID-19 |
| 5677205 | 2023-01-16 | Único | 12–29 | 1 | vencido | transitorio ÚNICO (L30): hasta el 30 de junio de 2023; abrogado por 5693309 |
| 5676565 | 2023-01-06 | Primero (canasta básica) | 24–673 | 105 | por confirmar | transitorio Primero (L882), reformado por 5712635 (L12): hasta el 31 de diciembre de 2024; las prórrogas posteriores no están en las capturas |
| 5689268 | 2023-05-18 | Único, I (adiciona a la canasta básica) | 15–28 | 1 | por confirmar | sigue la vigencia del decreto 5676565 |
| 5689268 | 2023-05-18 | Único, II (quita de la canasta básica) | 29–66 | 5 | quita | L29: «Se eliminan las siguientes fracciones arancelarias» |
| 5693309 | 2023-06-23 | Primero (quita de la canasta básica) | 16–16 | 1 | quita | L16: «Se elimina la fracción arancelaria 1005.90.04» |
| 5693309 | 2023-06-23 | Segundo | 17–32 | 1 | vencido | transitorio Primero (L33): hasta el 31 de diciembre de 2023 |
| 5698661 | 2023-08-15 | Único | 26–1999 | 392 | vencido | transitorio Primero (L2000): hasta el 31 de julio de 2025; abrogado por 5724207 (L2752) |
| 5724207 | 2024-04-22 | Único | 21–2750 | 544 | vencido | transitorio Primero (L2751): dos años desde el 2024-04-23 |
| 5725965 | 2024-05-08 | Primero (quita de 5724207) | 17–17 | 2 | quita | L17: «Se suprimen … las fracciones arancelarias 7601.10.02 y 7601.20.02» |
| 5725965 | 2024-05-08 | Segundo | 18–31 | 1 | vigente | sin plazo; transitorio Único (L34) |
| 5745788 | 2024-12-19 | Primero | 24–808 | 155 | vencido | L24: «temporalmente, hasta el 23 de abril de 2026» |
| 5777376 | 2025-12-29 | Único (reforma a la ley) | 8–7334 | 1463 | vigente | transitorio Primero (L7335): en vigor el primero de enero de 2026; sin plazo |
| 5763398 | 2025-07-21 | Único (reforma a la ley) | 8–127 | 11 | vigente | transitorio Único (L128): a los 180 días de su publicación; sin plazo |
| 5785818 | 2026-04-23 | Primero | 19–952 | 185 | vigente | sin plazo; transitorio Único (L1018) |
| 5800977 | 2026-10-13 | Único | 24–38 | 1 | vigente | transitorio ÚNICO (L39): cinco años desde el 2026-10-14 |

Hash del texto de cada nota (`text_sha256`):

- 5671926: `e22d02b5b3b75c13ed979f150b14d64fe1ca245fa2f14bfb8e0f63b907a3053d`
- 5676565: `e65110d80eb10ef141a2645acc441abd13080d978c8c94fd97128f5041dbcfa6`
- 5677205: `bd7e4d4e06f258f3bf6118174d3f5db9429ce3dde1154a6ca1d55250696e15a0`
- 5689268: `4e11669d644d01131bcd4b64d8ad1dd419009077648346ade30d2d7a31f9e961`
- 5693309: `e35b040f51e08e0d09406ac11dafefb19f979efaa797e4053a3faa2246e165fb`
- 5698661: `9818dcecf1179fff668d4dcd2df6f24d11fa9592934ea6d18cb70b0736943c35`
- 5724207: `ac4c80c2fbbb7b66cab52b1c8cc4f23ae11acbe5debcebb2247391ffedd29280`
- 5725965: `1e993f768a94a4d4ea94189b9f67234d0c82f0ccf6d580f5da0d08a33dbf134c`
- 5745788: `c3242bd1f38ca2e609f813b5ad9da2fb3932fe6c76d3103ec22ae865b03d2bea`
- 5763398: `b5a68d6359c9fa46f98210ac134f32cf86e026163c41664efae68f110d084a69`
- 5777376: `6cc922282604d4be83389fb4001d96ba96cb2a0b858730c1a18302184d3bd232`
- 5785818: `496a0e6cd29763853fcb62e536f6ab1f977340b3ff7122ec9529f8b223cc3484`
- 5800977: `a27850b511ef93eb672f21ff2b6555b2c5b7f402cf6add4113531cf6423eb3c2`

## Resultado por fracción

| Resultado | Fracciones |
|---|---:|
| coincide | 1651 |
| difiere | 0 |
| coincide (vigencia por confirmar) | 0 |
| difiere (vigencia por confirmar) | 88 |
| revisión | 19 |
| sin modificación vigente | 8 |

### Difiere (vigencia por confirmar) (88)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 01022999 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L35, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02011001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L42, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02012091 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L47, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02013001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L52, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02021001 | 25 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L59, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02022091 | 25 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L64, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02023001 | 25 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L69, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02031101 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L76, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02031201 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L81, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02031999 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L86, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02032101 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L91, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02032201 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L96, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02032999 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L101, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02071101 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L108, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02071201 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L113, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02071304 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L118, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02071499 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L123, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02072401 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L128, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02072501 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L133, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02072603 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L138, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 02072799 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L143, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03024301 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L150, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03032301 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L157, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03035301 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L162, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03043101 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L169, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03046101 | 15 / Ex. | 5689268 (2023-05-18, Único, I (adiciona a la canasta básica), L24, sha256 4e11669d644d…): Ex. / Ex. |  |
| 04011002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L176, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04012002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L181, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04014002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L186, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04015002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L191, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04021001 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L198, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04021099 | AMX (10%+0.36 Dls por Kg de azúcar) / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L203, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04022101 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L208, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04022199 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L213, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 04022999 | AMX (20%+0.36 Dls por Kg de azúcar) / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L218, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07019099 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L233, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07020003 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L240, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07032002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L253, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07051101 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L260, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07051999 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L265, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07052999 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L270, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07061001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L277, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07096099 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L284, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07097001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L289, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07101001 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L296, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07108001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L301, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07122001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L308, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133101 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L315, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133201 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L320, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133399 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L325, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133401 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L330, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133501 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L335, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07133999 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L340, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07134001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L345, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08051001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L352, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08055003 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L357, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08081001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L364, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08083001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L369, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08133001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L376, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 09042102 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L383, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 09042202 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L388, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 10061099 | 9 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L425, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 10079002 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L438, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 11022001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L452, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 11081201 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L459, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 15079099 | 5 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L466, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 15121999 | 5 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L473, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 15152999 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L480, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 16010003 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L487, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19021101 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L514, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19021999 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L519, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19023091 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L524, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20021001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L545, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20041001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L552, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20052001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L559, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 21031001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L566, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 21032002 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L571, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 21041001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L578, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23011002 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L585, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23024091 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L592, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23031001 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L599, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23091001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L606, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 30024106 | 5 / Ex. | 5671926 (2022-11-18, Quinto, L1170, sha256 e22d02b5b3b7…): Ex. / Ex. |  |
| 33072001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L613, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 38085901 | 5 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L628, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 48181001 | 5 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L635, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 96032101 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L647, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 96190004 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L669, sha256 e65110d80eb1…): Ex. / Ex. |  |

### Revisión (19)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 03028902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L50, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03029904 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L66, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03038902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L82, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03039904 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L98, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03048902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L115, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 04072901 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L225, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente de gallina.» |
| 07031002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L247, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente cebolla.» |
| 10063099 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L430, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente el denominado grano largo (relación 3:1, o mayor, entre el largo y la anchura del grano).» |
| 16041302 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L494, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente sardina.» |
| 16041499 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L500, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente atún y sardina.» |
| 16042091 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L506, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente sardina.» |
| 19054001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L531, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente pan de caja.» |
| 19059099 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L537, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente pan de caja.» |
| 34011101 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L620, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Excepto medicinales.» |
| 48183001 | 25 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L787, sha256 6cc922282604…): 25 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |
| 76130002 | 35 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L6399, sha256 6cc922282604…): 35 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |
| 96190001 | 35 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L7319, sha256 6cc922282604…): 35 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |
| 96190002 | 35 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L7324, sha256 6cc922282604…): 35 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |
| 96190003 | 35 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L7329, sha256 6cc922282604…): 35 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |

### Sin modificación vigente (8)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 10059004 | 20 / Ex. | 5693309 (2023-06-23, Segundo, L27, sha256 e35b040f51e0…): 50 / 50 |  |
| 49019991 | Ex. / Ex. | 5698661 (2023-08-15, Único, L95, sha256 9818dcecf117…): 25 / Ex. |  |
| 71041001 | Ex. / Ex. | 5698661 (2023-08-15, Único, L686, sha256 9818dcecf117…): 25 / Ex. |  |
| 71049101 | Ex. / Ex. | 5698661 (2023-08-15, Único, L691, sha256 9818dcecf117…): 25 / Ex. |  |
| 71049999 | Ex. / Ex. | 5698661 (2023-08-15, Único, L696, sha256 9818dcecf117…): 25 / Ex. |  |
| 87024001 | 15 / Ex. | 5671926 (2022-11-18, Cuarto, L1134, sha256 e22d02b5b3b7…): Ex. / Ex. |  |
| 87024002 | 20 / Ex. | 5671926 (2022-11-18, Cuarto, L1139, sha256 e22d02b5b3b7…): Ex. / Ex. |  |
| 87029001 | 15 / Ex. | 5671926 (2022-11-18, Cuarto, L1144, sha256 e22d02b5b3b7…): Ex. / Ex. |  |
