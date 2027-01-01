# Estado de la automatización jurídica (2027-01-01)

Resumen corto de las cuatro fases. El detalle de cada una está en su documento:
[01](legal-automation-01-discovery.md), [02](legal-automation-02-legal-operations.md),
[03](legal-automation-03-semantic-reconciliation.md) y [04](legal-automation-04-certification.md).
Este corte no reemplaza [CURRENT-STATUS](../platform/CURRENT-STATUS.md); refresca GitHub antes de actuar.

**La publicación jurídica automática sigue bloqueada.** Todo lo de las fases 02 a 04 corre en sombra:
`legal_shadow.py` fija `publishable` y `release_gate_passed` en `false`. Cada release declara
`legal_certification.status = not_certified` en `meta.json`.

## Estado por fase

| Fase | Qué funciona hoy (evidencia) | Qué falta | Qué depende de una persona |
| --- | --- | --- | --- |
| 01 Descubrimiento | El monitor del DOF consulta SIDOF y lleva un registro con cadena verificable. `legal-shadow-coverage.yml` comprueba cada día, en sombra, ediciones, índices y capturas de la última semana: sus 2 corridas en `main` de este corte salieron bien. | Captura durable del PDF firmado de cada decreto. Cobertura de notas fuera de los índices visibles. | Lanzar la inicialización del registro de producción (`bootstrap_ledger`) es una ejecución manual del flujo oficial. |
| 02 Operaciones | El extractor lee las tablas de los 3 decretos de prueba: 20 filas con fracción, descripción, unidad, IGI, IGE y página. El modelo `LegalOperation` y la evidencia por SHA-256 existen. | Artículos. Transitorios con fórmulas distintas a las que ya se leen: día de la publicación, día siguiente, a los N días, fecha fija escrita con números, vigencia de N años y vigente hasta una fecha o durante N días naturales. Un año en palabras, una fecha relativa o un fin sin fecha siguen yendo a una persona. Operaciones de NICO, tasas escalonadas, abrogaciones y correcciones. Cobertura histórica más allá de 3 decretos. | **Anotación firmada (2026-12-29).** El propietario marcó ☑ las 20 filas en la columna «Correcto (persona)» de [la lista prellenada](../research/legal-review-prefill.md) contra los PDF oficiales (PR #563) y la firmó al fusionarla (firma en el PR #564). El 2027-01-01 confirmó que esas marcas son la anotación de esta fase. La [lista en blanco](../research/legal-review-checklist.md) queda para una revisión futura. Falta revisar las casillas de filas faltantes y de transitorios de cada decreto. |
| 03 Reconciliación | El replay aplica operaciones en DuckDB con transacciones, huellas e idempotencia, y compara campos y NICO contra una referencia. **Nuevo:** [la comparación con releases posteriores](../research/decree-snapshot-check.md) da 20 de 20 filas coincidentes en la primera release posterior a cada decreto y en `data-2026.12.24.r0002`. El replay del decreto de octubre de 2026 sobre `data-2026.10.12` explica los 2 cambios publicados en `data-2026.10.19` (fracción y NICO), con 0 sin explicación. **Contra la anotación firmada:** `tests/test_phase03_signed_annotation.py` compara en cada CI las 20 filas que lee el extractor con las 20 que firmó el propietario (fracción, página, descripción, unidad, IGI e IGE): coinciden todas, y una fila de más, de menos o sin marcar hace fallar la prueba. Como el replay toma sus tasas del extractor, el replay de octubre de 2026 parte de los valores firmados. | Replay de los decretos de 2025, que no tienen release anterior legible. Modelar en el replay el fin de las tasas temporales (el decreto de octubre de 2026 vence el 2031-10-14). Casos de conflicto, bajas con NICO dependientes y vencimiento de tasas temporales. | Nada: la anotación de la fase 02 ya está firmada. |
| 04 Certificación | La certificación técnica del bundle oficial opera (manifiesto, SHA-256, estructura) y el canario verifica el sitio publicado. El ensayo legal en sombra emite un informe que no autoriza publicar. Existe un artefacto canónico por instrumento y un verificador independiente en sombra. Para ediciones SIDOF comprueba la firma PKCS#7 y la cadena Banxico/SAT fijada; eso no autoriza al firmante ni prueba revocación o tiempo de firma independiente. El verificador también exige catálogo, índices, capturas SIDOF y disposiciones de candidatos para el periodo, y en sombra vuelve a extraer, reproducir y reconciliar el instrumento. Las clases de operación que el replay no soporta bloquean el instrumento entero. Los cambios de IGI o IGE también se contrastan con cortes DuckDB fijados para la herencia NICO. HTTPS y SHA-256 no se tratan como prueba de firma del DOF. | Completar autorización del firmante, revocación y tiempo de firma independiente. Ampliar la taxonomía de operaciones y las referencias independientes del dataset. Ensayar la restauración del flujo legal completo. Proteger con la compuerta la ruta `no_change`, que hoy puede materializar Pages. | Revisión jurídica autenticada y atribuida. Cambiar el flujo de publicación para añadir la compuerta. Autorizar producción. |

## Revisión de cada decreto nuevo

[`decree-review-draft.yml`](../../.github/workflows/decree-review-draft.yml) convierte en un borrador cada decreto con tasas que encuentra el monitor. El borrador lleva la fuente con su SHA-256, la entrada en vigor leída del transitorio y la comparación con la release, y llega en un PR en borrador en `bot/decree-review`. La segunda lectura con IA la hace una sesión de Claude Code cuando se le pide, sin API. Fusionar ese PR es la firma del revisor. También cubre los acuerdos de NICO: el de la nota 5804791 (2026-11-24) ya tiene su borrador, con 15 de 15 operaciones corroboradas por `data-2026.12.25`. El detalle está en [los borradores de revisión](../research/decrees/README.md).

## Ensayo en sombra del flujo completo (fase 04)

[El ensayo](../research/legal-flow-rehearsal.md) recorre, para la nota 5804791, todos los pasos que seguirá cada decreto nuevo, sin publicar nada:
- detección con SHA-256 verificado;
- entrada en vigor el 2026-11-25;
- borrador;
- segunda lectura: 15 de 15 corroboradas;
- replay: 15 cambios publicados, 0 sin explicar.

Hallazgo: la primera release con el acuerdo es `data-2026.12.12`, 17 días después de su entrada en vigor.

## Lo que una coincidencia demuestra y lo que no

- La comparación con releases posteriores muestra que el dataset publicado lleva el valor que leyó el extractor.
  No demuestra que el extractor leyó todas las filas ni que el valor esté vigente. Eso exige la revisión humana.
- Un resultado verde del ensayo diario acredita la cobertura de descubrimiento del periodo, no la interpretación jurídica.
- Ningún modelo de lenguaje, OCR ni heurística es autoridad jurídica en ninguna fase.

## Orden para avanzar

1. Hecho el 2026-12-29: el propietario firmó las 20 filas de la fase 02 en la lista prellenada (PR #563 y #564). Falta que revise, para cada decreto, que no falten filas y el transitorio.
2. Hecho el 2027-01-01: lo que lee el extractor de los 3 decretos coincide con la anotación firmada, y CI lo vuelve a comprobar en cada cambio (fase 03). Sigue ampliar la cobertura: transitorios con otras fórmulas, tasas temporales que vencen y decretos sin release anterior.
3. El propietario decide la compuerta del flujo de publicación y quién firma la revisión jurídica (fase 04).

## Relacionado

- [Fase 01: descubrimiento](legal-automation-01-discovery.md)
- [Fase 04: certificación](legal-automation-04-certification.md)
- [Borradores de revisión de decretos](../research/decrees/README.md)
- [CURRENT-STATUS](../platform/CURRENT-STATUS.md)
