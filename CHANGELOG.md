# Changelog

All notable changes to the Python package are documented here. Dataset releases have an independent `data-YYYY.MM.DD[.rNNNN]` lifecycle in GitHub Releases and are not duplicated as package versions.

## [Unreleased]

### Sitio: nuevo marco visual

- Cabecera y pie en azul marino, títulos en Plus Jakarta Sans y código en JetBrains Mono, botón principal naranja. El estimador (`/trade`) usa los mismos colores y tipos. Ambas fuentes son gratuitas de Google Fonts y sustituyen a DM Sans, DM Mono y Fredoka.
- El color de marca pasa de verde a naranja quemado `#a83708`, que mantiene el contraste AA con texto blanco y sobre sus propios tonos. Primer paso del rediseño; la portada y las fichas cambian en PRs siguientes.
- La portada abre con una banda azul marino a todo lo ancho: buscador en blanco, ejemplos como chips y las cifras de la release en tarjetas a la derecha. Los cuatro accesos dejan las insignias inclinadas en pastel por tarjetas planas con su icono; sus colores siguen con contraste AA para el texto blanco.

### Releases de datos solo cuando cambian los datos

- El pipeline ya no publica una release porque la página de notas nacionales de dof.gob.mx cambió espacios o el pie. Compara las notas que publica, no los bytes de la página. Las 45 releases anteriores a este cambio registraban esa diferencia, y en 44 era la única fuente cambiada. El SHA-256 de la página capturada se sigue guardando.
- Un cambio en el código que construye los datos (`domain`, `parsers`, `pipeline`, `storage`) o en el registro de reformas del DOF (`dof_amendments.json`) sí produce una release, aunque ninguna fuente cambie. El manifest guarda estas huellas en `change_detection`.
- `SHA256SUMS` usa saltos de línea Unix, así que `sha256sum -c SHA256SUMS` funciona como dice la documentación. En las releases anteriores: `tr -d '\r' < SHA256SUMS | sha256sum -c`.

### NOM: acero para la construcción (DOF 30-12-2026)

- El registro de reformas suma la nota 5809925: 13 fracciones de acero quedan sujetas a la NOM-251-SE-2025 en el numeral 1 del Anexo 2.4.1 desde el 31-dic-2026. Las cuatro fracciones de cemento de la NOM-EM-023-SE-2026 (numeral 5) quedan fuera, porque el acuerdo condiciona su aplicación a un pronunciamiento pendiente.

### Documentation

- Removed `docs/platform/automation-log.md`, the append-only session log, and the finished D4 trade-remedies plan and spec under `docs/superpowers/`. Each change's evidence now lives in its PR description and in this changelog; the D4 work is tracked in issue #301 and partly covered by the trade-measures catalog (`frontend/src/trade-measures.json`). `AGENTS.md`, `AI-HANDOFF.md` and `WORK-QUEUE.md` stay in English as agent instructions, listed as exceptions in `docs/documentation-style.md`.

### MCP: acentos en Windows y releases nuevas

- `arancel-mx mcp` lee y escribe UTF-8 en cualquier sistema. En Windows usaba la página de códigos del sistema: las respuestas salían con `�` y una búsqueda con acento (`burdéganos`) no daba resultados.
- Un servidor abierto sigue a la release publicada. Antes leía el manifiesto una sola vez, y al publicarse otra release `lookup` fallaba con «no coincide con el SHA-256 del manifiesto» hasta reiniciarlo. Ahora la vuelve a abrir cada 5 minutos, o al encontrar esa diferencia, con las mismas verificaciones.

### Package 0.4.1

- Publica `canasta` en el MCP (ver la entrada siguiente). Sin dependencias nuevas. Tag `pkg-v0.4.1`.

### MCP: `canasta`

- `arancel-mx mcp` suma `canasta`: dice si una fracción está exenta por el decreto de la canasta básica en una fecha, con la nota del DOF, la línea y la condición. Lee `frontend/src/basket-exemptions.json` de `main`. Así un asistente no toma la tasa general de `lookup` (p. ej. 10 % para 1109.00.01) cuando la fracción está exenta desde el 1-ene-2027. Sin dependencias ni claves nuevas.

### Legal certification (shadow)

- Adds a canonical instrument-level certification artifact and an independent shadow verifier. The artifact binds instrument identity, edition/note IDs, source URLs and hashes, dates, tariff scope, parser/schema versions, baseline release identity, and the exact proposed operations. The verifier re-reads hash-bound evidence and does not trust a builder `publishable` flag. For SIDOF editions it checks the detached PDF signature and the pinned Banxico/SAT chain. It also requires discovery completeness for the window: edition catalog, verified indexes, SIDOF captures, and candidate dispositions. In shadow mode it re-extracts IGI/IGE operations from the bound PDF, replays them against a pinned legal baseline, and reconciles the result against an independently prepared reference. A blocked row rejects the whole instrument. Operation classes outside IGI, IGE, description, and unit updates also block the whole instrument. Duty changes are also reconciled against pinned DuckDB snapshots for inherited NICO values. A transitory provision in the bound PDF blocks the instrument unless independently supplied effective dates match the artifact; the verifier does not interpret the transitory. A missing discovery ledger fails closed as missing evidence, rather than as incomplete official coverage. A reviewed `no_change` instrument reconciles unchanged NICO inheritance for its declared tariff scope; an empty or uncovered scope fails closed. HTTPS, hostname and SHA-256 are not treated as proof of DOF signature authenticity, and signer authorization, revocation and independent signing time remain unverified. The official publication pipeline is unchanged, and `legal_certification.status` remains `not_certified`.

### Frontend

- Bumps `react-router-dom` from 7.18.7 to 7.18.8 and regenerates the committed hashed frontend assets from that lockfile. The official data publication path is unchanged.

### Package 0.4.0

- Junta los tres cambios de abajo: FastAPI como extra `api`, `wiki_buscar` más preciso con `fuentes_revisadas_hasta`, y `dof_nota` con `buscar`. Sube a 0.4.0 porque cambian las dependencias base y un campo de la ficha de la wiki. Tag `pkg-v0.4.0`.

### MCP: `dof_nota` con `buscar`

- `dof_nota` acepta `buscar`: una fracción (`7209.16.01` o `72091601`) o una frase, que localiza en todo el texto verificado de la nota, también después del corte de 20,000 caracteres. Así se puede ver el renglón de la tarifa y el transitorio de un decreto largo, como el de la LIGIE del 29-12-2025, que antes quedaban fuera.

### Dependencias

- FastAPI pasa a ser el extra `api`: `pip install arancel-mx` instala solo lo que usan la CLI y el MCP (`duckdb`, `filelock`, `pydantic`, `requests`; de 65 a 16 paquetes en un entorno limpio). Ya no arrastra `fastapi[standard]`, que traía `uvicorn`, `opentelemetry`, `protobuf` 7 y `sentry-sdk`; en una instalación de Windows ese `protobuf` chocó con `google-cloud-vision`. El servidor propio se instala con `pip install "arancel-mx[api]"`. Sale con la próxima versión del paquete.

### MCP: búsqueda en la wiki

- `wiki_buscar` cuenta palabras completas, ignora palabras vacías y pesa más las palabras raras, así que «Segunda» y «Cuarta Resolución de Modificaciones RGCE 2026» ya no dan el mismo resultado (antes cualquier consulta con «de» devolvía unas 90 páginas). Encuentra notas SIDOF e ids de fuente aunque estén entre paréntesis o en código, devuelve `coincidencia` (`frase_exacta`, `todas_las_palabras` o `parcial`) y un fragmento alrededor de la coincidencia, sin HTML.
- La ficha de la wiki cambia `vigente_hasta` por `fuentes_revisadas_hasta`: el dato es la fecha hasta la que se revisaron las fuentes de la página, no hasta cuándo aplica la norma.

### Package 0.3.12

- Corrige 0.3.11: las entradas de `AAAA-MM-DD.word.jsonl.gz` sin título (o con `kind: seccion`) no son notas. Son el Word de una sección entera del índice del DOF (p. ej. «PRESIDENCIA DE LA REPUBLICA», código 5809016 el 28-12), y sus notas ya salen aparte con su propio texto. `dof_buscar` y `dof_nota` las dejan fuera, así que el 28-12 dan 65 notas, como el índice, y no 84. Tag `pkg-v0.3.12`.

### Package 0.3.11

- `dof_buscar` y `dof_nota` también leen `AAAA-MM-DD.word.jsonl.gz` de dof-diff-lab: las notas que la página del DOF no trae (el 28-12, 19 de 65) se verifican con su `text_sha256`, salen marcadas `texto_de: word` con `url_documento`, y el texto del Word reemplaza al de la página solo si es más largo. Tag `pkg-v0.3.11`.

### Package 0.3.10

- `arancel-mx mcp` suma `dof_buscar`, `dof_nota`, `wiki_buscar` y `wiki_leer` (ver la entrada siguiente). Tag `pkg-v0.3.10`.

- `arancel-mx mcp` responde también sobre comercio exterior: `dof_buscar` y `dof_nota` leen el texto de las notas del DOF de los releases públicos de dof-diff-lab (con URL oficial, fecha y verificación de `text_sha256`; las sugerencias de IA salen marcadas `oficial: false`), y `wiki_buscar` y `wiki_leer` leen los artículos de wiki-comercio-exterior-mx con su ficha de fuentes. Cada respuesta dice que es información, no asesoría ni certificación jurídica. Sin dependencias ni claves nuevas.

### Package 0.3.9

- `arancel-mx mcp` llega al paquete publicado: servidor MCP de solo lectura por stdio (ver la primera entrada de esta sección y [`docs/mcp.md`](docs/mcp.md)). Tag `pkg-v0.3.9`.

- `arancel-mx mcp`: servidor MCP de solo lectura por stdio (opción B de `docs/roadmap/agent-access-proposal.md`), con las herramientas `info`, `lookup`, `search` y `provenance` sobre la API estática publicada. Solo sirve una release con `release_verified: true`, descarga solo archivos del manifiesto y verifica su SHA-256. Cada respuesta lleva `dataset_version`, `provenance` y `legal_certification` (`not_certified`). Sin dependencias nuevas, sin servidor alojado y sin IA en tiempo de ejecución. Documentado en `docs/mcp.md`.
- El contrato OpenAPI de `/data/v1` documenta `history/{capítulo}.json` (esquema `ChapterHistory`, cerrado): la revisión en vivo encontró 97 archivos publicados y listados en el manifiesto que el contrato no describía. La prueba del contrato publica esos archivos igual que el sitio, para que no vuelva a pasar.
- «Review signature» arranca la CI del PR de firma que abre (`workflow_dispatch` de `ci.yml` sobre su rama), porque los commits del token del flujo no la arrancan. Una corrida despachada de la CI revisa todos los documentos de revisión con la compuerta de firma, así que despachar nunca se la salta.
- El reporte de lecturas DOF de «Legal shadow coverage» termina con «Aviso de IA (no es fuente)»: lee el archivo `AAAA-MM-DD.revision-ia.json` que dof-diff-lab ya generó con un modelo de lenguaje y lista primero las notas con cambios de arancel sugeridos o fracciones que solo una lectura trae, con su resumen. No cuenta coincidencias ni revisiones, no cambia datos, tasas ni compuertas, y arancel-mx no llama a ninguna IA. Si el archivo falta (404), no se puede leer o viene mal formado, la sección queda vacía con su motivo y la corrida sigue.
- La comparación de lecturas DOF lee también el índice de notas sin texto de página de dof-diff-lab (`AAAA-MM-DD.sin-texto.json`) y, cuando existe, su texto de Word (`AAAA-MM-DD.word.jsonl.gz`): esas notas cuentan como capturadas y se comparan por número, fecha, título normalizado y edición; el `text_sha256` del Word se verifica. El reporte separa «con texto», «sin texto de página, con Word» y «sin texto de página». Un 404 de esos archivos significa que no existen; otro error reintenta una vez y falla. Un título `null` o ausente cuenta como vacío, igual que la lectura de SIDOF sin `titulo`; dos notas sin título nunca se emparejan como «mismo título». Una nota con texto de página que además está en el índice como «solo_titulo» es una sola nota («solo título en página, con Word»): su hash se verifica con el texto del Word si existe; cualquier otro número repetido sigue a revisión.
- «Legal shadow coverage» compara nota por nota la lista SIDOF de cada día con la captura de dof-diff-lab (`scripts/compare_dof_readings.py`): número, fecha y título normalizado, y que cada `text_sha256` de dof-diff-lab sea el hash de su texto. Las diferencias van al reporte y al resumen para revisión humana; no rompen la corrida.

- Capa de investigación T-MEC para toda la tarifa: `scripts/tmec_tariff_layer.py` busca las 8,183 fracciones de la release en las listas de los arts. 4 y 5 del decreto 5663487 (captura de dof-diff-lab con SHA-256 caf5d95f… verificado) y escribe `docs/research/treaty-preferences/tmec-tarifa.csv` y su informe. Resultado: 8,059 por el art. 1, 75 en el art. 4, 15 en los arts. 4 y 5 y 34 solo en el art. 5; las listas se leen de las tablas de la captura (`tables`) y se cruzan con el texto; 41 dudosas llevan la nota de Juca. No cambia ninguna tasa publicada. La compuerta de firma del CI también lee `docs/research/treaty-preferences/*.md`.

- Flujo «Review signature»: tras fusionar un documento de revisión (decretos, preferencias de tratados o la lista prellenada), escribe la línea «Revisor / Fecha» con `review_signoff sign` desde el evento de merge y abre un PR borrador `bot/firma-<PR>`. No fusiona ni escribe en `main`.
- Research draft `docs/research/treaty-preferences/tmec-muestra.md`: a 15-fraction sample read from the T-MEC rate decree in force (DOF 05-09-2022, SIDOF 5663487, which abrogated the 2020 decrees 5595803 and 5608713; dof-diff-lab text, SHA-256 caf5d95f…). 14 rows read clean and 1 doubtful; no amendment found in the SNICE DOF history up to 2026-12-15, and all 124 listed fractions still exist in release 2026.12.26; nothing is published. The CI signature gate now also reads `docs/research/treaty-preferences/*.md`, so the sample cannot be merged until each row has a note in «Correcto (persona)». `scripts/treaty_capture_check.py` fills its «Captura independiente (dof-diff-lab)» column by finding each fraction in the art. 4 and 5 lists of the hash-checked capture (all 15 match); the gate then lets a matching row through unless its «Estado» is `dudosa` or `discrepa`, so only 8703.23.02 still needs a note.

- El workflow semanal `trade-measures-refresh.yml` también regenera `frontend/src/basket-exemptions.json` y corre sus pruebas. Solo propone borrador si cambian fracciones o vigencia, no por la fecha de corte; si la línea de la vigencia del decreto cambia, la corrida falla en lugar de publicar una fecha equivocada.
- Exención de arancel de la canasta básica como capa aparte: `scripts/build_basket_exemptions.py` lee el decreto 5676565 y sus modificaciones (hasta 5746532 y 5777651) de la captura de dof-diff-lab y escribe `frontend/src/basket-exemptions.json`. La ficha de cada fracción muestra la exención con su nota, línea, huella del texto y el fin de la vigencia (31-12-2026, nota 5777651, línea 228, que se verifica en cada corrida). La tasa general no cambia. Al 2026-12-26: 55 fracciones con exención vigente (10 con acotación) y 1 por confirmar.
- `scripts/decree_tariff_comparison.py` y `docs/research/decree-tariff-comparison.md`: los decretos de la Tarifa 2022-2026 (con tarifa12, tarifa13 y tarifa14), leídos de su texto oficial en dof-diff-lab, frente a la release `data-2026.12.26`. Tarifa general: 1,663 fracciones coinciden, 0 difieren con vigencia cierta. La canasta básica se compara aparte: 45 fracciones exentas al corte que la tasa general no refleja y 11 a revisión. No cambia ninguna tasa.

- Expresiones regulares que leen el DOF unificadas en `domain/patterns.py`, medidas antes y después con `scripts/regex_benchmark.py` y casos reales en `tests/fixtures/regex_cases.json`. Se quitó un falso positivo de fracción, se reconocen los NICO y se leen las fechas «1o.», «1.°», «1º» y «primero». Inventario y números en `docs/research/regex-inventory.md`.
- New `scorecard.yml` workflow runs OpenSSF Scorecard weekly and on pushes to `main`. Results stay inside GitHub (`publish_results: false`): the SARIF is kept as a 30-day artifact. Actions are pinned by commit SHA and the job is read-only. `ossf/scorecard-action` joins the approved-actions list.

- Release manifests gain an optional, additive `lineage` block (OpenLineage-shaped: run, job, inputs with SHA-256, outputs with SHA-256, validation status), derived only from fields the manifest already has. `certify_bundle()` rejects a release whose block disagrees with its own manifest; releases without the block still certify, and existing consumers read the manifest unchanged.

- `docs/architecture/open-source-patterns.md`: which ideas from Dagster, dbt, dlt, Great Expectations, Pandera, OpenLineage, Sigstore/SLSA and Scorecard already exist in the repository (with file evidence), what is missing, and the simplest next step for each, mapped to the five legal-automation layers. Documentation only; no new dependencies.

- Record pages of heading 98.02 explain Rule 8: the fraction applies only with the Ministry of Economy's authorization under Rule 8 of the TIGIE Complementarias, with links to the wiki's PROSEC and IMMEX pages and no deadline (the IMMEX 4.0 proposal's deadlines are not in the DOF). The trade-measures coverage map is updated with what #504–#511 delivered; what remains depends on dof-diff-lab's history, on verifying preferential and PROSEC rates, and on sites outside the DOF.

- Amendments to the RGCE whose title lists Annex 10 (sector importer register) and PROSEC decrees that cite a fraction now reach its record page as notices, with DOF link and fingerprint, not certified. The captures of 2026-09-02 to 2026-12-25 hold neither (the three RGCE amendments of the period change other annexes and cite no fractions), so the page changes only as dof-diff-lab's history arrives.

- Treaty commission decisions, decrees amending the TIGIE and changes to the NICO that cite a fraction now reach its record page as notices, with DOF link and fingerprint, not certified. Treaty decisions name the partner. The TIGIE notice says the rate on the page still comes from the release. From the captures of 2026-09-02 to 2026-12-25: 2 treaty decisions (Colombia 5801249, Chile 5804508), 1 TIGIE decree (5800977) and 1 NICO change (5804791); 30 measures in 320 fractions.

- Permits and regulations on the record page name the agency they come from (SADER, Salud, SEMARNAT, Energía, Defensa, STPS or SE), read from the title. `build_trade_measures` now looks for captures from 2020-01-01, where dof-diff-lab's history job is recovering the DOF, so the weekly refresh picks up older days as they are published; the period shown starts on the first day with a capture. A full run takes about five and a half minutes.

- Amendments to the SE foreign-trade rules ("reglas y criterios") that cite a fraction now reach its record page, typed by the annex their text names: a change to Annex 2.4.1 shows as a NOM-annex change next to the NOM list, and a change to Annex 2.2.x as a permit. From the captures of 2026-09-01 to 2026-12-24: 1 NOM-annex amendment (5799697, 36 fractions) and 2 permit-annex amendments (5802465, 5802604). Same rules: DOF link and fingerprint, not certified, no figures copied.

- Weekly workflow `trade-measures-refresh.yml` rebuilds the countervailing-duty list by fraction from dof-diff-lab's daily capture (from the period's first day to yesterday) and, when it changes, opens or updates a draft PR from `bot/trade-measures`. It never merges, certifies or copies duty figures. The automation watchdog and `/trust` watch it with a 9-day threshold.

- The record page's DOF trade-measures section also lists estimated-price resolutions, quota agreements and import or export permits and regulations whose text cites the fraction (`kind` in `trade-measures.json`), with the same rules: DOF link and text fingerprint, not certified, apart from the IGI/IGE rate and no figures copied. From the captures of 2026-09-01 to 2026-12-24: 1 estimated-price resolution (7 fractions), 1 quota and 2 export regulations, next to the 19 countervailing-duty resolutions.

- The record page lists the countervailing-duty resolutions (antidumping, reviews, sunset reviews) published in the DOF whose text cites the fraction, with procedure, stage, origin, date, DOF link and text fingerprint. Discovered from dof-diff-lab's daily capture by `scripts/build_trade_measures.py` into `frontend/src/trade-measures.json` (19 resolutions, 93 fractions, 2026-09-01 to 2026-12-24). Marked not certified, kept apart from the IGI/IGE rate, and no duty figure is copied: the official resolution sets the duty, the product, the origin and whether it is in force.

- When SIDOF cannot be read for a day, the daily source monitor now lists that day's tariff notes (title filter or body citations) from dof-diff-lab's public daily capture, as evidence in the run summary and `out/monitor.json` (`sidof_fallback`). The day stays in the retry list; no issue or review draft is opened from the capture, because drafts are built only from the official document and its SHA-256.

- The daily source monitor now lists DOF notes whose body cites tariff items but whose title the SIDOF filter does not flag, read from dof-diff-lab's public daily capture (`texto-AAAA-MM`, read-only, no key). From 2 Sep to 24 Dec 2026 that capture found 31 such citing notes; 15 (antidumping resolutions, export regulations, the price-guarantee annex) were invisible to the title filter. They appear in the run summary and `out/monitor.json` as evidence for a person; they open no issue and change no exit code.

- Each decree review draft now checks its rows against the independent capture of the same DOF note kept by dof-diff-lab (public `texto-AAAA-MM` release assets, read-only, no key): «coincide», «difiere» quoting the capture, or «no encontrada», with the capture's `text_sha256`. A row that differs blocks the two-tap signature like «discrepa»; a missing release or note is stated and blocks nothing. Note 5804791 matches 15 of 15 rows.

- The trade-orientation source registry test now runs in CI with `node --test` (Playwright skipped it silently) and expects `customsLaw` and `vat`. The weekly trade-maps refresh job, which can write, now starts only on the scripts' explicit «newer data» message, not on any failed check (new `freshness-outputs` command in `scripts.workflow_diagnostics`, the reviewed boundary for workflow outputs). Taken from the ChatGPT drafts #474 and #477, simplified.

- The phase 04 shadow rehearsal now also runs a rate decree end to end: the Tarifa decree of 13 October 2026 (DOF note 5800977), read from the official PDF kept in `data-2026.12.25` (SHA-256 checked), drafted against `data-2026.10.12`, filled with the phase 02 second reading (1 corroborated) and replayed with DuckDB against `data-2026.10.19`: 2 published changes, 0 unexplained, shown 5 days after entry into force. Nothing is published.

- `scripts/legal_flow_rehearsal.py` rehearses the whole legal flow in shadow for SIDOF note 5804791: detection from the release's kept official copy with its SHA-256 checked, entry into force, review draft, second reading, and a replay of the 15 NICO operations on `data-2026.11.24` against `data-2026.12.12`. The second reading corroborates 15 of 15; the replay explains all 15 published changes and leaves 0 unexplained. `docs/research/legal-flow-rehearsal.md` shows each step with its evidence and what production still needs. It also found that the first release showing the agreement came 17 days after its entry into force. It does not touch the publication gate and publishes nothing.

- `scripts/decree_second_reading.py` fills a review draft's second-reading column from an independent transcription (`<draft>.second-reading.json`, read from page images in a Claude Code session, no API). Each row becomes corroborated, discrepant or doubtful, with its quote. It also lists operations the document has and the draft lacks, a count that differs from the one the document states, and a different transitory. The draft for SIDOF note 5804791 is read: 15 of 15 corroborated, and the document states 11 additions and 4 suppressions, like the draft. The reviewer's column and signature stay empty; nothing is certified.

- `scripts/decree_second_reading.py` fills a review draft's second-reading column from an independent transcription (`<draft>.second-reading.json`, read from page images in a Claude Code session, no API). Each row becomes corroborated, discrepant or doubtful, with its quote. It also lists operations the document has and the draft lacks, a count that differs from the one the document states, and a different transitory. The draft for SIDOF note 5804791 is read: 15 of 15 corroborated, and the document states 11 additions and 4 suppressions, like the draft. The reviewer's column and signature stay empty; nothing is certified.

- Two-tap sign-off for legal review documents (decree drafts and the phase 02 pre-filled list). If the second reading corroborated every row, the PR merges without editing anything; a row marked «discrepa», «dudosa» or unread, or a draft whose second reading is still pending, fails the required `test` job until «Correcto (persona)» has a note (`scripts/review_signoff.py`, checked only on the review documents the PR changes). `review_signoff sign` fills the Revisor / Fecha line from the merge event; writing it to `main` automatically after the merge needs a ruleset exception and waits on the owner's decision.

- `/data` no longer jumps while it loads (Lighthouse mobile CLS 0.114 → 0 in 3 of 3 runs, same local server). The release comparison panel grew from its loading line to its table after the key figures below it had appeared, pushing them down. Now each waits for the other and both appear in the same render; if the comparison does not answer within 3 s after the figures are ready, the figures show on their own. The loaded page is identical: same text, and pixel-identical full-page screenshots at 412 and 1280 px.

- Each new tariff decree the DOF monitor finds now becomes a review draft. `decree-review-draft.yml` runs after the monitor and calls `scripts/decree_review_draft.py`, which writes `docs/research/decrees/<date>-nota-<note>-<sha>.md` with the official URL and SHA-256, the entry into force read from the transitory, and each row next to the latest release. It opens one draft PR on the fixed branch `bot/decree-review`. The draft leaves a column for a second reading that a Claude Code session fills on request (no API, no key). Merging the PR is the reviewer's signature. NICO agreements get a table of additions and suppressions next to the release; the first one, SIDOF note 5804791, has its draft with 15 of 15 operations corroborated by `data-2026.12.25`. A draft is never overwritten, and nothing is published or certified. Only that job can write. `parse_entry_into_force` now also reads "entra en vigor el día siguiente al de su publicación", and returns nothing when the transitory sets an exception with another date or counts business days (note 5799697 did both; before, it got a single date that was wrong for part of the agreement).

- `parse_entry_into_force` reads when a decree enters into force, and until when, from its transitory article. It knows three literal formulas (same day, next day, N days after publication, plus an optional term of N years) and returns nothing for anything else, so a person reads it. The 3 test decrees: 2026-01-17, 2025-11-11 and 2026-10-14 until 2031-10-14, each equal to the independent second reading. The decree replay now uses that date instead of the publication date; its result is unchanged (2 changes explained, 0 unexplained). A temporary rate is applied only before its end: replaying against a release after it stops, because which rate applies afterwards is a legal decision. Shadow only.

- `scripts/decree_snapshot_check.py` compares what the extractor reads in each test decree with published releases (phase 03, comparison with later snapshots): 20 of 20 rows match the first release after each decree and `data-2026.12.24.r0002`. It also replays the October 2026 decree on `data-2026.10.12` with the shadow replay engine and compares every fraction and NICO with `data-2026.10.19`: the 2 published changes are explained, 0 are not. Corroboration only, never a legal finding. The phase 02 checklist is pre-filled from three readings of each row (the extractor, a second reading transcribed from page images, and the first later release): 20 of 20 rows corroborated, none certified; the reviewer's signature is still required. New short status of the four legal-automation phases (`docs/roadmap/legal-automation-status.md`) and a proposal, not implemented, for agent access (`docs/roadmap/agent-access-proposal.md`).

- `/llms.txt` tells AI agents where the static data API, its OpenAPI contract, the manifest and per-chapter provenance live, and how to cite: release, generation date and official source with SHA-256; nothing is presented as legally in force while `legal_certification.status` is not `certified`. A test keeps every link on a public route or a file of the OpenAPI contract and keeps the citation rules.

- `/maps` shows its title and figures as soon as the 29 KB figures file arrives, without waiting for the 70 KB of map geometry, which loads in parallel. With real slow-4G throttling, LCP on `/maps` drops from 2652 to 2228 ms (median of 5); `/app` and `/` unchanged. The map, its sources and every view render pixel-identical once loaded.

- `/maps` downloads its geometry and figures as four JSON files in parallel with the page code, instead of inside one 286 kB JavaScript chunk: JS on `/maps` drops from 262 to 166 KiB. `/app` and `/` load exactly the same files as before. The static-site sync now also removes superseded generated JSON files.

- The weekly Lighthouse report also measures `/data` and `/maps`, the two heaviest pages. Run locally against production first: both get 100 on accessibility, best practices and SEO, so the report's gates still hold.

- The «Cargando…» of deferred pages (`/learn`, `/data`, `/maps`, …) now takes the screen height, so the footer no longer appears near the top and then drops. CLS with the weekly report's script: `/maps` 0.243 → 0, `/learn` 0–0.243 → 0, `/data` 0.09 → 0.018; loaded pages render pixel-identical.

- The rest of the site gets the same font fallback as `/trade`: `Arial, 'Liberation Sans'` before `system-ui, sans-serif` in `styles.css` (body, `--display`, carousel controls) and `site-brand.css`. With DejaVu as the system font, CLS on `/app` drops from 0.065–0.072 to 0.047–0.048 and on `/` from 0.013–0.019 to 0–0.002. The rest of `/app`'s shift comes from late-arriving content, not fonts.

- `/trade` no longer jumps while its fonts load. On Linux, the font stack's generic fallback resolved to the wide DejaVu Sans, and swapping to DM Sans and Fredoka reflowed the hero (CLS 0.321 on the weekly runner). `Arial, "Liberation Sans"` now come before the generic fonts. In a simulation with DejaVu as the system font, CLS drops from 0.321 to 0.032; after load the page renders pixel-identical.

- The weekly Lighthouse report adds a performance detail table per page: LCP, CLS, TBT, JS and total KiB, and the render-blocking files with their cost, so a drop like the one from #483 shows its cause.

- Reverted #483 (home page split). Measured locally with gzip and Lighthouse 12.8.2, the home page gained 74 → 78, but `/app` lost 98 → 84–86: LCP 2.1 → 3.0 s and CLS 0.03 → 0.18. The explorer waited for a second chunk after the main bundle, and the «Cargando…» fallback moved the footer.

- `/trade` and the 404 page load Google Fonts without blocking the first paint, as the other pages already did (Lighthouse estimated 1.9 s of render-blocking on `/trade`). The inline `onload` is the one already allowed by hash in the CSP.

- Legal phase 02: `scripts/legal_review_checklist.py` writes a review checklist for the three LIGIE decree fixtures (fraction, unit, IGI/IGE before and after, page), for a reviewer the owner designates to mark against the official PDFs.

- Removed the undocumented Vercel function `/api/trade_analytics`. The trade analytics page already reads the committed snapshot; `/api/trade_balance` stays as the only Vercel function.

- Automation watchdog and /trust now watch the daily legal shadow coverage check, so its failure opens an alert issue.

- Trade maps freshness: when INEGI, Economía or the World Bank publish newer data, a refresh job rebuilds the map and SCIAN trade data, tests it and opens or updates a draft PR from `bot/trade-maps-refresh`. Nothing is merged or published automatically.

- Maps page: the headline figures say they are US dollars, name the surplus or deficit, and give the year of the US share; on wide screens the map stays in view while its side panel scrolls; the selected partner's flow keeps the accent color instead of a thick black stroke. Figures re-checked against INEGI (BCMM, ETEF) and the World Bank.

### Automation

- New read-only `legal-shadow-coverage.yml`: every day it certifies, in shadow mode, that the last week of DOF editions, indices and SIDOF responses was discovered completely; a gap or a tariff candidate without reviewed operations fails the job. Publishes nothing.
- The weekly trade-maps freshness job also checks the SCIAN trade ranking on `/trade-analytics`: `build_scian_trade.py --check` fails when DataMéxico has a newer complete year, and the watchdog raises the alert.
- The source monitor checks untitled SIDOF notes against the public DOF index with the same function the official pipeline uses, so a confirmed section heading no longer marks DOF discovery incomplete. An unreachable index leaves discovery incomplete and is named in the warning; it is not retried and does not fail the run.

### Site

- `/moa` adds Ley Aduanera articles 47, 48 and 49 bis (classification consultations, the Consejo de Clasificación Arancelaria, criteria published within 30 days, resolutions within three months, advance rulings under treaties), checked against the hash-verified text with the DOF 19-11-2025 reform, and links SNICE's treaty page. No preferential rate is shown.
- The record page no longer announces two status messages while the SCIAN class loads, which made two record tests depend on load timing.
- `/trade-analytics` ranks 2025 merchandise trade by SCIAN 2023 class, joining DataMéxico's HS6 trade (BCMM) with INEGI's TIGIE-SCIAN table. A subheading counts toward a class only when all its Tariff codes share it; the page states how much value was assigned, ambiguous or outside the table. Built by `scripts/build_scian_trade.py`.
- Fraction and NICO record pages show INEGI's TIGIE-SCIAN correlation (2025 update, SCIAN 2023 classes), loaded only on those pages and presented as a statistical correlation; a code missing from the table is reported, not inferred.
- `/trade` shows the legal basis of each line of the estimate (Ley Aduanera arts. 64, 65 and 80; LFD art. 49; LIEPS art. 14; the Ley del IVA without an article until its text is checked) and adds notes, with no figures, on prevalidation (LA 16-A, RGCE rule 1.8.3), the guarantee for a value below the estimated price (LA 86-A, fr. I) and the customs regime (LA 90).
- `/moa` links the Ley Aduanera articles that frame customs clearance (16-A, 35, 36, 36-A, 40, 59-A and 90), each with a short summary checked against the Cámara de Diputados text (last reform DOF 19-11-2025), plus VUCEM.
- `/learn` explains that the classic SIAVI is a historical reference: SNICE's notice says it stopped updating in February 2022, with data through November 2021. The notice is listed among the official sources.
- `/trust` shows the source monitor as **Incompleto** when its last automatic run ended green but warned that DOF discovery was incomplete (untitled notes without index evidence, unreadable SIDOF dates or pending backfill). If the run's warnings cannot be read, the row shows as unavailable instead of passing.

### Compatibility

- Clarify the static HTTP API and independent SDK/data versions in the PyPI description; certify default latest dataset resolution before and after production publication.

- The packaged CLI accepts immutable intraday dataset revisions such as `data-2026.12.13.r0001`. The package release workflow downloads and verifies a revised six-asset dataset with the installed TestPyPI wheel before production publication.

### Removed

- The dynamic `/v1` API on Vercel, its weekly Neon sync cron and the `arancel_mx.operational` projection (`api/operational.py`, `api/sync_operational.py`, `scripts/promote_operational_release.py`, the `operational` extra and the `psycopg` pins), retired on 2026-11-20 ahead of the announced 2027-01-31 sunset. `/v1/meta`, `/v1/sections` and `/v1/chapters` redirect permanently to `/data/v1`; any other `/v1/...` redirects to `/documentation`; `/healthz` and `/readyz` no longer exist on Vercel. The static data API under `/data/v1` and the FastAPI server in `arancel_mx.api` are unchanged. The Neon database and the Vercel variables are no longer used and can be deleted (see `docs/operations/v1-sunset.md`).

### Fixed

- `/wiki#immex` presented one IMMEX 4.0 detail, a half-yearly risk evaluation, as settled, and did not say that the reform is unpublished. The section now states that IMMEX 4.0 is a proposal, not a rule in force. On 2026-12-15 SNICE's DOF history listed no IMMEX 4.0 or Regla 8.ª instrument; the last change to the Secretaría de Economía's foreign-trade rules Acuerdo was on 2026-11-24; and the 3 December change cited by sector presentations does not appear. Summaries disagree on the evaluation period (half-yearly or quarterly) and on the temporary Regla 8.ª deadline (13 or 15 days), so no period or deadline is given as law.
- `/trust` said "Ninguna tarea requiere atención" when GitHub refused some of its anonymous API requests (60 an hour per IP address): those jobs showed "Sin datos" as if they had no runs. A refused request now shows "No disponible", and the summary says how many jobs could not be checked, with a link to the runs. Successful answers from the GitHub API are reused for 10 minutes per browser session on `/trust` and `/changes`, so reloads and route changes do not spend the limit.
- Accessibility: the scroll-linked section reveal faded text in over a share of the section's height, so on a tall section such as the release audit table on `/release-analytics` the heading and first rows stayed translucent while on screen (axe found 59 contrast failures at 1366x900). The reveal now moves sections without fading them.
- Accessibility (WCAG 2.1 AA), found with axe on 20 routes in the light and dark themes: the brand green (`#00855a` → `#006f4a`) and muted grey (`#61707c` → `#5a6874`) were below 4.5:1 on their tints (active navigation, pressed filters, release pill, active code part); dark-theme primary buttons had white text on light blue (1.95:1) and now use dark text; two dark-theme home badges and the trade-structure chart labels were darkened or switched to white. The quick-search button's accessible name now contains its visible text ("Abrir Búsqueda rápida Ctrl K") and declares its shortcuts; on small screens its label is visually hidden instead of removed. `tests/test_frontend_contrast.py` pins the fixed pairs.
- `docs/architecture.md` and `docs/release-process.md` described two retired behaviours: the dynamic `/v1` API as deprecated (it was retired on 2026-11-20) and a same-day second change as failing with `release_tag_collision` (it ends in `no_change` at the `deferred` stage since #244).
- The "rate in force since" date of about 450 fractions is now the first day of the unbroken run of the same rate, instead of the date of the latest decree. When a staged-rates decree (published earlier) also mentions the fraction, the run is followed back through the later temporary and modifying decrees that governed every day in between, and stops where the base text or a different rate governs. For example, 5208.19.91 (35 % since the 2024 decree, renewed on 24 April 2026) now reads "since 2024-04-23", not "since 2026-04-24". The legal registry version changed so the next daily run publishes the corrected dates.
### Changed

- Negative tests for every source-archive rejection in `certify_bundle`: duplicate members, a missing or invalid `source_capture.json`, malformed rows, unsafe or duplicate filenames, a missing captured source, an unregistered extra file and a duplicate `source_document_id`.
- Negative tests for every rejection in `certify_duckdb`: missing public view, a dropped public column, a missing or unvalidated `dataset_release` row, duplicate or blank `record_id` in the view, manifest metadata or row-count mismatches, a missing file, a non-mapping manifest and an unreadable file.
- Negative tests for the `certify_bundle` download checks: CSV header and row shape, invalid or non-array JSON, row count, duplicate, blank or non-string `record_id`, CSV/JSON id sets, an id DuckDB has that the downloads lack, and malformed `manifest.source_documents`.
- Negative tests for the `certify_bundle` amendment-provenance checks: an unregistered amendment role, a registered amendment under the wrong dataset key and source registry version drift.

- Negative tests for every fail-closed check in the source registry (plain HTTP, host outside the allowlist), the build's release-metadata gate and `verify_release`, none of which any test exercised before. `docs/platform/test-coverage-boundaries.md` maps each critical boundary to its code, tests and measured coverage.

- `source-monitor.yml` runs once a day at 13:17 UTC (07:17 in Mexico City) instead of every 30 minutes, at the owner's request: the official pages it watches change at most daily, and GitHub was running the 30-minute schedule only every 3 to 4 hours. The watchdog and `/trust` now flag it after 48 hours without a run instead of 12.

- `scripts/monitor_sources.py` reads the registered pages through `load_source_registry()`, which rejects non-HTTPS URLs and hosts outside each entry's allowlist, instead of parsing the raw JSON. The pages it checks are unchanged. `docs/platform/source-registry-consumers.md` maps every reader of the operational source registry; `tests/sources/test_registry_consumers.py` fails when a new reader is not listed.

- `/maps` data freshness: `.github/workflows/trade-maps-freshness.yml` runs `scripts/build_trade_maps.py --check` every Monday. It has read-only permissions and fails when an official source has a newer period than the committed data; the automation watchdog and `/trust` track it.
- The automation watchdog and the `/trust` status panel read the newest *automatic* run of each job: the scheduled one or the one chained after the data pipeline (the release and NOM canaries and the PyPI freshness check now also run after every successful pipeline). Manual runs still never count, and a chained run skipped because the pipeline failed is not a result. A failing post-pipeline canary therefore opens an alert instead of waiting for the next scheduled run. Each job still costs one GitHub API request.
- A scheduled automation watchdog (`.github/workflows/automation-watchdog.yml`, every 3 hours) keeps one `automation-alert` issue per scheduled job. It opens the issue when the newest scheduled run on main failed or the schedule stopped running, updates it quietly while the state holds, comments when the state changes, and closes it when a later scheduled run passes. Manual runs never count. The data pipeline keeps its own failure alerts and is watched for stalls only. Only that job has `issues: write`. `/trust` lists the watchdog next to the jobs it watches, and a test keeps both job lists and thresholds equal.
- `/changes` lists the DOF publications the daily watch detected that are still waiting for human review, apart from the timeline and never counted as changes. It reads only open `dof-candidate` issues opened by `github-actions[bot]`, rebuilds links from the issue and DOF note numbers, and says how many are later than the reviewed inventory. `/trust` shows the newest scheduled run on main (manual runs do not count) of the data pipeline and the five canaries (passing, failed, running, no recent runs, no data), so a stalled or failing job is visible on the site. Both read the public GitHub API from the browser, the host the CSP already allowed; when it fails, the pages keep working and link to GitHub.
- `/feeds/dof-changes.xml` is an Atom feed of the DOF instruments that change the Tarifa (the same ones as `/changes`), newest first, with publication and entry-into-force dates, operations and links to the detail page and PDF. It is generated with the frontend and dated by the newest DOF date, so rebuilding without new instruments changes nothing. `/changes` links to it and announces it in its `<head>`; Vercel and the self-hosted server serve it as `application/atom+xml`.
- The static data API publishes `/data/v1/openapi.json`, an OpenAPI 3.1 description of every file of the release tree (paths, `{chapter}`/`{pair}` parameters and a JSON Schema for each file). Record, note, section and provenance schemas come from the pydantic models that serialize the files; a test validates every exported file against its schema and fails on undocumented keys. The file is deterministic and listed in `manifest.json` (additive; static format 1).
- Vercel sends a `Content-Security-Policy` header: scripts only from the site plus the SHA-256 of its two inline scripts and its font-loading handler, styles and fonts from Google Fonts, data from the site, GitHub Pages and the GitHub API, no framing, no plugins. It was first shipped as report-only; enforced in Chromium on 21 routes locally and then on the PR's Vercel preview (including Vercel's insights scripts) it produced no violations, while a control with an injected inline script and an external image was reported. A test fails when an inline script changes without its hash.
- The INEGI statistics sections of `/trade-context` (balance, structure and the state map) load with that page instead of with every page: the main bundle goes from 534 kB to 463 kB (173 kB to 147 kB gzip).
- `/data/v1/meta.json` adds `legal_certification` (`{"status": "not_certified", "note": ...}`), additive under static format 1. `release_verified` covers manifest, SHA-256 and structure only; the new field states in the contract that no release is legally certified, and `build_static_api` has no parameter that can claim otherwise. The trust page and `/release-analytics` show it, and read a missing field as not certified.
- `/release-analytics` audits the published release and its comparison with the previous release in the browser (identity, verification, SHA-256 of the comparison files against `manifest.json`, declared counts against the change list) and shows change figures only when every check passes. `/documentation` describes each of its eight documents instead of one generic sentence. `scripts/audit_glossary.py` inventories the glossary and compares it with a dated official capture without editing it.

- Search: the current rows and their normalized descriptions are built once per database file and reused while the file is unchanged (keyed by path, size and modification time; at most two files; never for in-memory databases). Repeated searches on a release drop from about 0.5 s to 10–40 ms with identical results (191 queries compared against the previous implementation on `data-2026.11.20`).

- The app's web fonts no longer load through a CSS `@import` (which chained the font sheet behind the app sheet and blocked the first paint); `index.html` preconnects and loads them without blocking, and every generated route page inherits it. In a local mobile-simulated Lighthouse run the explorer went from performance 72 to 85-86, first contentful paint from 4.4 s to about 3.0 s and render-blocking time from 1.65 s to under 0.3 s.
- A weekly Lighthouse check (`lighthouse-weekly.yml`, `scripts/lighthouse-check.mjs`) fails when accessibility, best practices or SEO of the public pages fall below their floor, and only reports performance.
- When the SE foreign-trade annex cannot be read on a day the tariff changes, the release carries the NOM rows of the previous release unchanged (`nom_annex.status = carried_forward`, with `carried_from`), only after proving that release's database against its manifest SHA-256, and the fraction page says which release they come from (decision 0004).

- The import estimator (`/trade`) absorbs the standalone `calculadora-aranceles-mx` calculator. A new "Moneda, DTA de cuota fija y cuota compensatoria" section lets you capture the customs value in USD with a declared exchange rate (the result is always MXN), use a fixed-amount DTA instead of a rate, add a fixed-amount IEPS, and declare a compensatory quota; the quota and the fixed IEPS enter the IVA base, and the quota is itemized only when declared. Everything defaults to the previous behavior (MXN, ad valorem DTA), and `tests/e2e/trade-tools.spec.mjs` reproduces the calculator's numeric vectors.
- A DOF publication that sets rates now opens with a table of the chapters it touches, largest first: how many fractions of each chapter it sets and with which IGI values (for example, the December 29, 2025 reform sets 146 fractions of chapter 72, 126 of them at 35 %). A button on each row filters the fraction table below to that chapter. It summarizes the instrument and does not compare with the earlier rate, which the dataset does not hold.
- A fraction's page now lists the other fractions of its heading with their IGI (for example, 8517.13.01 shows the rest of 85.17), each one linking to its own page, with the first twelve shown and a button that reveals the rest in place. It is derived in the browser from the chapter file the page already loads, as a client-only `/v1/codes/{code}/siblings` resource, so the `/v1` `ficha` contract is unchanged.
- Each public page now has its own HTML file (`/learn` is served from `learn.html`, and so on for the 16 pages that are not dynamic) with that page's title, description, canonical address and share metadata already in the head. Before, every route started from the home page's metadata and the router corrected it after loading, which crawlers and link previews that do not run JavaScript never saw. The files are generated by `npm run build:frontend`, a test fails when one is out of date, and they are published on Vercel only (the wheel and the local app are unchanged). Records, chapters and single DOF publications still load from `index.html`.
- `/product` and `/moa-guide` now redirect permanently to `/app` and `/moa` on Vercel and in the local app, keeping the query string, instead of being corrected by a script after the page loaded.

- The explorer (`/app`) and the Features, Releases, Release analytics and Community pages now have their own tab title and search description, in both languages, taken from the words of their own page. They all shared the site-wide default, so five different pages looked identical in the tab bar and in search results. A contract test fails when a public page has no title of its own.

- The two release pages have descriptive addresses: `/pricing` is now `/releases` and `/analytics` is now `/release-analytics`. The old addresses redirect permanently (301) on Vercel and in the local app, and the sitemap lists the new ones.
- Every public page is now reachable from the navigation. The import estimator (`/trade`) has a header action next to "My records", Releases and Release analytics join the Data menu, and the footer is a four-column site map (Explore, Learn, Data, Project) that also lists Features and Community, which had no inbound link. A contract test fails when a public route or a navigation page has no link.
- DOF links now use `dof.gob.mx`. `www.dof.gob.mx` presents a certificate for another name, so browsers warned on every edition link of the changes page and on the source documents; the apex host has a valid certificate. The NICO coverage evidence URL in release metadata and the research capture script's daily-index request use the apex host too (the allowed-host lists still accept both).

- Motion polish for the everyday controls, following a shared set of tokens (`--motion-fast` 120 ms, `--motion-ui` 200 ms, `--motion-exit` 160 ms, `--motion-standard` 240 ms, `--motion-slow` 360 ms): the header dropdowns now grow from their own button, start at 0.95 scale and also animate out, about 20% faster than they enter, and a closed panel leaves the tab order and the click targets; the quick-search dialog enters in 240 ms without overshoot; buttons, chips and the search trigger press to 0.97 on a calm ease-out instead of the spring; and the "copied" pulse is subtler (1.035). The spring stays for the playful home tiles and figures. Everything still switches off under `prefers-reduced-motion`, and the motion contract test pins the new rules.
- The site now publishes `/sitemap.xml` (the 18 canonical public pages, no aliases) and points to it from `robots.txt`, so the pages that are not in the header menu (`/features`, `/pricing`, `/analytics`, `/community`) are discoverable. The local app now also answers `/product` like Vercel does, and a test keeps `frontend/src/routes.js`, the `vercel.json` rewrites, the local app and the sitemap in agreement.
- The trade desk (`/trade`) now follows the light or dark theme chosen on the rest of the site (it reads the saved `theme` before painting) and has dark styles; text contrast was measured in both themes and the remaining teal text uses the darker teal. Firefox and WebKit (Safari's engine) now run a smoke suite (`tests/e2e/cross-browser.spec.mjs`) in a separate non-required `cross-browser` job of `ci.yml`; `npm run test:e2e` stays on Chromium.
- The trade balance section now computes every figure from INEGI's monthly series (33860 exports, 33861 imports, 33229 balance) instead of a hand-typed table: the last ten complete years are summed from the months (for 2016–2025 they equal INEGI's annual table to the decimal), plus the year to date and the last three months. On Vercel the new `api/trade_balance.py` function reads the token from the `INEGI_TOKEN` environment variable, returns only those series (cached six hours at the edge) and never exposes the token; the page then shows "live data". If the function is missing or fails, the page keeps a saved copy of the same data.
- `npm run build:trade-balance` rewrites that saved copy (`frontend/src/trade-balance.json`) from the API. It reads the token only from `INEGI_TOKEN`, never prints or stores it, retries through curl when an antivirus breaks Node's certificate check, and `--dry-run` shows the result without writing. The page text no longer hard-codes the year and says "fell" when a figure drops.
- A record page now names its fraction in the tab title and in the shared description (for example "8517.13.01 · Teléfonos inteligentes"), and the trade desk carries canonical and share metadata like the other pages.
- The Learn menu now opens with a "Guía para empezar" page (`/learn`): an interactive reading of a tariff code level by level (chapter, heading, subheading, fraction, NICO), key concepts (LIGIE and TIGIE, the Harmonized System, IGI/IGE, the General Rules, National Notes, why a rate changes) checked against the LIGIE text and the SNICE page, links to the other learning pages and the official sources, in Spanish and English.
- The trade context page now shows INEGI’s annual merchandise trade balance for 2016–2025 (exports, imports and balance in millions of US dollars): the extremes and growth are computed from the data, a bar chart and a table with the source linked. The figures are INEGI’s published annual table, checked line by line against it. A second block adds January–September 2026 year to date and the last three months from INEGI’s bulletin of 27 October 2026 (preliminary figures, source linked); an automated monthly refresh through the INEGI Indicators API is not included yet.
- The trade desk now shares the explorer header, logo and palette. Addresses that are not site pages answer a real 404 (with a Spanish "page not found" screen) instead of the home page, each route keeps its canonical and share metadata in step, and the secondary routes (`/features`, `/pricing`, `/analytics`, `/community`) are written in Spanish and English. A record now has a small section navigation (summary, hierarchy, provenance) that keeps its place under the sticky header.
- One typography across the site: every heading (h1 to h3) uses the display face of the home page (Fredoka 600, tighter tracking) and balanced line breaks, and the trade desk drops its serif (Instrument Serif and Georgia) for the same faces. Also fixes found by reviewing real renders: the figure tiles no longer shrink the counter, the counters always end on the final number, the record tiles flow in one row, the "verified record ready" status is announced without showing as loose text, and the DOF changes page has room between its search and its timeline.
- Motion: spring easing modeled on SwiftUI (response 0.45 s, damping 0.72, sampled into CSS `linear()`), staggered entrances, scroll-driven reveal, animated counters on the figures page, view transitions between pages (the app now uses a data router so `<Link viewTransition>` works) and a shared-title transition from the DOF list to a publication. Everything is gated by `prefers-reduced-motion`, and Playwright runs with reduced motion. Large corners use continuous-curvature `corner-shape: squircle` where the browser supports it (Chrome and Edge 139+); other browsers keep `border-radius`.
- The Cambios page now lists the changes published in the DOF to tariff codes (26 instruments from 2022 to 2026) instead of this project's data releases, filterable by type, with a lookup of which publications touched a fraction. Each publication has its own page (`/changes/<id>`) with the fractions and rates it set (or the codes it touched), a link to the DOF edition of its date and a link to the original document. The data is generated by `npm run build:dof-changes` from `legal_instruments.json` and the instrument inventory; a node test fails when it is stale.
- New figures page (`/data`, "Cifras" in the Datos menu, and the Datos tile on the home page): key figures, fun facts and tables (chapters and sections with the most fractions, records per level) computed in the browser from the verified release's sections, chapters and search index, with the release version shown. The statistics live in `frontend/src/data-stats.js` and have a node test.
- The chapters page lists all 21 HS sections and 97 chapters from the verified index (it kept showing only the packaged Section I because the loaded data was never applied) and loads the HS4 families of a chapter from its data file when it is opened.
- Site, phase 1 of the redesign: the header has four items (Explorar, Aprender, Datos, Confianza) with dropdown groups on desktop and a grouped list on mobile, and My records moves to the header actions. The home page is one compact screen (search, verified examples as shortcuts, figures and four color-coded entry tiles) instead of the rotating evidence card. The record page gains a breadcrumb through its hierarchy and a copy-code button. The glossary gains an A–Z index and clamps long definitions. The misleading hard-coded `0` badge on the GitHub link is gone. A quick search (Ctrl/Cmd+K or `/`) reuses the explorer's verified search from every page. The record page shows its rates as color-coded tiles, folds long hierarchy descriptions and shows a skeleton while loading. The Trust, Documentation, Records, Changes and Chapters pages are now in Spanish by default, with English kept for the language switch.
- The built site now has a single committed copy, `src/arancel_mx/api/static/site/`. Vercel publishes it directly (`outputDirectory`), FastAPI serves it and the wheel ships it; `sync-frontend-static.mjs` writes only there. This removes the identical `website/` copy and the identical `docs/assets/visuals/` and `docs/assets/flags/` copies. The local FastAPI site also gains `site-brand.css` and the brand SVGs it was missing.

### Security

- `/v1/search` and `/v1/suggest` on Vercel reject `q` longer than 300 characters (the same bound as the FastAPI app) before loading the active release, and normalize each description once per row instead of once per query token.
- Release asset downloads must come from `https://github.com`, because the session sends the user's GitHub token. Downloads stop as soon as they exceed the asset's declared size.
- The Vercel cron secret is compared with `hmac.compare_digest`.
- Data-alert issues show diagnostic text in a code block, so text from an official host cannot add mentions, links or images.
- The Vercel build installs `psycopg` and `psycopg-binary` from `requirements/vercel.txt` with `--require-hashes`.
- Jobs that hold write tokens (`publish`, `notify`, and the production-certification boundary jobs) no longer restore the pip cache, which a read-only job that parses untrusted documents could have seeded. A workflow test enforces it.

### Added

- `/maps`, interactive maps of Mexico's foreign trade.
  - Federal map: the 32 states by INEGI state exports (ETEF, latest quarter and yearly change) or by 2025 customs exports, imports and balance from the Secretaría de Economía.
  - World map: Mexico's exports, imports, total trade and balance with each partner (INEGI BCMM, 2015–2025 and the 2026 year to date), with flows to the 10 largest partners and regional zoom. A second view shows every economy's own merchandise trade (World Bank, WTO data).
  - Each state or country opens a card: a trend line, main partners, and top tariff chapters linked to the explorer.
  - Every figure is copied from an official publication by `scripts/build_trade_maps.py`, which uses only the standard library; refresh with `npm run build:trade-maps`.
  - The colour ramps were validated for contrast and colour-vision deficiency in both themes, and every map has a table view.
- The static-site sync now removes any superseded Vite chunk, not only a fixed list of names. Older copies of `release-analytics-page`, `state-exports`, `trade-balance`, `trade-structure` and `dof-changes` chunks (about 70 files) were left in the published folder and are now gone.

- Record page: «Imprimir o guardar PDF» prints only the record (header, footer, tabs, filters and buttons hidden), opens collapsed sections such as the National Notes for the printout, writes link targets next to their text, and adds a footer with the page URL, the release and a not-official notice. Phase 2 of the record export RFC (#311).

- Static data API: the pages build now compares the release it publishes with the previous published release and adds `diffs/index.json` and `diffs/<from>--<to>.json` (the same report as `arancel-mx data diff --format json`) to `/data/v1`, listed and hashed in the static manifest. Both releases must pass verification; if the previous one cannot be resolved the index records the reason and no diff is published, and data publication is never blocked. Decision 0005; release-diff RFC (#308).

- CLI: `arancel-mx data diff --format markdown` renders the comparison report as a readable Spanish summary (not-a-legal-event notice, verification state, counts by change, a before/after table per code, auxiliary tables). A value that disappears is written as "sin valor", never 0, and release text is escaped. Release-diff RFC (#308).

- Explorer: the words of the search are marked in each result description (accents and case ignored, as search compares them; one-letter words skipped). The description text is unchanged and rendered as text, never as HTML. Search UX phase of RFC #312.

- CLI: `arancel-mx data export --to sqlite` writes the public views into one `arancel_mx.sqlite` (a table per view) with an `_export_columns` table recording each DuckDB → SQLite type mapping: text and NULL kept, booleans as 0/1, DECIMAL as its exact text, DATE/TIMESTAMP as ISO 8601. The manifest records the database SHA-256. Second phase of the SDK and exports RFC (#310).

- CLI: `arancel-mx nom <code>` lists the NOM rows that Annex 2.4.1 in the release gives for a fraction or NICO, with the same states as the record page (`listed`, `not_listed`, `not_listed_carried`, `unavailable`, `unknown`, `not_a_fraction`). A missing answer is never reported as "no NOM"; for a NICO each row says whether its NICO list names it. Next phase of the RRNA/NOM RFC (#302).

- CLI: `arancel-mx data export --dataset <release> --out <dir>` writes one Parquet file per public view of the release and an `export-manifest.json` with the source DuckDB SHA-256, the release verification state, and each file's SHA-256 and row count. Column types are kept (rate text stays text, NULL stays NULL, dates stay dates); the export is a derived local copy, not a release asset. First phase of the SDK and exports RFC (#310).

- Record page: «Copiar cita» copies a plain-text citation built only from the release identity in `meta.json` (tag, schema, verification state, release URL), the record and the consultation date. It writes no SHA-256 and points to the release `SHA256SUMS` instead; an unverified or unknown state is stated, never called verified, and the button is hidden when the release tag cannot be read.

- CLI: `arancel-mx data search-selfcheck` measures the current lexical search against the release itself (own code, dotted code and own description of an evenly spaced sample of fractions), reports non-distinctive descriptions separately, lists misses with their rank and records per-search latency. It is a retrieval baseline for the hybrid-search RFC (#312), not a classification benchmark.

- CLI: `arancel-mx ficha CODE --format markdown` writes a printable reference card from the verified release (literal IGI/IGE, rate validity, hierarchy, Annex 2.4.1 state and NOM rows, National Notes, sources with SHA-256) with a not-official notice; missing values are written as not published and data text is escaped. `nom_annex_status` moves from the static API builder to `consumer.query` so both use the same rule. Part of the record export RFC (#311).

- Record page and Markdown export: fractions state that IGI and IGE are the general LIGIE rates of the release, that a treaty preference applies only with proof of origin, and that the release has no preferential rates, with a link to the Ministry of Economy list of agreements. First step of the treaty RFC (#306) without inventing any preferential rate.

- CLI: `data diff --format json` also compares Annex 2.4.1 NOM rows and National Notes under `auxiliary`; a table a release does not ship, or ships with an older schema, is reported as `not_compared` with the reason instead of counting every row as added or removed.

- Record page: a «Notas nacionales» section shows, as plain text, the National Notes the release publishes for the chapter and its section, ordered by note number, flags the notes that cite the heading number literally («Menciona la partida 85.17»), says when the release has none, and links the DOF publication taken from the pipeline source registry. Phase 1 of the notes and SAT criteria RFC (#304).

- CLI: `arancel-mx data diff --from <release> --to <release>` compares the current rows of two releases (added and removed codes, description, IGI, IGE, unit and parent changes), compares values literally, reports `verified_snapshots` only when both releases passed remote verification, and states that a snapshot difference is not a legal event. First implementation phase of the release-diff RFC (#308).

- Record page: «Descargar ficha (.md)» downloads a Markdown record built only from the data the page loaded (release, code, description, unit, IGI/IGE literal text, rate validity, hierarchy, Annex 2.4.1 state and NOM rows, recorded sources) with a not-official notice. Missing values are written as not published, never as 0. Text is escaped and only http(s) links are kept. Phase 1 of the record export RFC (#311).

- Trade context: the page now tells the story with data. A headline states the conclusion of the annual balance, a strip shows each year’s surplus or deficit, and the annual table adds yearly change. A new section shows what Mexico imports and exports by kind of good (INEGI BCMM, January–September 2026), and another shows exports by state on a map drawn from INEGI’s Marco Geoestadístico, with three measures (share, per person, yearly change) and a table of all 32 states (INEGI ETEF, second quarter 2026; `scripts/build_state_map.py` rebuilds the outlines). Figures are saved copies from INEGI’s published bulletins; the live annual balance still comes from the INEGI API.

- CLI: `arancel-mx data nico-coverage` reports current fractions without published NICO descendants. The known Totoaba lag (DOF 2025-07-21) and any other gaps come from one shared policy in `arancel_mx.domain.nico_lag`, also used by the pipeline. No synthetic NICO codes are created.
- CLI: `arancel-mx data rate-validity` counts current fractions whose published `rate_effective_from` is present or absent, grouped by `validity_basis`. It does not invent dates.
- English README parity: current-status table (linking to the latest release instead of a pinned one) and citation guidance. It does not advertise commands that are not on this branch.
- `docs/hub-citation-guidance.md`: cite `dataset_tag`, `schema_version`, `release_verified`, and the SHA-256 from `SHA256SUMS`. Says what not to cite.
- `docs/static-api-parity.md`: the three readers and the test that locks them together.
- `docs/research/treaty-preferences-spike.md`: a side-asset schema for preferential rates. Not implemented, and forbidden from writing into `igi_text`.
- Richer `ficha` and `compare` examples in the CLI reference.
- Example script `examples/quickstart_duckdb.py`: verified `Dataset` lookup, hierarchy, search, and a citation built from `DatasetInfo` (`dataset_version`, `release_verified`, `schema_version`, `path`).
- Example script `examples/sql_chapter_audit.py`: read-only DuckDB audit of one HS chapter (level counts, undated fractions, fractions without a current NICO). It reports gaps and does not repair them.
- README: current-status table (links to the latest package and dataset release, so it never goes stale) and citation guidance for reproducible references.
- Chapter 98 (Operaciones especiales: 9801 to 9807, including 9803.00.01) now belongs to its own section. The LIGIE text has "Sección XXII" for it, but the section list stopped at XXI, so the chapters page never showed chapter 98. `/data/v1/sections.json` now lists 22 sections and a record in chapter 98 reports `section` XXII instead of none.
- The chapters page is now the full hierarchy: each chapter expands to its partidas (HS4), and each partida to its subpartidas (HS6), fracciones and NICO, with a "Ver ficha" link at every level. Before, it stopped at HS4 and, while a chapter loaded or if it failed, showed an invented family code (`85.01`); it now shows a loading or error state with a retry button. Checked in a real browser against the verified `data-2026.11.06`: all 97 chapters show 26,544 nodes, exactly the database's records below chapter level.

- The hierarchy tree on each record page now uses the official code notation everywhere (`85.17`, `8517.13`, `8517.13.01`, `8517.13.01 00`), the same as the page title and the published `formatted_code`; before, the tree and the search results wrote every pair with dots (`85.17.13.01`). It labels the 8-digit level "Fracción" and the 10-digit level "NICO" instead of "Fracción o NICO", and indents each level under its parent. The chapters page says "1 visible" and shows a one-chapter section as "15" instead of "15–15".

- Rate validity (vigencia): every fraction whose rate history is certain carries `rate_effective_from` and, when its rate is temporary, `rate_effective_to` (last day, inclusive); NICO rows inherit their fraction's dates. They come from `src/arancel_mx/sources/legal_instruments.json`, which holds the Tarifa rows of the original LIGIE 2022 (in force since 2022-12-12) and of every later DOF instrument that set general rates (tarifa07, tarifa09, tarifa10, tarifa11, tarifa13, ref01, ref02, tarifa15 and tarifa16), extracted from the Cámara de Diputados PDFs by `arancel_mx.parsers.decrees` and `scripts/extract_legal_instruments.py`. Row counts match what each decree declares about itself. On `data-2026.10.29`, 6,426 of 8,183 fractions get dates and all agree with SNICE; 1,756 stay undated because an instrument the registry does not model (the 2022-11-18 staged rates or an exemption decree) mentions them, and 1 because SNICE disagrees with the legal text (1005.90.04). The manifest summarizes this in `rate_validity`, a registry change triggers a new release, and the record page on the site shows the validity.
- Expired rates: SNICE still publishes a 50 % export duty on white maize (1005.90.04) that two temporary decrees set and that expired on 2023-12-31. `src/arancel_mx/sources/rate_corrections.json` restores the duty the DOF text sets today (IGE Ex. since 2024-01-01), citing the DOF PDFs (URL and SHA-256). A correction applies only while SNICE still publishes exactly the recorded duty. The manifest summarizes it in `rate_corrections`, and a registry change triggers a new release.
- Search results show each row's heading path (HS4 › HS6 › fraction) above its description, so the 1,648 fractions published only as "Los demás." say what they cover. The record page already showed the full hierarchy.
- The official build runs on DuckDB 2.0. Every database is created with `storage_compatibility_version = 'v1.0.0'`, so published files still open in DuckDB 1.1, the package's floor; the floor test now builds its fixture through the same `init_tariff_db` path.
- Description errata: SNICE publishes two typos the DOF text does not have (03048902 "intesivo", 39079908 "solidos"). `src/arancel_mx/sources/description_corrections.json` records each with the exact SNICE text, the corrected text and the DOF PDF (URL and SHA-256) that supports it. A correction applies only while SNICE still publishes exactly the recorded text; otherwise it is reported as stale. The manifest summarizes this in `description_corrections`, and a registry change triggers a new release.
- Static, read-only data API generated from each verified release (`arancel-mx static-api build|verify`, `arancel_mx.static_api`). It has one file per HS2 chapter, a search index and a SHA-256 manifest, and uses the same response models as `/v1`. It is published to GitHub Pages and served by Vercel at `/data/v1` through a rewrite, and by the FastAPI app at `/data/v1`. See decision 0002.
- Daily DOF watch through the official SIDOF web services (`arancel_mx.sources.sidof`, `scripts/watch_dof.py`). It opens one `dof-candidate` issue per new tariff-relevant DOF note for human review.

- Public FastAPI HTTP service with an explicit `/v1` contract over the existing verified `Dataset` facade. The service is GET-only, read-only, requires no API key, and exposes lookup, ficha, hierarchy, provenance, search, suggest, chapters, National Notes, health/readiness, OpenAPI, and metadata endpoints.
- FastAPI Cloud deployment metadata via `[tool.fastapi]` and an import-safe `arancel_mx.api.app:app` entrypoint. Production startup requires an explicit immutable `ARANCEL_MX_API_DATASET` such as `data-2026.08.15`; there is no silent `latest` fallback.
- API responses preserve tariff/NICO string identity, official IGI/IGE literals, source provenance, scorer metadata, and the retrieve-only classification disclaimer. The HTTP layer does not expose source capture, update, reconciliation, release publication, live VUCEM compare, or WCO download.
- FastAPI Cloud runtime is pinned to Python 3.13 with `.python-version` while package metadata continues supporting Python 3.11+. Clean-install certification imports the FastAPI entrypoint from built wheel/sdist artifacts.
- Description `search` ranks matching HS2 chapters first, then current rows under those chapters (`scorer_version` `"1"`, 0–1 `confidence` for analytics). Exact code/prefix ranking is unchanged. Not a classification.
- `arancel-mx --dataset path.duckdb` opens a local DuckDB file for query commands. Missing files fail closed. `package_consumer_probe.py --forbid-src-layout` rejects editable `src/arancel_mx` installs.
- `arancel-mx suggest` / `Dataset.suggest` retrieve ficha plus national notes for the top matches (prefer `fraccion8`). Retrieve-only; a human or their own model classifies.
- Optional local WCO HS 2022 PDF cache for reading support. Not legal identity, not DuckDB, not `source_registry.json`. Copyright remains WCO. `arancel-mx wco cite 61|gir` prints the URL (and cache path if present) without downloading; `wco download` stores the PDF (`--offline` fails closed).
- Search and suggest tables share the hit banner `--- i/n  CODE  score=…  confidence=…  scorer=1 ---`. Search prints one compact line (no ficha). Suggest still prints ficha, national notes, and the WCO support URL. Empty suggest prints the retrieve-only disclaimer then `No results.`
- `search`, `suggest`, and `compare` remain retrieval and verification tools with no classifier or LLM dependency. They do not perform or claim tariff classification, and no external classifier integration is included.
- Scheduled published-bundle canary (`47 12 * * *`): runtime install without extras, then `data download` + `data verify --bundle` against the latest public `data-*` release, then `arancel-mx suggest reproductores --offline`, then `arancel-mx wco cite 01`.
- Official `data-*` capture fetches SNICE national-notes HTML and materializes `arancel_mx_national_notes`. GIR, section/chapter notes, and reglas complementarias remain unpublished.
- Documented GitHub review extensions as install-only, `sha256sum -c SHA256SUMS` copy-paste, and `linguist-generated` for `.xls` fixtures.
- `docs/external-consumption.md` uses `arancel-mx data verify --bundle` after `data download`; `sha256sum -c SHA256SUMS` is for a full GitHub Release directory.
- English section in `TERMS.md`, GitHub issue form `.github/ISSUE_TEMPLATE/open_source_release.yml`, and a tighter tracked-text PII/secret scan.

### Changed

- A second data change on the same UTC day no longer fails the pipeline with `release_tag_collision`. Release tags are immutable and name one day, so the run ends as `no_change` (stage `deferred`) and the change publishes with the next daily run.
- The official data pipeline runs daily instead of weekly; unchanged sources still end as `no_change`.
- The frontend, trade desk and hub scripts read `/data/v1` instead of `/v1`.
- Documentation describes only the current GitHub-first architecture. New canonical `docs/architecture.md` (macro and micro view), `docs/documentation-style.md` (Spanish, one canonical document per topic) and `docs/operations/v1-sunset.md` (the deprecated `/v1` runtime and its retirement steps). Maintainer and consumer guides are written in Spanish.
- `scripts/check_public_service.py` and the published-bundle canary probe the static data API under `/data/v1` instead of the deprecated `/v1` routes.
- Ponytail over-engineering audit applied: internal subpackages no longer re-export their modules from `__init__.py` (the public API stays `arancel_mx` and `arancel_mx.consumer`), duplicated helpers were merged (`atomic_write_json`, `fold_key`, `sha256`), and dead code was removed (`COMMANDS`, unused SIICEX constants and parameters, `certification/reports.py`, a duplicate OpenAPI error map, the broken `scripts/recover-glossary-from-bundle.mjs`). Ruff now enforces all pyflakes rules, so unused imports and variables fail CI.
- mypy now runs with every error code enabled. The 33 `arg-type` and 3 `attr-defined` findings that were tolerated through `[tool.arancel_mx.type_error_budget]` are fixed, and the budget script, its CI step and its tests are removed. Values read from DuckDB, JSON or HTTP are narrowed with `isinstance` and fail with `TypeError` instead of being passed through unchecked; `/v1/meta` returns 503 when the served dataset lacks a version instead of an invalid response.
- Official build pins refreshed: build 1.6.0, filelock 3.32.4, httpx2 2.12.0, idna 3.19, ruff 0.16.4 and urllib3 2.8.0 (`requirements/production-build.txt`), plus source-map-js 1.2.2 in `package-lock.json`. The API runtime CI job now takes its pytest and httpx2 versions from that constraints file instead of repeating them.
- Live docs match in-tree `0.3.3` vs PyPI `0.2.0`: cache paths, `compare`, national notes, the public source tree, and the FastAPI v1 consumption boundary.
- Documented `/releases/latest` as `data-2026.08.15` (six public assets), Diputados `law_reform` 2025-12-29 / `tariff_decree` 2026-04-23 from that manifest, and that the PyPI long description is frozen at the `0.2.0` upload.
- Development tests use `httpx2` with Starlette's current TestClient path; base package runtime stays independent of that test-only compatibility dependency.

### Deprecated

- HTTP `/v1` on the Vercel deployment (`arancel-mx.vercel.app/v1/*`). Responses carry `Deprecation`, `Sunset: Sun, 31 Jan 2027 00:00:00 GMT` and a `Link` to the static data API. After the sunset date the Vercel functions, their cron and the Neon database are retired. The FastAPI server in `arancel_mx.api` stays available for self-hosting.

### Removed

- Obsolete documents: `todo.md`, completed plans and specs under `docs/superpowers/`, `docs/public-product-sprint.md`, `docs/verification/`, `docs/vercel-centralization.md` and `docs/integration-handoff.md` (their still-valid content moved to `docs/architecture.md`, `docs/sources.md` and `docs/operations/v1-sunset.md`).
- Unused `railway.toml`, the unreferenced `arancel_mx/api/static/index.html` page and the legacy `website/assets/hub-search.{js,css}` files that the site no longer loads.
- Dropped test-only `reportlab` and `PyYAML` from the `dev` extra; parser tests use committed PDF fixtures and workflow contracts read YAML as text.
- Unused staging promotion path, warehouse-only DDL, SNICE HTML crawler, SIICEX↔VUCEM adapter types, parse-reuse helper, demo-generation workflow, and `current_resolver_probe`.

### Fixed

- The `maintainer` and `dev` extras cap PyMuPDF at `<2`, and Dependabot ignores 2.x. PyMuPDF 2.0 returns table cells without spaces and splits `01.01` into `0101` and `.`, which corrupted the LIGIE PDF codes and descriptions; `get_text()` is unchanged. A test keeps the range, the pin and the Dependabot rule in agreement.
- The `gh-pages` tree carries a `vercel.json` that turns off Vercel Git deployments for that branch. Every data publish used to start a Vercel build that failed with `FASTAPI_ENTRYPOINT_NOT_FOUND`.
- The deprecated `/v1` API stopped at `data-2026.09.14`: the weekly Vercel cron inserted the 26,641 records one statement at a time, about 146 s at 4 ms of database latency against the 60 s function limit, so every promotion timed out and rolled back. Records are now inserted with one batched `executemany` (3.1 s in the same conditions), and a failed sync logs the error type and message instead of a generic line.
- The daily DOF watch never read SIDOF: `decode_fetched_text` rejected its `application/json` responses as non-text, so every day failed. JSON is now decoded as text.
- The `pages` job created `gh-pages` only after redirecting the build summary into `out/`, which does not exist on a fresh checkout; it now creates the directory first.
- The official data pipeline could not publish `data-2026.10.23`: the publisher imported `certify_bundle` from `arancel_mx.certification`, which no longer re-exports it, and failed before uploading. The workflow imports it from `arancel_mx.certification.bundle`, and a new test imports every `from arancel_mx… import …` quoted in workflows and docs so such a break fails CI.
- The static data API is published to `gh-pages` even when the daily pipeline ends as `no_change`. Before, only a new release created the branch, so `/data/v1` returned 404 and the published-bundle canary failed. Pages publication is now its own `pages` job (the only one with `pages: write`), skips the push when `gh-pages` already serves the latest release, and masks the push credential.
- Preserve National Note applicability (`section` vs `chapter`) from materialization through DuckDB, the consumer API, and FastAPI. Newer clients remain compatible with older immutable datasets by reporting legacy note scope as unresolved instead of inferring legal scope.
- OpenAPI now documents the sanitized `ErrorEnvelope` used by handled 400/404/422/500/503 responses and typed health/readiness schemas, including the legitimate 503 not-ready response.
- Official capture, `check-updates`, and documented-URL probes share `build_official_session()`: urllib3 retries connect/read only (`status=0`, backoff 0.5, `total=6`) and HTTPS `DEFAULT:@SECLEVEL=1` for weak-DH gob.mx hosts. HTTP 4xx/5xx stay fail-closed. Script-level URL probes no longer stack a second 3-attempt loop on those transport retries.
- `prepare_release_archive()` stages the source archive, `SHA256SUMS`, and latest pointer before replacing anything in the release directory, so a failed copy leaves the original checksums and no dangling `official-sources.tar.gz`. Cleanup still removes the staging directory if restoring checksums fails.
- `verify_sources()` rejects non-object `source_capture.json` rows with `ValueError` instead of `AttributeError`.
- xlrd integral numeric cells stringify without a `.0` suffix, so a 7-digit `.xls` code is rejected instead of publishing a different 8-digit identity.
- Restored `from arancel_mx.consumer import Dataset` and the other public consumer re-exports.
- Dependabot no longer requests repository labels that do not exist.
- Documented-URL checks wait 1.5s then 3s between connection retries, then retry only the URLs that failed the first pass.
- Package certification retries the exact TestPyPI candidate for up to 10 minutes on each Ubuntu, Windows, and macOS runner before resolving runtime dependencies solely from PyPI. A credential-free sparse checkout now supplies only the versioned certification helper to each otherwise clean runner; it is executed by absolute path and is never installed or added to `PYTHONPATH`. This replaces the insufficient global Simple-index substring check, which could observe the candidate before independent pip clients could resolve it.

## [0.3.8] - 2026-12-14

- Same-day dataset revisions (`data-YYYY.MM.DD.rNNNN`) are supported. See [package release](docs/package-release.md). Full list of changes: [`pkg-v0.3.7...pkg-v0.3.8`](https://github.com/jccontrerasg08-cpu/arancel-mx/compare/pkg-v0.3.7...pkg-v0.3.8).

## [0.3.7] - 2026-08-21

- Full list of changes: [`pkg-v0.3.6...pkg-v0.3.7`](https://github.com/jccontrerasg08-cpu/arancel-mx/compare/pkg-v0.3.6...pkg-v0.3.7).

## [0.3.6] - 2026-08-21

- First 0.3.x release on PyPI after 0.3.0. Full list of changes: [`pkg-v0.3.0...pkg-v0.3.6`](https://github.com/jccontrerasg08-cpu/arancel-mx/compare/pkg-v0.3.0...pkg-v0.3.6).
- `0.3.1` to `0.3.5` were tagged but are not on PyPI; `0.3.3` to `0.3.5` exist only on TestPyPI and must not be reused (see [package release](docs/package-release.md)).

## [0.3.0] - 2026-08-13

### Added

- `TERMS.md` and `opensource-checklist.md` for the Apache-2.0 public-release walkthrough.
- Package publish workflow blocks PyPI on an OS × Python matrix after TestPyPI: Ubuntu, Windows, and macOS × CPython 3.11, 3.12, and 3.13. The required PR `test` job stays single-cell Python 3.11 on Ubuntu.
- National-notes HTML parser and materialize path for `arancel_mx_national_notes`. GIR, section/chapter notes, and reglas complementarias remain unpublished.
- `arancel-mx compare` / `Dataset.compare` diffs HS6, MX8 (`fraccion8`), and NICO against VUCEM HTML sheets. The dataset column is the GitHub `data-*` release as read by the CLI. VUCEM is informative, not legal identity.

### Removed

- Dropped `platformdirs` from the consumer runtime; cache paths use `XDG_CACHE_HOME` / `LOCALAPPDATA` / `~/Library/Caches`.
- Dropped `pandas` from the maintainer extra; workbooks are read with `openpyxl`/`xlrd`.
- Removed leftover pandas pins (`numpy`, `python-dateutil`, `six`) from `requirements/production-build.txt`.
- Removed the deprecated maintainer `update` CLI alias. Use `check-updates`.
- Removed shipped Superpowers plan/spec files under `docs/superpowers/`. Live contracts remain in `docs/`.

### Release status

Historical TestPyPI candidates only. `pkg-v0.3.0` uploaded to TestPyPI but did not reach PyPI because macOS queried the Simple index before the new version propagated. `pkg-v0.3.1` added a global readiness check, but its direct Simple-index observation was still earlier than some independent pip clients. `pkg-v0.3.2` added bounded per-runner retries but did not reach PyPI because the clean runners had no checkout from which to execute the versioned helper. None of these candidates reached PyPI. The unchanged package source continues as the `0.3.3` in-tree candidate with a credential-free sparse helper checkout and bounded per-runner installation retries.

## [0.2.0] - 2026-08-12

### Fixed

- Persist classification effective dates and non-core staging roles into DuckDB instead of dropping them during promotion.
- Store full source documents in `dataset_release.source_documents_json` and clear stale ancillary tables when rematerializing a release.
- Reject public datasets that contain more than one current row for the same tariff code.
- Fail closed on undated DOF ledger links, unresolved two-row LIGIE tariff headers, and inexact SIICEX/VUCEM fraction matches.
- Keep identical source captures idempotent when only `retrieved_at` changes, and require `YYYY.MM.DD` dataset versions in the official pipeline runner.
- Treat invalid local cache tags as version-not-found errors, serialize offline cache reads, and let `--no-offline` override `ARANCEL_MX_OFFLINE`.

### Added

- Public `Dataset` API for exact lookup, text search, hierarchy navigation, provenance, local file opening, and verified managed datasets.
- Consumer CLI commands for `data download`, `data status`, `data list`, `data update`, `data path`, and layered `data verify`.
- `lookup`, `search`, `parent`, `children`, and `provenance` CLI commands with deterministic table, JSON, and CSV output.
- `arancel-mx doctor` diagnostics with stable HEALTHY, DEGRADED, and UNHEALTHY exit semantics.
- Strict offline operation after a dataset has been downloaded and verified.
- Transactional cache promotion, release pinning, SHA256 validation, manifest checks, DuckDB structural verification, and exact six-asset bundle certification.
- Cross-platform cache configuration and a PEP 561 `py.typed` marker for the public consumer API.
- Tag-driven `publish-python-package.yml` workflow that builds the distribution once and publishes it to TestPyPI, then to PyPI for final tags after manual approval, using Trusted Publishing (OIDC) with no stored upload tokens.
- `scripts/validate_package_tag.py` tag/version validator and a `docs/testpypi-pypi-setup.md` Trusted Publisher setup checklist.

### Changed

- Prepared public package metadata for the PyPI `0.2.0` candidate.
- Reduced the default consumer dependency surface to DuckDB, filelock, platformdirs, and requests.
- Moved ETL/build-only dependencies to the `maintainer` and `dev` extras while keeping maintainer commands available through lazy imports.
- Python package releases and tariff dataset releases are explicitly versioned and published through separate channels.

### Release status

Trusted Publishing uploaded `arancel-mx==0.2.0` to PyPI on 2026-08-12. The original 2026-08-11 design's full external OS/Python matrix was not a blocking gate for that upload. The `0.3.0` TestPyPI candidate introduced Ubuntu/Windows/macOS × CPython 3.11–3.13 as a blocking publish gate. After the `0.3.1` global readiness check proved insufficient, `0.3.2` performs bounded candidate-install retries on each matrix runner before dependencies resolve from PyPI.
