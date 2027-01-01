# Lista de revisión humana: decretos LIGIE en las pruebas

Generada con `python scripts/legal_review_checklist.py`. Cada fila es lo que **lee el extractor local**, no una conclusión jurídica.

Una persona designada por el propietario compara cada fila con el PDF oficial y marca:

- **Correcto:** la fracción, la descripción, la unidad, el IGI, el IGE y la página coinciden con el documento.
- **Incorrecto:** anota en «Nota» el valor que dice el documento.

También anota si falta alguna fila o algún transitorio. Marca con ☑ la columna «Correcto» y con `[x]` las casillas. No escribas tu nombre: al fusionar el PR, el flujo «Review signature» llena «Revisor» y «Fecha» con quien fusionó y la fecha del merge. La lista firmada se convierte en la anotación independiente que exige la [fase 02](../roadmap/legal-automation-02-legal-operations.md).

«Antes» viene de la última release del dataset publicada antes del decreto. Los decretos de 2025 son anteriores al primer dataset (`data-2026.08.10`), así que su «antes» se toma del DOF.

**Revisor:** @jccontrerasg08-cpu (fusionó el PR #596)  **Fecha:** 2026-12-31

## LIGIE_2022_ref01_21jul25.pdf

- Publicación en el DOF: 2025-07-21
- SHA-256 del PDF: `abb7c0b0b8d4357a8736be5879bf084962000a4d3bc4c369e9593881bc577361`
- Dataset «antes»: ninguno anterior
- Filas que leyó el extractor: 11

| # | Pág. | Fracción | Descripción | Unidad | IGI antes → después | IGE antes → después | Correcto | Nota |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | `03019901` | Depredadores, en sus estados de alevines, juveniles, adultos y material reproductivo (germoplasma). | Prohibida | sin dataset previo → Prohibida | sin dataset previo → Prohibida | ☐ | |
| 2 | 2 | `03028901` | Totoabas en vida libre. | Kg | sin dataset previo → 15 | sin dataset previo → Prohibida | ☐ | |
| 3 | 2 | `03028902` | Totoabas de manejo intensivo | Kg | sin dataset previo → 15 | sin dataset previo → Ex | ☐ | |
| 4 | 2 | `03029903` | De Totoabas en vida libre. | Kg | sin dataset previo → 15 | sin dataset previo → Prohibida | ☐ | |
| 5 | 2 | `03029904` | Totoabas de manejo intensivo (excluyendo huevas y lechas) | Kg | sin dataset previo → 15 | sin dataset previo → Ex | ☐ | |
| 6 | 2 | `03038901` | Totoabas en vida libre. | Kg | sin dataset previo → 15 | sin dataset previo → Prohibida | ☐ | |
| 7 | 2 | `03038902` | Totoabas de manejo intensivo | Kg | sin dataset previo → 15 | sin dataset previo → Ex | ☐ | |
| 8 | 2 | `03039903` | De Totoabas en vida libre. | Kg | sin dataset previo → 15 | sin dataset previo → Prohibida | ☐ | |
| 9 | 2 | `03039904` | De Totoabas de manejo intensivo (excluyendo huevas y lechas) | Kg | sin dataset previo → 15 | sin dataset previo → Ex | ☐ | |
| 10 | 2 | `03048901` | Totoabas en vida libre | Kg | sin dataset previo → 15 | sin dataset previo → Prohibida | ☐ | |
| 11 | 2 | `03048902` | Totoabas de manejo intensivo | Kg | sin dataset previo → 15 | sin dataset previo → Ex | ☐ | |

- [ ] No falta ninguna fila de la tabla del decreto.
- [ ] Transitorios y entrada en vigor revisados (anótalos aquí):

## LIGIE_2022_tarifa13_10nov25.pdf

- Publicación en el DOF: 2025-11-10
- SHA-256 del PDF: `ae4a6e7259e5cc9e99945441f051a9ac42327c2f645f9f8f39d5a98eeedbb4a9`
- Dataset «antes»: ninguno anterior
- Filas que leyó el extractor: 8

| # | Pág. | Fracción | Descripción | Unidad | IGI antes → después | IGE antes → después | Correcto | Nota |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | `17011205` | De remolacha. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 2 | 2 | `17011301` | Azúcar de caña mencionado en la Nota 2 de subpartida de este Capítulo. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 3 | 2 | `17011491` | Los demás azúcares de caña. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 4 | 2 | `17019104` | Con adición de aromatizante o colorante. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 5 | 2 | `17019999` | Los demás. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 6 | 2 | `17029001` | Azúcar líquida refinada y azúcar invertido. | Kg | sin dataset previo → 210.44 | sin dataset previo → Ex. | ☐ | |
| 7 | 2 | `18061001` | Con un contenido de azúcar superior o igual al 90%, en peso. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |
| 8 | 2 | `21069005` | Jarabes aromatizados o con adición de colorantes. | Kg | sin dataset previo → 156 | sin dataset previo → Ex. | ☐ | |

- [ ] No falta ninguna fila de la tabla del decreto.
- [ ] Transitorios y entrada en vigor revisados (anótalos aquí):

## LIGIE_2022_tarifa16_13oct26.pdf

- Publicación en el DOF: 2026-10-13
- SHA-256 del PDF: `035f0b32311f44b0f64582750c146c20572e03a9498eca748509783e6468d7e7`
- Dataset «antes»: `data-2026.10.12`
- Filas que leyó el extractor: 1

| # | Pág. | Fracción | Descripción | Unidad | IGI antes → después | IGE antes → después | Correcto | Nota |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | `98030001` | Partes y componentes para el ensamble de automóviles cuando se trate de empresas de la industria automotriz terminal que cuenten con autorización de depósito fiscal para ensamble y fabricación de vehículos conforme a la Ley Aduanera, siempre que se ajusten a los lineamientos que establezca la Secretaría de Economía. | Kg | 10 → Ex. | Ex. → Ex. | ☐ | |

- [ ] No falta ninguna fila de la tabla del decreto.
- [ ] Transitorios y entrada en vigor revisados (anótalos aquí):
