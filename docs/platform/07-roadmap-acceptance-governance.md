# 07. Roadmap, aceptación y gobierno

## 1. Estrategia

Construir vertical slices verificables. No intentar conectar todos los organismos ni todos los dominios en un solo lanzamiento. Cada slice debe recorrer fuente → captura → modelo → evidencia → prueba → distribución, pero con alcance pequeño y conocido.

## 2. Fases y entregables

| Fase | Entrega | Dependencias | Gate de salida |
|---|---|---|---|
| P0. Baseline | Inventario de código, datos, workflows, endpoints, fuentes y riesgos | Ninguna | Cada capacidad clasificada: implementada, parcial, referencia o propuesta. |
| P1. Source Registry v2 | Schema, catálogo, validador y adaptador de compatibilidad | P0 | Fixtures; validación offline; contrato viejo intacto. |
| P2. Evidence store/ledger | Captura original, hashes, metadata, ledger y replay | P1 | Reproducción byte-identical desde snapshot. |
| P3. Corpus documental DOF | Instrumentos, versiones, artículos, transitorios y locators | P2 | Cobertura de una colección definida y corpus histórico de fixtures. |
| P4. Operaciones jurídicas | Tipos de efectos y timeline | P3 | Operaciones anotadas independientemente; ambigüedad bloquea. |
| P5. Primer vertical RRNA/NOM | Una colección específica de medidas y relaciones con fracción/país/fecha | P4 | Fuente primaria, inventario, excepciones, revisión y consulta temporal. |
| P6. Tratados/origen y cupos | Un acuerdo/cupo con scope completo y fixtures | P5 | Regla específica con evidencia y temporalidad. |
| P7. Programas y procedimientos | IMMEX/PROSEC/Drawback y metadatos de trámites | P5 | No inferir elegibilidad; procedencia por requisito. |
| P8. API y UX de corpus | URLs estables, API versionada, feeds, bulk y páginas | P3-P7 | Contract tests y advertencias visibles. |
| P9. Estadística | Series INEGI/Banxico con metadata metodológica | P1 | Series reproducibles y separadas de norma. |
| P10. Certificación completa | Review, replay, attestation y gate universal | P2-P9 | Positivos y negativos; no bypass en built/no_change/Pages/API. |
| P11. Expansión nacional | Nuevas autoridades, colecciones e instrumentos | P10 | Cada colección con coverage statement y SLA. |

## 3. Prioridad inmediata: P0/P1

### P0. Inventario y baseline
- Congelar comportamiento del pipeline LIGIE/NICO con tests de caracterización.
- Enumerar todos los productores y consumidores de `source_registry.json`, `legal_instruments.json`, DuckDB, manifest, API y sitio.
- Clasificar fuentes y límites de cobertura.
- Verificar estado actual de PR #429 y workflows antes de integrar cambios.
- No duplicar la lógica del ledger DOF ni cambiar el release contract.

### P1. Source Registry v2
- Schema JSON versionado.
- Catálogo nacional separado del registro operativo existente.
- Validador offline y report de errores.
- Adaptador para mapear fuentes existentes a IDs estables.
- Fixtures de DOF, SNICE, SAT, Diputados, VUCEM, INEGI y autoridad sectorial.
- Reporte de coverage que distinga referencia, captura, extracción y dato publicado.
- Sin habilitar nuevos scrapers ni añadir fuentes a releases todavía.

## 4. Definition of Done por colección

Una colección no se considera integrada hasta cumplir:
1. Autoridad y rol definidos.
2. Licencia/términos y redistribución revisados.
3. Universo esperado enumerado.
4. Método de descubrimiento reproducible.
5. Captura original y hash persistidos.
6. Parser versionado y fixtures positivos/negativos.
7. Cobertura y límites medibles.
8. Reconciliación independiente.
9. Vigencia y relaciones temporales explícitas.
10. Revisión humana donde exista interpretación jurídica.
11. Replay en runner limpio.
12. Manifest y certificado si se publica.
13. API/UI y advertencias verificadas.
14. Runbook de fallo y rollback.

## 5. Quality gates por pull request

- Scope limitado y justificado.
- Instrucciones del repositorio leídas.
- Tests offline antes de probes de red.
- Fixtures reales anonimizados o públicos con licencia revisada.
- No secretos, credenciales, PII ni archivos de expedientes.
- JSON Schema validado y compatible.
- Reproducibilidad byte-identical donde aplique.
- Coverage/semántica sin regresiones.
- Seguridad de URL, MIME, ZIP/XML y parser.
- Documentación de estados y advertencias.
- CI completa y revisión del diff.
- Sin merge/deploy automático sólo porque el PR esté verde.

## 6. Gobierno y permisos

| Rol | Puede | No puede |
|---|---|---|
| Maintainer de código | Cambiar parser, tests, schemas y workflows | Aprobar su propio cambio legal y publicar sin gate. |
| Source curator | Registrar fuentes, licencias, cobertura y SLA | Cambiar vigencia jurídica sin evidencia. |
| Legal reviewer | Aprobar/rechazar operaciones del alcance asignado | Alterar originales o emitir publicación por sí solo. |
| Certifier | Verificar replay y firmar atestación | Modificar candidato después de certificar. |
| Release operator | Promover un certificado aprobado | Saltar revisión o reconstruir contenido en el job de publicación. |
| Consumer | Descargar/consultar y reportar problemas | Modificar el corpus. |

En una etapa temprana una persona puede asumir varios roles operativos, pero no deben confundirse en el registro de auditoría. Los gates de independencia requieren separación efectiva antes de habilitar publicación jurídica automática.

## 7. Métricas de progreso

No medir progreso por cantidad de enlaces, archivos o commits. Medir:
- % de colecciones con universo definido.
- % de documentos capturados vs descubiertos.
- % de documentos parseados sin pérdida.
- % de operaciones reconciliadas.
- % de objetos con fechas de vigencia conocidas.
- % de proyecciones con evidencia trazable.
- % de colecciones con fixtures/replay.
- edad de última captura por fuente.
- tasa de falsos positivos/negativos detectados en revisión.
- releases reproducibles y canarios exitosos.

## 8. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| SNICE y DOF divergen | Roles de fuente distintos; reconcile, nunca sobreescribir. |
| Consolidado desactualizado | Historial DOF + transitorios + fecha de corte. |
| OCR incorrecto | Cotejo visual y revisión. |
| Operación legal mal interpretada | UNKNOWN + cuarentena + revisión independiente. |
| Falta de un anexo | Inventario de anexos y gate de completitud. |
| Falsa sensación de cobertura | Coverage states y scope visible. |
| Cambio de URL/host | Allowlist y revisión de fuente. |
| Costos de CI | Jobs offline, cache, retención y métricas. |
| Cambio rompe consumidores | Versionado, contract tests y deprecación. |
| Automatización con permisos excesivos | Separar tokens, environments y jobs. |

## 9. Decisiones arquitectónicas (ADRs resumidas)

- **ADR-001:** GitHub-first/static-first mientras los volúmenes lo permitan.
- **ADR-002:** DOF como evidencia de publicación jurídica; cada fuente conserva autoridad contextual.
- **ADR-003:** bitemporalidad para validez jurídica y conocimiento del sistema.
- **ADR-004:** originales inmutables y ledger append-only.
- **ADR-005:** UNKNOWN y cuarentena ante ambigüedad.
- **ADR-006:** API pública GET-only; ningún servicio transaccional.
- **ADR-007:** no LLM como autoridad legal ni clasificador arancelario.
- **ADR-008:** la última release válida sobrevive a fallos de fuente.
- **ADR-009:** certificación ligada a inputs, código, revisión, replay y outputs.
- **ADR-010:** gates universales para built/no_change/Pages/API/release.

## 10. Condiciones para habilitar publicación jurídica automática

Todas deben ser verdaderas:
- Baseline legal y cobertura por colección aprobados.
- Descubrimiento completo y durable.
- Extracción y operaciones con inventario exhaustivo.
- Revisión humana independiente autenticada.
- Replay independiente en entorno limpio.
- Certificado firmado y verificable.
- Gate universal probado con casos negativos.
- Canario y rollback probados.
- Runbooks y permisos revisados.
- Autorización explícita de producción.

Si una sola condición falta, el sistema puede descubrir, preparar, comparar y notificar, pero no publicar automáticamente el cambio jurídico.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado de la automatización jurídica (2027-01-01)](../roadmap/legal-automation-status.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
