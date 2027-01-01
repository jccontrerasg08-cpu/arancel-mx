# Contrato de la fuente TIGIE–SCIAN 2025 del INEGI

El INEGI publica un libro oficial de 2025 que correlaciona los códigos de la TIGIE 2022 con las clases del SCIAN México 2023, para análisis estadístico por origen. La versión 2025 incluye los cambios de la TIGIE hasta el 31 de octubre de 2025. No evalúa el cumplimiento de NOM, la elegibilidad en tratados ni la clasificación jurídica vigente. Este documento es para quien mantenga el cruce.

## Fuente

- Aplicación: <https://www.inegi.org.mx/app/tigie/>.
- Libro: <https://www.inegi.org.mx/contenidos/app/tigie/tabla-correlacion-actualizacion-2025.xlsx?v=0.0.1>.
- Términos de uso: <https://www.inegi.org.mx/inegi/terminos.html>.
- SHA-256 fijado del XLSX: `50100ee65a3dd80aa57d1b413ae0b39cdd1267a6b3bf3326ca5121b9734674e0`.

## Contenido

La hoja directa `TIGIE-SCIAN` tiene 11,495 códigos de origen únicos: 11,452 NICO de diez dígitos y 43 fracciones explícitas de ocho dígitos. Cada fila da una clase SCIAN de seis dígitos. Las 43 fracciones no tienen descendientes de diez dígitos en este libro, y su correspondencia de ocho dígitos **no** se copia a NICO nuevos. La hoja inversa `SCIAN-TIGIE` agrupa muchos códigos arancelarios bajo cada clase.

## Construir la exportación

Para generar un JSON determinista en un entorno de mantenimiento con `openpyxl`:

```sh
python scripts/build_scian_crosswalk.py --source-file tigie_scian_2025.xlsx --output out/scian-2025.json
```

Sin `--source-file`, descarga el libro oficial. Antes de escribir, el generador verifica el SHA completo, los nombres de las hojas, los encabezados, los conteos exactos, la unicidad y la longitud de los códigos. Los consumidores deben distinguir `mapped` de `not_in_2025_source`, porque una release posterior puede tener códigos más allá del corte de la fuente. La función `lookup` del generador es una ayuda de validación; este primer paso empaqueta el mapa compacto, pero no publica un campo SCIAN por registro.

## Relacionado

- [Fuentes](../sources.md)
- [Modelo de datos](../data-model.md)
