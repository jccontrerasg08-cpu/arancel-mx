# Fase 03: reconciliación semántica

Cómo se aplican las operaciones legales sobre el estado anterior y se comparan con lo que publican las fuentes, campo por campo. Es para quien mantenga el replay o revise diferencias. Estado: primitivas de replay y reconciliación en sombra, integradas en #429; la comparación con la anotación firmada de la fase 02 corre en CI (`tests/test_phase03_signed_annotation.py`).

## Integración

Extender pipeline/reconcile.py, official_dataset.py, build.py, rate_corrections.py y rate validity existente. Cargar baseline anterior verificado y operaciones legales con evidencia; construir estado esperado a fecha efectiva (zona México). Comparar por fracción/NICO y campo con SNICE y candidato final: altas, bajas, descripción, unidad, IGI, IGE, vigencia y dependencias.
DOF aplicable prevalece sobre workbook rezagado solo cuando alcance, operación y vigencia son inequívocos. Diferencia explicada conserva ambos valores y evidencia. Diferencia sin explicación bloquea. No asumir que toda ausencia en SNICE es derogación. Validar precondiciones y conflictos, orden y dependencias; no aplicar parcialmente un instrumento indivisible. Conservar historia y provenance por campo; materializar en transacción candidata.
Validar conjunto exacto de cambios esperado vs observado, capítulos, duplicados, huérfanos, tasas y jerarquías; conteos positivos no bastan. Comparar baseline, candidato y exportaciones; detectar cambios no autorizados. Complejidad objetivo O(n+m) para indexación y comparación, más ordenamiento de operaciones.

## Aceptación

Replay histórico de decretos oficiales con resultados anotados independientemente, comparación con snapshots posteriores, SNICE rezagado, conflictos, bajas con NICO dependientes, tasa futura y expiración sin cambio de fuente, idempotencia, rollback, extracción truncada. Cero cambios sin explicación; reportar denominador de cobertura y desconocidos. Pruebas de integración con DuckDB real, no solo mocks. No certificar cobertura universal.

El borrador de replay permite exigir la huella del estado inicial. Se comprueba dentro de la transacción y abarca el historial de campos y el registro de operaciones. El comprobante del ensayo devuelve las huellas anterior y posterior. El ensayo sobre archivo DuckDB interrumpe un proceso después de una escritura sin confirmar y comprueba que se puede reintentar desde el estado original.

Los escritores del motor de replay actualizan una fila común dentro de la transacción. DuckDB rechaza a un escritor concurrente aunque los lotes afecten campos distintos. Tras ese rechazo, el escritor debe comprobar la nueva huella antes de reintentar.

En el ensayo, dos filas activas para el mismo campo en la fecha de una operación
bloquean la transacción. Un reintento comprueba el valor y el intervalo guardados
para cada operación que ya tiene comprobante. Si otro cambio acortó el intervalo,
debe existir la operación registrada que empieza en ese límite.

## Relacionado

- [Estado de la automatización jurídica](legal-automation-status.md)
- [Comparación con releases posteriores](../research/decree-snapshot-check.md)
- [Fase 04: certificación](legal-automation-04-certification.md)
