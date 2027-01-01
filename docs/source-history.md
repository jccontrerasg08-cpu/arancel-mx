# Historial de fuentes y procedencia de releases

Este documento explica cómo cada release de datos registra qué fuentes oficiales cambiaron respecto de la anterior y cómo se vigila a diario el DOF. La palabra «certificada» aplicada al bundle o al manifest se refiere a controles técnicos de release; no significa que cada instrumento tenga certificación jurídica independiente y exhaustiva. Está dirigido a integradores que necesitan explicar una diferencia entre dos releases y a mantenedores que revisan alertas de fuentes.

## Historial en el manifest

Cada release inmutable de datos contiene un `manifest.json` certificado. Cuando el pipeline diario detecta una identidad de fuente distinta de la release certificada anterior, el manifest incorpora `source_history` dentro de sus metadatos de release.

El registro `dof_amendments.json` enlaza reformas del DOF con el SHA-256 de la
edición de SNICE que las precede. Si el corte usa esa edición, el pipeline
descarga el documento oficial, valida su SHA-256 y conserva la evidencia en
el paquete de fuentes. Las altas NICO y las filas NOM actualizadas citan ese
documento en sus fichas. Los anexos con una identidad nueva requieren su
propia revisión antes de registrar otro ajuste.

`nom_annex.requirements`, `rows` y `fractions` describen las filas y fracciones
publicadas tras aplicar las reformas. `records` y las páginas inicial y final
describen la lectura del PDF base. Si el anexo deja de estar accesible o resulta
ilegible, su ausencia y la de sus reformas no activan por sí solas un nuevo
corte. Si hay otro cambio de fuentes, el corte puede conservar las NOM del
último anexo verificado con su procedencia original.

Las dos NOM de telecomunicaciones de la reforma del 28 de septiembre tienen
un transitorio de 30 días hábiles. El registro las incorpora a partir del
corte comprobado del 11 de diciembre de 2026. Para cortes históricos previos,
la fecha exacta de incorporación queda pendiente de reconstruir con el
calendario aplicable.

El acuerdo del 30 de diciembre de 2026 (nota 5809925) suma la NOM-251-SE-2025 a 13
fracciones de acero del numeral 1, en vigor desde el 31 de diciembre. El mismo
acuerdo lista cuatro fracciones de cemento en el numeral 5 (`2523.21.01`,
`2523.29.99`, `2523.30.01` y `2523.90.91`) para la NOM-EM-023-SE-2026. Esas filas no
entran al registro: su transitorio Primero las aplica solo cuando la Secretaría de
Economía declare que hay organismos de evaluación suficientes, y no hay constancia
revisada de ese pronunciamiento.

Una fuente cuenta como cambiada cuando cambia su SHA-256. La excepción es la página
de notas nacionales: dof.gob.mx la sirve con espacios y pie distintos en cada
consulta, así que se comparan las notas extraídas (`change_detection.national_notes_sha256`).
`change_detection.builder_sha256` resume el código que construye los datos y
`change_detection.amendments_sha256`, el registro de reformas del DOF: si cambia
alguno, el pipeline publica una release aunque ninguna fuente haya cambiado.

El resumen conserva la versión anterior y un diff determinista por `dataset_key` y `document_role`. Cada cambio es `added`, `removed` o `updated`, y conserva tanto la identidad anterior como la actual: URL de origen, SHA-256 y versión del registro de fuentes. El historial se muestra en la página pública `/changes`, donde cada versión enlaza a su release inmutable y a sus artefactos verificables.

Este mecanismo no escribe una release nueva si falta evidencia requerida o si falla la reconciliación de fuentes registradas. Una ejecución sin cambios termina como `no_change` y no crea una release nueva; aun así, el job `pages` puede materializar la última release en `gh-pages`. El historial describe cambios de fuentes que llegaron a una release con certificación técnica, no cada sondeo ni una certificación jurídica nacional.

## Anexos IMMEX en las fichas

El canario diario de anexos reconstruye las listas IMMEX a partir de los documentos oficiales y compara cada fila con `frontend/src/immex-annexes.json`. La vigilancia del DOF y de SNICE identifica nuevas publicaciones para revisión. Un cambio de SHA-256, una diferencia de filas o una fuente inaccesible aparece en GitHub Actions. El canario funciona en modo de lectura.

Cada ejecución conserva por 30 días el artefacto `immex-audit-<intento>`, disponible en el resumen del workflow. Su JSON registra el resultado de las cinco fuentes con sus SHA-256 esperado y observado cuando hay descarga, y las diferencias completas por fracción con el valor anterior y el reconstruido. La reconstrucción requiere que las cinco huellas coincidan. Para generar el mismo informe localmente, añade `--report immex-audit.json` al comando de verificación.

Para reproducir la verificación local, ejecuta `python -m scripts.check_immex_annexes` con las dependencias de mantenimiento. La opción `--sources-dir` acepta las copias `annexI.html`, `annexII.pdf`, `textile.html`, `rule8.html` y `sugar.html`. Una vez revisadas las fuentes y el alcance, `--write` regenera los datos con el registro de fuentes aprobado. Ejecuta `npm ci` y `npm run build:frontend` e incluye el diff de fracciones y los archivos compilados en el PR. El CI comprueba que el sitio versionado coincida con la compilación del lockfile.

## Revisión diaria

El workflow **Official data pipeline** (`.github/workflows/official-data-pipeline.yml`) corre todos los días a las 06:05, 11:17, 17:47 y 00:30 UTC (cron `5 6 * * *`, `17 11 * * *`, `47 17 * * *` y `30 0 * * *`, [decisión 0002](decisions/0002-arquitectura-github-primero.md)). Cada ejecución hace dos revisiones independientes:

1. **Fuentes registradas.** El job `build-and-verify` captura las fuentes del registro, calcula sus identidades y las compara con el último manifest certificado. Si no cambiaron, termina como `no_change`; si cambiaron, construye, certifica y publica una release nueva.
2. **Vigilancia del DOF.** El job `notify` ejecuta `scripts/watch_dof.py`, que consulta los servicios web oficiales de SIDOF para los últimos siete días del DOF, de modo que una ejecución perdida la cubre la siguiente. Por cada nota con título arancelario nueva abre un issue con la etiqueta `dof-candidate` para revisión humana.

La vigilancia del DOF es de sólo lectura: no construye, no cambia ni publica datos. El issue es el paso de confirmación humana; un instrumento confirmado llega al dataset sólo cuando sus fuentes registradas cambian y el pipeline certifica una release nueva. En ejecuciones manuales con `publish=false` o fuera de `main`, la vigilancia sólo informa y no abre issues.

Ambas revisiones usan los mismos límites del pipeline: allowlist de hosts, validación de media type, reintentos acotados y un único grupo de concurrency para las ejecuciones de producción.

## Uso por integradores

Los integradores deben fijar un tag `data-YYYY.MM.DD`, descargar el `manifest.json`, verificar `SHA256SUMS` y tratar `source_history` como una explicación de diferencia, no como una interpretación normativa. La vigencia y aplicabilidad de una medida deben verificarse siempre contra la fuente primaria enlazada. `arancel-mx` no clasifica mercancías ni constituye asesoría legal.

## Relacionado

- [Proceso de release](release-process.md)
- [Fuentes y reconciliación](sources.md)
- [Arquitectura](architecture.md)
- [Decisión 0002](decisions/0002-arquitectura-github-primero.md)


La cobertura de este historial está limitada a las fuentes y colecciones registradas en el pipeline actual. No debe interpretarse como inventario exhaustivo de todos los instrumentos federales. Para la frontera jurídica y las fases pendientes, consulta [CURRENT-STATUS](platform/CURRENT-STATUS.md).
