# P0/P1: Certificación y operación autónoma
Estado: implementación parcial en shadow mode; publicación jurídica no habilitada. PR [#429](https://github.com/jccontrerasg08-cpu/arancel-mx/pull/429) integra replay/reconciliación de evidencia en modo sombra, pero no cumple todavía la certificación completa de esta fase. Depende de 01-03 y requiere cerrar los gaps enumerados abajo.
## Cambios
Reutilizar .github/workflows/official-data-pipeline.yml, certification/bundle.py, release/package.py, static_api.py y scripts/fetch_previous_release.py. Integrar primero en shadow mode sin publicación; luego gate obligatorio antes de no_change, materialización y publicación. Verificar independientemente el reporte semántico y evidencia, no confiar en un booleano generado por el builder.
Fingerprint determinista de fuentes, parsers, registros, configuración, esquema, dependencias bloqueadas y transiciones de vigencia; reconstruir al cambiar lógica o cruzar fecha efectiva aunque bytes oficiales no cambien. Distinguir cambio de código irrelevante. Mantener releases inmutables y resolver colisiones de versión intradía sin sobrescribir.
NOM: distinguir disponible, carried_forward y unavailable, fecha de fuente y última comprobación; nunca presentar dato viejo como vigente verificado. API: distinguir recurso faltante de colección vacía. Publicar estado de cobertura, última revisión exitosa, divergencias explicadas y pendientes; no filtrar secretos ni documentos no autorizados.
## Aceptación
CI completa, replay real, canario live, dry run oficial, igualdad DuckDB/CSV/JSON/API, SHA256 y attestations, pruebas E2E, rollback y fallos inyectados (SIDOF, SNICE, PDF, publicación). Cero operaciones sin evidencia, cero cambios inexplicados, cero huecos silenciosos. 100% de operaciones detectadas contabilizadas como aplicadas, futuras, fuera de alcance o bloqueadas; no equivale a 100% de interpretación de cualquier decreto. Bloquear publicación ante desconocidos relevantes. Mantener última release válida y mostrar posible desactualización.
## Runbook
Alerta deduplicada con nota, hash, etapa, fracciones, error y acción; reintentos acotados y recuperación desde checkpoint. Revisar shadow reports y fixtures antes de habilitar gate. No desactivar controles para obtener CI verde. Sin Neon, sin nuevos servicios obligatorios, sin dependencia de IA en runtime. Documentar limitaciones en README y guía de operación. No merge ni publicación hasta validación y autorización aplicable.

## Ensayo local de reproducción

```sh
python -m scripts.rehearse_legal_shadow --baseline baseline.json \
  --operations operations.json --evidence-dir evidencia --as-of 2026-12-10
```

Las operaciones provienen del modelo `LegalOperation.to_dict()`. Cada archivo de evidencia se guarda
con su SHA-256 como nombre. El baseline contiene filas con `code`, `field`,
`value`, `effective_from` y, opcionalmente, `effective_to` exclusivo.

El ensayo verifica los bytes y las identidades antes de reproducir el lote.
Usa DuckDB en memoria e informa un resultado por operación. En caso de fallo
termina con código distinto de cero y no emite una certificación parcial.
El informe tiene `publishable: false`. La captura de fuentes, el baseline
oficial y la ejecución dentro de Actions todavía se integran por separado.

La prueba `test_rehearsal_with_tarifa16_official_evidence` enlaza la nota SIDOF
5800977 con el PDF oficial de `tarifa16` que conserva el repositorio. Verifica
el SHA-256, extrae la fila `9803.00.01` y reproduce el cambio de IGI de `10` a
`Ex.` en su fecha de inicio. La prueba toma la vigencia y la tasa de referencia
del registro de instrumentos revisado. La tasa posterior al vencimiento exige
evidencia y una operación explícita en el replay.


## Estado de integración actual

El trabajo shadow de PR #429 no está fusionado a `main` y no autoriza publicación. La pipeline operativa actual aún no consume un certificado jurídico independiente que cubra el universo de instrumentos, revisión autenticada, replay independiente y reconciliación semántica. Además, la ruta `no_change` omite `publish`, pero puede ejecutar `pages`; esa ruta también debe quedar protegida por el gate antes de habilitar publicación jurídica automática. Ver [CURRENT-STATUS](../platform/CURRENT-STATUS.md).
