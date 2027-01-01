# Decretos de la Tarifa 2022-2026 frente a la tarifa publicada

**Estado: borrador para revisión humana.** Este informe no cambia ninguna tasa publicada. Lo genera `scripts/decree_tariff_comparison.py` a partir del texto oficial de cada nota del DOF capturado en dof-diff-lab (releases `texto-AAAA-MM`, campos `text` y `text_sha256`) y de la release `data-2026.12.30.r0002`.

## Resumen

- **20 notas revisadas.**
  - 15 tienen tablas que se leyeron.
  - 5712635 solo prorroga la canasta básica.
  - 5724097 y 5783297 son aranceles-cupo.
  - Se sumaron tarifa12 (5746532, 2024-12-31), tarifa13 (5772497, 2025-11-10, azúcar), tarifa14 (5777651, 2025-12-31) y la reforma de la canasta básica del 2026-12-28 (5809121).
- **Tarifa general:**
  - **1,663 fracciones coinciden** con la última modificación vigente al 2027-01-01 y **0 difieren** con vigencia cierta.
  - Las 8 de azúcar de tarifa13 coinciden (156 y 210.44).
  - 1 difiere con vigencia por confirmar: la 3002.41.06 (artículo Quinto de 5671926), vigente hasta que se declare terminada la contingencia por COVID-19.
  - 6 van a revisión: 5 filas de la totoaba (5763398) con «Ex» sin punto, y la 7613.00.02, que está en la reforma de 2026 y en el artículo de COVID-19.
  - 8 solo las tocaron decretos vencidos o derogados; su tasa vigente viene de la LIGIE 2022 original, que no está como texto en el DOF.
- **Canasta básica (capa aparte):**
  - La exención está vigente hasta el 31 de diciembre de 2027: 5809121 reformó el transitorio Primero (artículo Tercero, L234), en vigor desde su publicación.
  - Desde el 2027-01-01, 5809121 quita de la lista la carne de ave (ocho fracciones 0207) y la harina de trigo (1101.00.01), y agrega el gluten de trigo (1109.00.01) y la 1517.90.99 («Únicamente aceite vegetal comestible.»).
  - Al corte, **37 fracciones** están exentas y la release publica la tasa general.
  - **12** van a revisión porque la exención tiene una acotación («Únicamente sardina», «Únicamente cuando se utilicen para la elaboración de envases…») o trae «Ex» sin punto.
  - Las 87 diferencias del corte anterior quedan **reclasificadas**. Muchas eran fracciones que tarifa12 y tarifa14 ya habían quitado de la canasta: 24 salieron con 5746532 y 33 con 5777651, desde el 2026-01-01.

## Cómo se decide

1. Por cada nota se leyeron a mano los encabezados de artículo y los transitorios: qué artículos cambian tasas, desde cuándo y hasta cuándo, y qué artículos quitan fracciones de listas anteriores. Eso quedó en la tabla `ARTICLES` del script, con el número de línea del texto.
2. **No se leen** los artículos que cambian otros instrumentos (IMMEX, PROSEC, región fronteriza, Chetumal, vehículos usados), descripciones o aranceles-cupo.
3. **Tarifa general:** por fracción se toma la última modificación vigente al corte. Cuando una temporal ya venció, cuenta la anterior que siga vigente.
4. **Canasta básica:** se evalúa aparte, como exención temporal sobre la tasa general, igual que la trata el inventario de instrumentos. Una fracción quitada de la lista solo deja de estar exenta si se quitó después de agregarse.
5. Una tasa solo se compara si el texto da exactamente un IGI y un IGE simples («Ex.», «Prohibida» o un número). Todo lo demás va a revisión.
6. Antes de leer cada nota se comprueba que el SHA-256 de su texto coincida con su `text_sha256`.

## Qué queda abierto

- **Cómo mostrar la exención de la canasta básica** (decisión de Juca). La release publica la tasa general y no la exención vigente para 37 fracciones (12 más con acotación). Lo más simple sería una capa de medidas aparte, como los cupos, sin tocar la tasa general.
- **Contingencia por COVID-19 (3002.41.06).** Falta la cita del instrumento que la dio por terminada.
- **LIGIE 2022 original.** En el DOF (nota 5654292) solo está el título; el texto completo está en el PDF.
- **Escalonamientos y cupos.** El escalonamiento del acero de 5671926 quedó derogado por 5698661 y no se evalúa. Las tasas de cupo no se comparan.

## Cómo repetirlo

```sh
python scripts/decree_tariff_comparison.py \
  --captures <capturas AAAA-MM-DD.jsonl.gz de dof-diff-lab> \
  --csv arancel_mx.csv --as-of 2027-01-01
```

Capturas usadas: 2022-11-18, 2023-01-06, 2023-01-16, 2023-05-18, 2023-06-23, 2023-08-15, 2023-12-27, 2024-04-22, 2024-05-08, 2024-12-19, 2024-12-31, 2025-07-21, 2025-11-10, 2025-12-29, 2025-12-31, 2026-03-26, 2026-04-23, 2026-10-13 y 2026-12-28.

## Resultado generado

Corte: 2027-01-01. Release comparada: `arancel_mx.csv` con sha256 `54f9681125624371faadf9356b1a6b0af0d006195c026450e97c68c485a20330`.

## Artículos leídos

| Nota | Fecha DOF | Artículo | Líneas | Filas | Estado al corte | Base |
|---|---|---|---|---:|---|---|
| 5671926 | 2022-11-18 | Segundo | 86–656 | 112 | vencido | derogado por el transitorio Segundo de 5698661 (L2002) desde el 2023-08-16 |
| 5671926 | 2022-11-18 | Tercero | 657–1122 | 91 | vencido | derogado por el transitorio Segundo de 5698661 (L2002) |
| 5671926 | 2022-11-18 | Cuarto | 1123–1158 | 5 | vencido | transitorio CUARTO (L21595): hasta el 30 de septiembre de 2024 |
| 5671926 | 2022-11-18 | Quinto | 1159–1180 | 2 | por confirmar | transitorio QUINTO (L21596): hasta el instrumento que declare terminada la contingencia por COVID-19 |
| 5677205 | 2023-01-16 | Único | 12–29 | 1 | vencido | transitorio ÚNICO (L30): hasta el 30 de junio de 2023; abrogado por 5693309 |
| 5676565 | 2023-01-06 | Primero (canasta básica) | 24–673 | 105 | vigente | transitorio Primero, reformado por 5712635 (L12), 5746532 (L286), 5777651 (L228) y 5809121 (L234): hasta el 31 de diciembre de 2027 |
| 5689268 | 2023-05-18 | Único, I (adiciona a la canasta básica) | 15–28 | 1 | vigente | sigue la vigencia del decreto 5676565 |
| 5689268 | 2023-05-18 | Único, II (quita de la canasta básica) | 29–66 | 5 | quita | L29: «Se eliminan las siguientes fracciones arancelarias» |
| 5693309 | 2023-06-23 | Primero (quita de la canasta básica) | 16–16 | 1 | quita | L16: «Se elimina la fracción arancelaria 1005.90.04» |
| 5693309 | 2023-06-23 | Segundo | 17–32 | 1 | vencido | transitorio Primero (L33): hasta el 31 de diciembre de 2023 |
| 5698661 | 2023-08-15 | Único | 26–1999 | 392 | vencido | transitorio Primero (L2000): hasta el 31 de julio de 2025; abrogado por 5724207 (L2752) |
| 5724207 | 2024-04-22 | Único | 21–2750 | 544 | vencido | transitorio Primero (L2751): dos años desde el 2024-04-23 |
| 5725965 | 2024-05-08 | Primero (quita de 5724207) | 17–17 | 2 | quita | L17: «Se suprimen … las fracciones arancelarias 7601.10.02 y 7601.20.02» |
| 5725965 | 2024-05-08 | Segundo | 18–31 | 1 | vigente | sin plazo; transitorio Único (L34) |
| 5746532 | 2024-12-31 | Primero, I (adiciona a la canasta básica) | 24–119 | 13 | vigente | sigue la vigencia del decreto 5676565 |
| 5746532 | 2024-12-31 | Primero, II (quita de la canasta básica) | 120–283 | 24 | quita | L120: «Se eliminan las siguientes fracciones arancelarias» |
| 5772497 | 2025-11-10 | Único | 16–64 | 8 | vigente | sin plazo; transitorio Único (L66) |
| 5777651 | 2025-12-31 | Primero (quita de la canasta básica) | 30–226 | 33 | quita | L30; en vigor el 1 de enero de 2026 según el transitorio Primero (L231) |
| 5809121 | 2026-12-28 | Primero, I (adiciona a la canasta básica) | 29–51 | 2 | vigente | sigue la vigencia del decreto 5676565; en vigor el 1 de enero de 2027 según el transitorio Primero (L237) |
| 5809121 | 2026-12-28 | Primero, II (quita de la canasta básica) | 52–108 | 9 | quita | L52: «Se eliminan las siguientes fracciones arancelarias»; en vigor el 1 de enero de 2027 (transitorio Primero, L237) |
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
- 5746532: `c6920fc7ba3cfa9337e558bb1beaa0bccfd73e3a1c4a97598794bd88e6014f93`
- 5763398: `b5a68d6359c9fa46f98210ac134f32cf86e026163c41664efae68f110d084a69`
- 5772497: `e81d7145b1ba13fca9e43c2feaf78579a4ba11a296b8af56756219194c09d680`
- 5777376: `6cc922282604d4be83389fb4001d96ba96cb2a0b858730c1a18302184d3bd232`
- 5777651: `fa9d55188cb6cc7016903c704d818b5a25a84f25733221e60c9f4dec289b5deb`
- 5785818: `496a0e6cd29763853fcb62e536f6ab1f977340b3ff7122ec9529f8b223cc3484`
- 5800977: `a27850b511ef93eb672f21ff2b6555b2c5b7f402cf6add4113531cf6423eb3c2`
- 5809121: `57a6932304b694ba64413dc61c93c46b46a796588a7aeb2f74c6465fe5604170`

## Resultado por fracción

| Resultado | Fracciones |
|---|---:|
| coincide | 1663 |
| difiere | 0 |
| coincide (vigencia por confirmar) | 0 |
| difiere (vigencia por confirmar) | 1 |
| revisión | 6 |
| sin modificación vigente | 8 |
| canasta: la tasa publicada ya coincide | 0 |
| canasta: exención vigente que la tasa general no refleja | 37 |
| canasta: revisión | 12 |

### Difiere (vigencia por confirmar) (1)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 30024106 | 5 / Ex. | 5671926 (2022-11-18, Quinto, L1170, sha256 e22d02b5b3b7…): Ex. / Ex. |  |

### Revisión (6)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 03028902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L50, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03029904 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L66, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03038902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L82, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03039904 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L98, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 03048902 | 15 / Ex. | 5763398 (2025-07-21, Único (reforma a la ley), L115, sha256 b5a68d6359c9…): 15 / Ex | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |
| 76130002 | 35 / Ex. | 5777376 (2025-12-29, Único (reforma a la ley), L6399, sha256 6cc922282604…): 35 / Ex. | una modificación vigente y otra cuya vigencia está por confirmar |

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

### Canasta: exención vigente que la tasa general no refleja (37)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 03024301 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L150, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 03035301 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L162, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07019099 | 75 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L233, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07020003 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L240, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07061001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L277, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07096099 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L284, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07101001 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L296, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07108001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L301, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 07122001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L308, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08051001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L352, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08055003 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L357, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08081001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L364, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 08133001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L376, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 10011101 | 15 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L34, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 10011999 | 15 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L39, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 10019199 | 15 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L44, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 10019999 | 15 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L49, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 10079002 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L438, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 11022001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L452, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 11090001 | 10 / Ex. | 5809121 (2026-12-28, Primero, I (adiciona a la canasta básica), L39, sha256 57a6932304b6…): Ex. / Ex. |  |
| 15152999 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L480, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19021101 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L514, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19021999 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L519, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 19023091 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L524, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20021001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L545, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20041001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L552, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 20052001 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L559, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23011002 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L585, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23024091 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L592, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 23031001 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L599, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 31022101 | 35 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L63, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 33072001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L613, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 39269005 | 15 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L70, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 48181001 | 5 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L635, sha256 e65110d80eb1…): Ex. / Ex. |  |
| 56075091 | 10 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L77, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 56081102 | 10 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L84, sha256 c6920fc7ba3c…): Ex. / Ex. |  |
| 73102999 | 35 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L107, sha256 c6920fc7ba3c…): Ex. / Ex. |  |

### Canasta: revisión (12)

| Fracción | Publicada (IGI / IGE) | Última modificación leída | Motivo |
|---|---|---|---|
| 04072901 | 45 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L225, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente de gallina.» |
| 07031002 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L247, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente cebolla.» |
| 15179099 | 20 / Ex. | 5809121 (2026-12-28, Primero, I (adiciona a la canasta básica), L46, sha256 57a6932304b6…): Ex. / Ex. | acotación: «Únicamente aceite vegetal comestible.» |
| 16041302 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L494, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente sardina.» |
| 16041499 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L500, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente atún y sardina.» |
| 16042091 | 20 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L506, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente sardina.» |
| 19054001 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L531, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente pan de caja.» |
| 19059099 | 10 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L537, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Únicamente pan de caja.» |
| 34011101 | 15 / Ex. | 5676565 (2023-01-06, Primero (canasta básica), L620, sha256 e65110d80eb1…): Ex. / Ex. | acotación: «Excepto medicinales.» |
| 72107002 | 25 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L91, sha256 c6920fc7ba3c…): Ex. / Ex. | acotación: «Únicamente cuando se utilicen para la elaboración de envases para bebidas y alimentos.» |
| 72124004 | 25 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L99, sha256 c6920fc7ba3c…): Ex. / Ex. | acotación: «Únicamente cuando se utilicen para la elaboración de envases para bebidas y alimentos.» |
| 83099007 | 30 / Ex. | 5746532 (2024-12-31, Primero, I (adiciona a la canasta básica), L114, sha256 c6920fc7ba3c…): Ex / Únicamente cuando se utilicen para la elaboración de envases para bebidas y alimentos. | tasa no simple (por ejemplo «Ex» sin punto o arancel mixto) |

## Relacionado

- [Documentación de `arancel-mx`](../README.md)
- [Decretos de prueba frente a las releases publicadas](decree-snapshot-check.md)
- [Borradores de revisión de decretos](decrees/README.md)
