# Ensayo en sombra del flujo legal completo (fase 04)

Generado por `python -m scripts.legal_flow_rehearsal`. Recorre, sin publicar nada, los pasos que seguirá cada decreto nuevo con la nota SIDOF 5804791 (acuerdo de NICO). No toca la compuerta de publicación ni los datos, y no es una conclusión jurídica.

| Paso | Evidencia | Resultado |
|---|---|---|
| 1. Detección | Copia oficial en `official-sources.tar.gz` de `data-2026.12.25`; SHA-256 `5d9cec4baa35f155696c435d8c2f6821fb26e653a16b83e889854bc8b6d5bf88` igual al de `source_capture.json` | El extractor del monitor lee 15 filas. Publicación 2026-11-24. |
| 2. Entrada en vigor | Transitorio leído con `parse_entry_into_force` | 2026-11-25 |
| 3. Borrador | `decree_review_draft` contra `data-2026.11.24`, la release anterior a la entrada en vigor | `2026-11-24-nota-5804791-5d9cec4b.md` |
| 4. Segunda lectura | Transcripción desde imágenes de página (`2026-11-24-nota-5804791-5d9cec4b.second-reading.json`) aplicada con `decree_second_reading` | 15 corroboradas, 0 discrepan, 0 dudosas |
| 5. Replay | 15 operaciones del extractor sobre `data-2026.11.24` (2026-11-24), comparadas con `data-2026.12.12` (2026-12-12) | 15 cambios publicados, 0 sin explicar |
| 6. Compuerta | `legal_shadow.py` fija `publishable` y `release_gate_passed` en `false`; este ensayo no la llama ni la cambia | Nada publicado |

## Hallazgo

La primera release que muestra el acuerdo es `data-2026.12.12`, 17 días después de la entrada en vigor leída del transitorio (2026-11-25). `data-2026.12.11` (2026-12-11) tenía 0 diferencias con `data-2026.11.24`: todavía no mostraba el acuerdo. El flujo de borradores acorta ese lapso solo si alguien revisa y firma pronto; no cambia los datos por sí mismo.

## Qué faltaría para producción

1. La firma de una persona en cada borrador (fusionar su PR), empezando por el de esta nota.
2. Que GitHub Actions pueda abrir PRs en el repositorio, para que el flujo diario abra los borradores solo.
3. La decisión del propietario sobre la compuerta del flujo de publicación (fase 04), incluida la ruta `no_change`.
4. Captura durable del documento firmado de cada decreto, no solo de la copia HTML.

## Segundo ensayo: decreto con cambio de tasas

Los mismos pasos con el decreto que modifica la Tarifa publicado el 2026-10-13 (nota DOF 5800977). Su copia oficial es `dof-tariff-decree.pdf` de la misma release; es idéntica al PDF de prueba `LIGIE_2022_tarifa16_13oct26.pdf`.

| Paso | Evidencia | Resultado |
|---|---|---|
| 1. Detección | `dof-tariff-decree.pdf` en `official-sources.tar.gz` de `data-2026.12.25`; SHA-256 `035f0b32311f44b0f64582750c146c20572e03a9498eca748509783e6468d7e7` igual al de `source_capture.json` | El extractor de PDF lee 1 fila(s) de tasa. Publicación 2026-10-13. |
| 2. Entrada en vigor | Transitorio leído con `parse_entry_into_force` | 2026-10-14 |
| 3. Borrador | `decree_review_draft` contra `data-2026.10.12`, la última release antes del decreto | `2026-10-13-nota-5800977-035f0b32.md` |
| 4. Segunda lectura | Lectura de la fase 02 (`legal-review-second-reading.json`) aplicada con `decree_second_reading` | 1 corroboradas, 0 discrepan, 0 dudosas |
| 5. Replay | 2 transición(es) de tasa sobre `data-2026.10.12` (2026-10-12), comparadas con `data-2026.10.19` (2026-10-19) | 2 cambio(s) publicados, 0 sin explicar |
| 6. Compuerta | Igual que arriba: este ensayo no la llama ni la cambia | Nada publicado |

La primera release posterior, `data-2026.10.19`, ya muestra la tasa: 5 días después de la entrada en vigor (2026-10-14) y sin release intermedia. La tasa es temporal; el replay se detiene si se compara contra una release posterior a su fin, porque qué tasa vuelve después lo decide una persona.

## Relacionado

- [Fase 04: certificación](../roadmap/legal-automation-04-certification.md)
- [Borradores de revisión de decretos](decrees/README.md)
