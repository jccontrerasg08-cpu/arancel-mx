# 03. Registro nacional de fuentes v2

## 1. Propósito

El registro nacional describe **quién publica qué, mediante qué canal, con qué autoridad y límites**. No es un scraper universal ni una declaración de que todas las fuentes estén conectadas.

Debe convivir con `src/arancel_mx/sources/source_registry.json`, que hoy gobierna familias de archivos y hosts del pipeline LIGIE/NICO. La migración no debe cambiar silenciosamente el contrato del pipeline existente.

## 2. Roles de fuente

| Rol | Uso permitido | Ejemplo de dominio |
|---|---|---|
| `legal_publication` | Evidencia primaria de publicación y fecha | DOF/SIDOF. |
| `official_consolidation` | Texto consolidado/editorial de consulta | Cámara de Diputados. |
| `official_structured_dataset` | Dataset operativo publicado por autoridad | Descargas LIGIE/NICO SNICE. |
| `official_discovery_index` | Descubrir documentos, enlaces o cambios | Índices SNICE/SAT/autoridades. |
| `official_procedure` | Metadatos de trámites y requisitos públicos | VUCEM y portales de autoridad. |
| `official_statistics` | Series estadísticas y metodologías | INEGI/Banxico. |
| `international_treaty` | Tratados, protocolos y nomenclaturas internacionales | Secretaría de Economía, OMC, OMA, ALADI. |
| `secondary_reference` | Contexto no primario | Sitios académicos/terceros, sólo para investigación. |

La autoridad es contextual. SNICE puede ser fuente oficial para una descarga de tarifa, pero no sustituye la publicación DOF que establece el fundamento y la vigencia. Una compilación legislativa sirve para navegar el texto, pero no sustituye la publicación original.

## 3. Campos requeridos

Cada fuente y colección debe definir:
- `source_id`, nombre, autoridad, jurisdicción y dominio.
- `source_role` y `authoritative_for` por tipo de afirmación.
- URLs canónicas, allowlist exacta de hosts y patrones de recursos permitidos.
- Formatos MIME admitidos y límites de bytes/páginas.
- Licencia, términos de uso, atribución y restricciones de redistribución.
- Método de descubrimiento: índice, feed, sitemap, listado, API o polling.
- Cadencia, SLA de frescura, calendario y política de reintento.
- Estrategia de fallback y condición de fuente degradada.
- Identificador de colección, cobertura esperada, periodo histórico y exclusiones.
- Esquema/parser versionado, fixtures y controles de reconciliación.
- Fecha de alta, última verificación, owner y estado.

## 4. Esquema ilustrativo

```json
{
  "schema_version": "2.0",
  "source_id": "snice.ligie",
  "authority_id": "mx.se",
  "name": "LIGIE / tarifa publicada por SNICE",
  "jurisdiction": "MX",
  "source_role": "official_structured_dataset",
  "authoritative_for": ["tariff_snapshot", "tariff_discovery"],
  "not_authoritative_for": ["legal_publication_date", "legal_effective_date"],
  "endpoints": [{
    "url": "https://www.snice.gob.mx/cs/avi/snice/ligie.info22.html",
    "allowed_hosts": ["www.snice.gob.mx"],
    "formats": ["text/html", "application/pdf", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]
  }],
  "discovery": {"method": "html_index", "cadence": "daily"},
  "policy": {
    "max_bytes": 25000000,
    "connect_timeout_seconds": 10,
    "read_timeout_seconds": 45,
    "max_redirects": 3,
    "retryable_statuses": [408, 429, 500, 502, 503, 504]
  },
  "coverage": {"domain": "tariff", "from": "2022-12-12", "known_gaps": []},
  "parser": {"name": "snice_ligie_xlsx", "version": "1.0.0", "schema": "tariff-snapshot-v1"},
  "license": {"status": "review_required", "url": null},
  "freshness": {"target_hours": 24, "stale_after_hours": 72},
  "status": "active"
}
```

El ejemplo muestra forma y semántica, no afirma que esa cadencia, licencia o política ya esté aprobada para una fuente real.

## 5. Catálogo inicial de dominios y fuentes

| Dominio | Fuente primaria/evidencia | Fuente estructurada o complementaria | Estado inicial |
|---|---|---|---|
| Publicación federal | DOF/SIDOF | Índices de autoridad | Prioridad 0. |
| LIGIE/TIGIE | DOF | SNICE descargas y Diputados historial/consolidación | Núcleo existente; ampliar cobertura temporal. |
| NICO | DOF para creación/modificación | SNICE descargas | Núcleo existente; no inventar descendientes. |
| RGCE/anexos | DOF | SAT normatividad/índices | Referencia y extracción por construir por colección. |
| Ley Aduanera/LCE | DOF | Cámara de Diputados | Referencia y corpus histórico por construir. |
| NOM/RRNA | DOF | SNICE y autoridad sectorial | Catálogo y relaciones por construir. |
| Tratados/origen | DOF y publicación del instrumento | Secretaría de Economía, OMC/ALADI | Por construir. |
| Cupos/remedios | DOF/resolución aplicable | Secretaría de Economía | Por construir. |
| IMMEX/PROSEC/Drawback | DOF/decreto/reglas | SNICE | Por construir. |
| Procedimientos | Instrumento jurídico y autoridad competente | VUCEM/SAT/ANAM/sectorial | Sólo metadatos públicos. |
| Estadísticas | INEGI/Banxico según serie | Metodologías y catálogos | Dominio separado del corpus jurídico. |

## 6. Migración sin romper lo existente

1. Congelar el contrato actual de `source_registry.json` con tests de caracterización.
2. Crear `source-registry-v2.schema.json` y un catálogo separado en `docs/research` o paquete dedicado.
3. Crear adaptador de lectura que traduzca las fuentes actuales a IDs nacionales sin cambiar la configuración operativa.
4. Comparar resultados de validación entre registro viejo y nuevo.
5. Migrar una fuente a la vez, empezando por DOF/SIDOF y SNICE LIGIE.
6. Mantener los campos anteriores hasta que todos los consumidores estén migrados.
7. Retirar duplicados sólo después de una ventana de compatibilidad y evidencia.

## 7. Controles del validador

Bloquear:
- IDs duplicados o mutables.
- URL no HTTPS salvo excepción documentada.
- Host final fuera de allowlist, redirección a IP privada o esquema inesperado.
- MIME no permitido, archivo vacío, tamaño excedido o contenido HTML donde se esperaba PDF/XLSX.
- Fuente sin autoridad/rol, licencia sin estado o política de actualización.
- Fecha inválida, intervalo invertido, cadencia imposible.
- Familia de archivo que coincide con archivos de propuesta o solicitud cuando se esperaba dato vigente.
- Fuente secundaria usada para fundamentar una afirmación jurídica primaria.

## 8. Política de fallback

- 404: no asumir retirada jurídica; registrar ausencia y consultar índice/historial.
- 429/5xx: backoff exponencial con jitter y respeto a Retry-After.
- Timeout: reintentar con límite y preservar último snapshot.
- Schema drift: cuarentena y alerta, no parseo permisivo.
- Cambio de host: exigir revisión del allowlist.
- Fuente retirada: preservar capturas y buscar fuente sucesora, sin borrar historia.
- PDF escaneado: OCR sólo como candidato; revisión y cotejo contra imagen obligatorios.
- Conflicto de fuentes: mantener ambas evidencias y resolver por rol/autoridad, no por fecha de descarga.

## Estado de implementación y límites de confianza

Este capítulo describe el diseño y/o el área técnica correspondiente; no debe interpretarse como evidencia de que la cobertura nacional o la automatización jurídica estén completas. Para el estado verificable, los PRs y sus SHA, la separación entre el runtime LIGIE/NICO y el catálogo nacional propuesto, la cola de trabajo y los gates de publicación, consulta [CURRENT-STATUS.md](CURRENT-STATUS.md). Mantén la publicación jurídica deshabilitada hasta cumplir todos los criterios de certificación independiente. No activar fuentes, migrar el registro operativo ni promover datos a producción por inferencia.

## Relacionado

- [arancel-mx: plataforma nacional de comercio exterior](README.md)
- [Estado operativo y de implementación](CURRENT-STATUS.md)
