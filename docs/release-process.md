# Proceso de publicación

Este documento es el runbook del pipeline operativo de datos LIGIE/NICO. Describe sus controles técnicos de build, bundle, release y API estática, no una certificación jurídica nacional completa. La evolución a una plataforma legal nacional y sus gates aún pendientes se documentan en [CURRENT-STATUS](platform/CURRENT-STATUS.md).

`arancel-mx` usa un pipeline autónomo y fail-closed. El workflow de producción es **Official data pipeline**, definido en [`.github/workflows/official-data-pipeline.yml`](../.github/workflows/official-data-pipeline.yml). Corre a diario con cron `5 6 * * *`, `17 11 * * *`, `47 17 * * *` y `30 0 * * *` ([decisión 0002](decisions/0002-arquitectura-github-primero.md)) y también admite `workflow_dispatch`. Una ejecución sin cambios de fuente termina como `no_change`: omite la creación de una release nueva, pero el job `pages` puede seguir ejecutándose para materializar la última release en `gh-pages`.

El workflow tiene cuatro jobs principales. `notify` se ejecuta con `always()` y no depende de que `publish` haya tenido éxito:

```text
build-and-verify ──┬── built ──► publish ──┐
                   │                      ├──► pages ──► gh-pages / API estática
                   └── no_change ─────────┘
          notify (alertas y vigilancia DOF; ejecución independiente)
```

`publish` sólo procesa un bundle nuevo (`built`). `pages` se ejecuta tanto después de un `built` publicado como en `no_change`, para materializar la release previa.

Las ejecuciones que pueden mutar (cron y `publish=true`) comparten un único grupo de concurrency y nunca se solapan. Los dry runs usan un grupo propio por ref: GitHub mantiene una sola ejecución pendiente por grupo y cancela la anterior, así que compartir el grupo permitiría que un dry run manual desplazara en silencio una ejecución de producción encolada.

> La publicación automatizada sólo debe activarse en producción después de habilitar release immutability y las protecciones de `main`. El modo manual `workflow_dispatch` usa `publish=false` por defecto para permitir un dry-run sin mutaciones.

La versión y la vigencia usan el día de Ciudad de México. La marca de generación se conserva en UTC. Cada corrida vuelve a comprobar las fuentes. Actualiza el cliente antes de consumir revisiones intradía, pues las versiones antiguas solo reconocen el tag diario. Las notas nuevas requieren revisión. Las enmiendas registradas se aplican desde `effective_from` hasta `effective_to` inclusive si hay fecha final, solo sobre la fuente base verificada.

## 1. Tests y entorno reproducible

Antes de acceder a fuentes externas, el job `build-and-verify` instala el entorno con `requirements/production-build.txt` y ejecuta `python -m pytest -q`. El check estable para merges es `CI / test`.

La compatibilidad pública del paquete sigue declarada en `pyproject.toml`; el build oficial, en cambio, usa versiones exactas para que una ejecución programada no cambie silenciosamente de dependencias.

## 2. Captura de fuentes oficiales

La construcción end-to-end de dataset oficial puede ejecutarse con `scripts/build_official_dataset.py`; el workflow de producción usa `scripts/run_official_pipeline.py` para añadir comparación con la release anterior y diagnósticos estructurados.

Cada snapshot registrado se descarga y se conserva con identidad de fuente, SHA256 y `retrieved_at`. **`retrieved_at` significa actual fetch time**, es decir, la hora real de la captura HTTP. No se sustituye por `generated_at`.

`generated_at` identifica cuándo se generó el candidato/release. Ambos tiempos se conservan por separado para evitar atribuir al documento una hora de recuperación que no tuvo.

## 3. Reconciliación de fuentes registradas y límite jurídico

El pipeline operativo reconcilia el ledger registrado de la Cámara de Diputados con evidencia DOF y fuentes operativas registradas de SNICE para el alcance que actualmente modela. Una discrepancia detectada, evidencia requerida faltante, ambigüedad de snapshot, fallo de parser, checksum inconsistente o validación inválida puede bloquear el build.

Este control no demuestra que se haya descubierto el universo completo de instrumentos ni que todas las disposiciones, anexos y transitorios estén extraídos. Tampoco equivale a una revisión jurídica independiente. El proyecto conserva evidencia y detecta inconsistencias; **no constituye asesoría legal**.

## 4. Parseo, normalización y validación

Los bytes capturados se procesan con parsers offline. El candidato se materializa en DuckDB y se valida antes de exportar. Entre los gates se encuentran:

- jerarquía HS2 → HS4 → HS6 → fracción8 → NICO10;
- ausencia de duplicados y padres faltantes;
- intervalos temporales coherentes;
- tarifas y metadatos públicos válidos;
- procedencia completa;
- reconciliación de fuentes registradas aprobada para el alcance implementado.

Si cualquiera de estos gates falla, no existe camino hacia el job publisher.

### Vigencia de las tasas

Después de leer las tasas del libro de SNICE, el pipeline les asigna `rate_effective_from`/`rate_effective_to` con el registro de instrumentos (`src/arancel_mx/sources/legal_instruments.json`; ver el [modelo de datos](data-model.md#vigencia-de-la-tasa)) y publica el resumen en `manifest.rate_validity`. No consulta la red: el registro guarda las filas extraídas y el SHA-256 de cada PDF. Cuando el DOF publica un instrumento de Tarifa nuevo, se captura con `scripts/capture_instrument_research.py`, se agrega a `scripts/extract_legal_instruments.py` y se regenera el registro; mientras no se agregue, las fracciones que cambie quedan sin fecha porque su tasa ya no coincide.

## 5. `no_change` y detección de cambios

El pipeline descarga el `manifest.json` de la última release válida y compara la identidad registrada de las fuentes.

- Si la identidad no cambió, el resultado es `no_change`: la ejecución termina en verde, el publisher queda `skipped` y no se crea tag ni release.
- Si hubo un cambio y todos los gates pasan, el resultado es `built`: se genera el bundle verificado y puede continuar a publicación.
- Si falla cualquier gate, el resultado es `failed`: publicación bloqueada y diagnóstico disponible para el notifier.
Cada cambio intradía verificado genera un tag inmutable adicional con sufijo `.r0001`, `.r0002` y sucesivos. Si las fuentes y vigencias no cambian, se conserva el último tag.

## 6. Manifest schema v2 y procedencia

`manifest.json` usa `schema_version: "2"`, también referido como **schema v2**. Además de versión, conteos, hashes y fuentes, el manifest conserva procedencia de la ejecución, incluyendo commit, registry y GitHub Actions.

### Linaje (`manifest.lineage`)

Desde 2026-12, el manifest trae un bloque **opcional y aditivo** `lineage`. Dice qué corrida produjo qué archivos a partir de qué fuentes, con la forma de un evento de corrida de OpenLineage (run, job, inputs, outputs), pero sin cliente ni servidor de OpenLineage:

```json
"lineage": {
  "schema": "arancel-mx/lineage/1",
  "run": {"github_run_id": "…", "github_run_attempt": "…"},
  "job": {"git_commit_sha": "…", "github_workflow_ref": "…"},
  "inputs": [{"source_document_id": "…", "sha256": "…"}],
  "outputs": [{"name": "arancel_mx.csv", "sha256": "…"}],
  "validation_status": "passed"
}
```

- **No es una fuente nueva de verdad.** Se deriva solo de campos que el manifest ya tenía: `source_documents`, `artifact_sha256`, `validation_status` y la procedencia de GitHub Actions (`release_lineage()` en `src/arancel_mx/release/metadata.py`). Las entradas van ordenadas por `source_document_id` y las salidas por nombre.
- **Es aditivo.** No cambia ni quita ningún campo. Un consumidor que no lo conoce lee el manifest igual que antes, y una prueba lo comprueba.
- **Falla cerrado.** Si el bloque existe y no coincide con lo que se deriva del propio manifest, `certify_bundle()` rechaza la release. Las releases anteriores, que no lo traen, se siguen certificando.

Campos relevantes incluyen `generated_at`, `registry_version`, `registry_sha256`, `git_commit_sha`, `github_run_id`, `github_run_attempt`, `github_workflow_ref` y `github_artifact_name`.

## 7. Contrato exacto de publicación

Una construcción válida produce exactamente **six assets** públicos:

```text
release/
├── arancel_mx.duckdb
├── arancel_mx.csv
├── arancel_mx.json
├── manifest.json
├── SHA256SUMS
└── official-sources.tar.gz
```

`SHA256SUMS` cubre los otros cinco assets. `official-sources.tar.gz` conserva los snapshots capturados y `source_capture.json` necesarios para auditar el build. GitHub también ofrece **Source code** (zip/tar.gz) y **Release attestation (json)**; esos archivos **no** forman parte del contrato de seis assets.

Antes de cualquier mutación de GitHub Release, `certify_bundle()` exige los seis assets y valida manifest/schema/procedencia, abre el DuckDB público, comprueba el archive de fuentes (incluido el ledger Diputados) y vuelve a comprobar hashes. Es certificación técnica del bundle, no certificación jurídica independiente de exhaustividad o interpretación.

### Artifact attestation

Cuando un build cambiado y validado entra realmente al job `publish`, GitHub Actions crea una sola **artifact attestation** de provenance SLSA sobre esos mismos seis archivos públicos. El paso usa la acción first-party `actions/attest`, autenticación OIDC de GitHub y sólo se ejecuta después de que `certify_bundle()` haya aceptado el artifact descargado.

Antes de ejecutar el publisher, cada subject se verifica contra este repositorio y contra el workflow firmante exacto:

```bash
gh attestation verify arancel_mx.duckdb \
  --repo jccontrerasg08-cpu/arancel-mx \
  --signer-workflow jccontrerasg08-cpu/arancel-mx/.github/workflows/official-data-pipeline.yml
```

Se aplica la misma forma de `gh attestation verify` a `arancel_mx.csv`, `arancel_mx.json`, `manifest.json`, `SHA256SUMS` y `official-sources.tar.gz`.

Las tres capas responden preguntas diferentes:

- `SHA256SUMS` comprueba consistencia local de digest de los archivos de release que cubre.
- `manifest.json` registra procedencia del dataset, fuentes, registry, validación y ejecución dentro del contrato de release.
- GitHub artifact attestation enlaza criptográficamente los digests de los subjects con la identidad del workflow de GitHub Actions que los produjo y autorizó para publicación.

La artifact attestation **is not a legal signature** sobre los documentos oficiales mexicanos. No sustituye evidencia DOF/Diputados, la procedencia de las fuentes ni la reconciliación legal bloqueante del repositorio.

El canario público compara los bytes que sirve `/data/v1` para `meta.json`, `records/85.json` y `search-index.json` con sus SHA-256 en el manifiesto estático de la misma versión. El diagnóstico identifica el archivo afectado y las huellas esperada y observada. La comprobación del sitio se ejecuta aunque falle la verificación de la release en GitHub. Cualquiera de los dos fallos deja el canario en rojo.

## 8. Publicación automática e immutable release

El job `publish` sólo puede ejecutarse cuando:

1. `build-and-verify` terminó con éxito;
2. su output es exactamente `built`;
3. el ref es `refs/heads/main`;
4. la ejecución es programada o un `workflow_dispatch` confiable usa `publish=true`.

El publisher descarga por nombre exacto el artifact que el build registró (`github_artifact_name` del manifest, con la forma `arancel-mx-<run_id>-<run_attempt>` del intento que lo produjo), ejecuta de nuevo `certify_bundle()`, genera y verifica la attestation de los seis assets, y sólo entonces crea una GitHub Release en estado **draft** para el tag `data-YYYY.MM.DD`.

Ambos extremos del handoff usan el nombre registrado, no `github.run_attempt`: al re-ejecutar sólo el job fallido, `build-and-verify` no vuelve a subir el artifact, así que derivar el nombre del número de intento haría fallar la descarga y obligaría a repetir el build completo.

Los six assets se suben al draft y se verifican remotamente por tamaño y digest cuando GitHub provee digest; si no, se descargan de nuevo y se recalcula SHA256. Sólo entonces el draft se hace público. Después de publicar, la release se vuelve a consultar y verificar.

La política es **immutable**: nunca se sobrescribe un tag o release existente.

### Same-date second change

Si el tag ya existe, la publicación se detiene con `release_tag_collision`. Revisa la última versión certificada antes de reintentar.

## 9. API estática en GitHub Pages

El job `pages` genera la API estática de sólo lectura que consumen el frontend y terceros. Corre después de publicar una release nueva y también cuando el pipeline termina en `no_change`, de modo que `gh-pages` existe y sirve la última release aunque las fuentes no hayan cambiado:

1. `scripts/build_static_pages.py` descarga la release recién publicada (`--tag data-YYYY.MM.DD`) o, en `no_change`, la última release con el cliente público, que verifica `manifest.json` y `SHA256SUMS`, y se niega a continuar si la release no está verificada.
2. Escribe el árbol `v1/` (`meta.json`, `records/{hs2}.json`, `search-index.json`, `manifest.json` y el resto de archivos descritos en la [arquitectura](architecture.md#archivos-de-la-api-estática)) y verifica cada archivo contra el SHA-256 de su manifest. Añade `.nojekyll` para que Pages sirva los archivos tal cual, y un `vercel.json` que impide que Vercel intente desplegar la rama.
3. Si el commit de `gh-pages` ya corresponde a esa release, no hace nada. Si no, hace force-push del árbol a la rama `gh-pages`, con un único commit por release, y pide un build a la API de GitHub Pages.

Pages sirve el árbol en `https://jccontrerasg08-cpu.github.io/arancel-mx/v1/` y Vercel lo expone como `/data/v1/`. La rama `gh-pages` no contiene historial: siempre refleja la última release publicada.

`pages` es un job aparte: si falla, la release ya es pública e inmutable y no se reporta como bloqueada, pero la ejecución queda en rojo y la siguiente ejecución diaria lo reintenta. Para regenerar el árbol sin esperar, lanza el workflow a mano con `publish: true`.

## 10. Vigilancia del DOF en SIDOF

El job `notify` corre siempre, haya o no release. Primero ejecuta `scripts/watch_dof.py --days 7`, que consulta los servicios web oficiales de SIDOF para los últimos siete días del DOF y conserva las notas cuyo título apunta a un instrumento arancelario.

- Por cada nota nueva abre un issue con la etiqueta `dof-candidate` y un marcador oculto por `cod_nota`, de modo que la misma nota nunca genera dos issues.
- El issue es la confirmación humana: la vigilancia no construye, no cambia ni publica datos. Un instrumento confirmado entra al dataset cuando sus fuentes registradas cambian y el pipeline certifica una release nueva.
- En ejecuciones manuales con `publish=false` o fuera de `main`, corre con `--dry-run`: informa en `out/dof-watch.json` y no abre issues.
- El paso usa `continue-on-error`: una falla de SIDOF no bloquea las alertas del pipeline que siguen.

Detalle en [historial certificado de fuentes](source-history.md).

## 11. Fallos, GitHub Issue y recovery

Durante la construcción y certificación del paquete, cualquier falla bloquea la publicación en GitHub. El job `pages` comprueba después la entrega de la API pública. Los pasos principales escriben JSON de diagnóstico antes de devolver un código distinto de cero. El workflow extrae mensajes acotados y luego falla explícitamente el job.

Esa extracción es una frontera de confianza: los outputs del job `build-and-verify` deciden si `publish` puede ejecutarse. `scripts/workflow_diagnostics.py` es el único código autorizado a escribir outputs del workflow. Valida `status` contra un vocabulario cerrado (`built`, `no_change`, `failed`), acota cada token y mensaje a una sola línea, y rechaza escribir cualquier línea si un valor no es seguro. Un `status` desconocido nunca se propaga: se degrada a `failed` con categoría `invalid_diagnostics`.

Después de la vigilancia del DOF, `scripts/data_alert.py` gestiona las alertas del pipeline. El job `notify` es el único con `issues: write`.

- Un fallo o una cancelación en `build` crea o actualiza un issue por etapa y categoría.
- Un fallo o una cancelación en `publish` registra un issue, incluido un error al crear o verificar la atestación.
- Un fallo o una cancelación en `pages` registra que la entrega de la API pública sigue pendiente de verificar.
- La recuperación comenta y cierra las alertas después de un resultado exitoso de `pages`. Esto incluye una ejecución con `no_change` y el publicador omitido.

Los Issues del usuario sin el marcador oculto de automatización nunca se cierran mediante recovery.

### Ensayo local de restauración

Descarga y verifica primero ambos bundles en la misma caché que usará el ensayo.
`verify` comprueba la copia local antes de bajar el bundle temporal, por eso la
descarga va primero. La fase siguiente trabaja offline.

```sh
export ARANCEL_MX_CACHE_DIR=./cache
for tag in data-2026.10.12 data-2026.10.19; do
  arancel-mx data download --dataset "$tag"
  arancel-mx data verify --bundle --dataset "$tag"
done
python -m scripts.rehearse_static_rollback --cache-dir "$ARANCEL_MX_CACHE_DIR" \
  --baseline data-2026.10.12 --candidate data-2026.10.19 --probe-code 98030001
```

El ensayo genera los árboles de la API estática en un directorio temporal.
Activa el candidato mediante un puntero local, altera el archivo de su capítulo
y confirma que la verificación SHA-256 falla. Antes de restaurar el corte
anterior comprueba todos sus archivos y la huella del manifiesto inicial.
La versión de referencia debe ser anterior a la candidata, incluidas las
revisiones intradía. El ensayo copia cada DuckDB y su manifiesto de release al
directorio temporal y contrasta sus SHA-256 con los del comprobante de la caché
verificada, antes y después de generar la API. El JSON final registra esos hashes,
las versiones y las tasas observadas en cada paso. El manifiesto estático usa
la fecha de generación que registra cada release para que el ensayo sea reproducible.

El alcance incluye los datos estáticos y el historial legal que genera este
checkout. La restauración del servicio de GitHub Pages, Vercel y las publicaciones
de GitHub queda fuera del ensayo local.

## 12. Límites de permisos

El workflow tiene `contents: read` globalmente. El job de build permanece read-only. Sólo `publish` recibe `contents: write` (release inmutable), `attestations: write` e `id-token: write` (attestation). Sólo `pages` recibe `contents: write` (rama `gh-pages`) y `pages: write` (build de Pages). Sólo `notify` recibe `issues: write`. No se usa PAT, `write-all`, `artifact-metadata: write` ni `pull_request_target`.

Ningún job de este workflow conserva la credencial de checkout: los cuatro usan `persist-credentials: false` y llegan a GitHub mediante variables de entorno de token explícitas. El push a `gh-pages` pasa el token en un encabezado `http.extraheader` de esa sola invocación de `git`, sin escribirlo en la configuración del repositorio. El job de build es el único que instala `.[dev]`, porque es el único que ejecuta la suite; `publish`, `pages` y `notify` instalan sólo el runtime, de modo que el job que firma la attestation no carga herramientas de desarrollo.

Los invariantes estructurales de todos los workflows (acciones fijadas por SHA, escrituras siempre dentro de un job, permisos y timeout por job, credenciales de checkout explícitas, y ausencia de interpolación `${{ ... }}` dentro de scripts de shell) se verifican offline en `tests/test_workflow_hardening.py`.

Los binarios, bases DuckDB, snapshots oficiales y bundles de release no se escriben al historial Git.

## 13. Entrypoints y canario

`scripts/build_official_dataset.py` permanece como entrypoint público de construcción. La automatización de producción vive únicamente en `.github/workflows/official-data-pipeline.yml`, por lo que no hay dos schedules de dataset ejecutándose en paralelo.

El canario [`.github/workflows/published-bundle-canary.yml`](../.github/workflows/published-bundle-canary.yml) (`47 12 * * *`) instala el paquete runtime (`-e .`, sin extras) y corre `arancel-mx data download` más `arancel-mx data verify --bundle` contra la última release pública. Después ejecuta `python scripts/check_public_service.py --timeout 20`, que comprueba la API estática servida en `/data/v1` (ver [observabilidad del servicio público](operations/public-service-observability.md)). Un segundo job, `compare-with-snice`, instala el extra `maintainer` y compara la release publicada con las hojas oficiales de SNICE que ella misma cita: `python -m scripts.check_official_rates` (IGI/IGE de una muestra de fracciones) y `python -m scripts.check_official_noms` (NOM por fracción contra el Anexo 2.4.1). Una diferencia pone el job en rojo; no bloquea ningún PR. No captura fuentes, no publica y no es un segundo pipeline de dataset.

## Relacionado

- [Arquitectura](architecture.md)
- [Configuración de GitHub](operations/github-settings.md)
- [Historial certificado de fuentes](source-history.md)
- [Observabilidad del servicio público](operations/public-service-observability.md)
- [Decisión 0002](decisions/0002-arquitectura-github-primero.md)


## Límite de certificación jurídica y ruta `no_change`

La pipeline actual separa cuatro jobs: `build-and-verify`, `publish`, `pages` y `notify`. En `no_change`, `publish` se omite y no se crea una release nueva; sin embargo, `pages` puede ejecutarse para regenerar la API estática desde la última release. Esa ejecución puede escribir `gh-pages` y cambiar la proyección pública.

El gate `certify_bundle()` y la attestation SLSA no certifican por sí solos la cobertura jurídica nacional. La attestation prueba la procedencia del workflow para los bytes, no que el contenido sea una interpretación legal completa. La publicación jurídica automática sigue bloqueada hasta que exista inventario atómico por instrumento, revisión jurídica independiente, replay independiente, reconciliación semántica, certificado ligado a evidencia y gates comunes para `built`, `no_change`, Pages, API y release. No usar un resultado `no_change` como sustituto de esa certificación.

La ruta exacta de aceptación y las limitaciones conocidas se mantienen en [CURRENT-STATUS](platform/CURRENT-STATUS.md) y en la [auditoría Markdown](platform/MARKDOWN-AUDIT.md).
