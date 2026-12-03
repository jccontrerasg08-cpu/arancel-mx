# INEGI TIGIE–SCIAN 2025 source contract

INEGI publishes an official 2025 workbook correlating TIGIE 2022 codes with
SCIAN México 2023 classes for statistical origin analysis. The 2025 version
includes TIGIE changes through 31 October 2025. This is not an assessment of
NOM compliance, treaty eligibility, or the current legal classification.

Source: <https://www.inegi.org.mx/app/tigie/>. Workbook:
<https://www.inegi.org.mx/contenidos/app/tigie/tabla-correlacion-actualizacion-2025.xlsx?v=0.0.1>.
Reuse terms: <https://www.inegi.org.mx/inegi/terminos.html>.

The pinned XLSX SHA-256 is
`50100ee65a3dd80aa57d1b413ae0b39cdd1267a6b3bf3326ca5121b9734674e0`.
The forward `TIGIE-SCIAN` sheet has 11,495 unique source codes: 11,452
ten-digit NICO codes and 43 explicit eight-digit fractions. Each row supplies
one six-digit SCIAN class. The 43 fractions have no ten-digit descendant in
this workbook. Their eight-digit mappings must **not** be copied to new NICOs.
The reverse `SCIAN-TIGIE` sheet groups many tariff codes under each class.

To build a deterministic JSON export in a maintainer environment with
`openpyxl` installed:

```sh
python scripts/build_scian_crosswalk.py --source-file tigie_scian_2025.xlsx --output out/scian-2025.json
```

Omit `--source-file` to download the official workbook. The builder verifies
the full SHA, sheet names, headers, exact counts, uniqueness and code lengths
before writing output. Consumers must distinguish `mapped` from
`not_in_2025_source`; a later release can contain codes beyond the source's
cutoff. The `lookup` function in the builder is a validation helper; this first
step packages the compact map but does not publish a live per-record SCIAN field.
