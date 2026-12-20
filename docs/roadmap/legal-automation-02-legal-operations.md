# P0: Motor de operaciones legales
Estado: implementación parcial en shadow, integrada en #429. No cumple todavía la aceptación completa; depende de cerrar 01-discovery.
## Diseño
Reutilizar parsers/decrees.py y scripts/extract_legal_instruments.py; conservar registro histórico como baseline auditado, sustituir lista manual para instrumentos nuevos. Extraer artículos y transitorios además de tablas. Localizar columnas por encabezado explícito, no desplazar valores vacíos. Contrastar códigos, conteos, secciones y operaciones con una segunda extracción independiente; códigos mencionados como referencias no son operaciones.
Modelo tipado: instrument_id, note_id, sha256, source_url, page, article, evidence, operation_id, code, scope, before, after, published_at, effective_from, effective_to (intervalo semiabierto), dependencies. Identidad determinista y orden legal explícito; fechas ambiguas bloquean.
Operaciones: CREATE/DELETE_FRACTION, UPDATE_IGI/IGE/DESCRIPTION/UNIT, CREATE/DELETE/UPDATE_NICO, TEMPORARY_RATE, SCHEDULED_RATE, REPEAL, CORRIGENDUM, UNKNOWN. Preservar tasas específicas, mixtas, exentas y unidades sin coerción a cero; Decimal para porcentajes. Separar tarifa general de IMMEX, cupos, preferencias y medidas sectoriales. No inventar NICO ni jerarquías. Abrogación requiere reconstruir estado jurídico aplicable, no restaurar ciegamente valor anterior.
## Aceptación
Fixtures reales con anotación independiente de operaciones, páginas, valores y transitorios; incluir altas/bajas, tasas futuras/temporales/escalonadas, correcciones, abrogaciones, NICO, tablas partidas, columnas vacías, PDF escaneado y formatos desconocidos. Cualquier operación no soportada queda bloqueada con evidencia. Reejecución idéntica y sin duplicados. No usar LLM como autoridad de publicación.


Para ensayar una edición completa de SIDOF, conserva el PDF y el HTML de la
ficha oficial de la nota. Proporciona los dos SHA-256 y el rango revisado de
páginas inclusive. El extractor comprueba que la ficha identifica el
documento de la nota y enlaza la edición de la fecha publicada. La operación
incluye el SHA-256 de la ficha en su evidencia. La selección de páginas, el
alcance, las vigencias y la validación de la firma requieren revisión.
