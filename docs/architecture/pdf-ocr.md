# Optional local OCR for official PDFs

## Decision

The repository may use OCR as a bounded extraction fallback for scanned official
PDFs. It must not replace native PDF text extraction, legal-operation parsing,
field reconciliation, human review, or certification.

The initial implementation uses the existing PyMuPDF maintainer dependency and
its local Tesseract-backed Page.get_textpage_ocr capability. No cloud OCR API,
API key, remote upload, model inference, or new mandatory Python dependency is
introduced.

## Processing flow

1. Extract embedded PDF text first.
2. Run OCR only when a page contains fewer than the configured minimum native
   text characters.
3. Run locally through PyMuPDF and local Tesseract language data. Default
   language is Spanish plus English (spa+eng), DPI is 200, and the default
   document limit is 100 pages.
4. Return page number, extraction method, and raw text. Preserve the original
   PDF and its existing source-document identity/hash separately.
5. Send OCR output through the existing deterministic parsers and negative
   tests. OCR output is evidence with uncertain recognition, not a legal fact.
6. Require human approval for legal operations and certification. No OCR result
   may directly activate a publication or alter the published dataset.

## Installation and operating cost

Install the repository's existing maintainer extra and the Tesseract executable
with Spanish and English trained data. Tesseract itself is Apache-2.0 licensed.
The OCR operation is local CPU processing: there is no per-page API charge and
no document leaves the machine. Costs are machine/runner time, initial
installation, and language-data storage.

For GitHub-hosted standard Linux x64 runners, the published rate is USD 0.006
per minute for private-repository metered use; standard runners in public
repositories are free under GitHub Actions billing. As an illustration, 10
additional billable minutes would be USD 0.06. Actual incremental time must be
measured on representative scanned DOF files before enabling OCR in scheduled
workflows. Avoid running OCR on every PDF or every daily run.

## Integration test boundary

The PR adds a dedicated CI job that installs local Tesseract with Spanish and English language data. It exercises the actual PyMuPDF/Tesseract path against (a) a synthetic image-only PDF and (b) a rasterized page from the repository's existing official tariff-decree fixture, checking recognition of its tariff fraction. The job uses no network at test time and does not modify the source fixture. This validates one technical OCR case, not full legal extraction completeness or legal effect. Runtime and CPU use are recorded after the first successful run before considering any scheduled shadow integration.

## Limits and failure policy

The initial helper caps documents at 100 pages and OCR resolution at 400 DPI.
It rejects malformed language identifiers and invalid configuration. Missing
Tesseract or language data raises a page-specific error. It does not silently
return empty text as a successful extraction.

## Licensing review

Tesseract is Apache-2.0. PyMuPDF is distributed under AGPLv3 or a commercial
license; the repository already uses PyMuPDF in its optional maintainer tooling.
Before distributing a bundled or hosted OCR service, review the project's
existing PyMuPDF licensing posture and AGPL obligations. This feature does not
change the package's mandatory dependencies or add a proprietary OCR service.

## Rollout

- [ ] Unit tests pass in CI.
- [ ] Install Tesseract and Spanish/English language data in an isolated
  maintainer environment.
- [ ] Benchmark native-text vs scanned official PDFs and record pages/second,
  wall time, memory, and extraction quality.
- [ ] Run shadow-only on historical fixtures; compare OCR text to official
  human-readable source.
- [ ] Human reviewer approves extraction quality and operating budget.
- [ ] Only then consider scheduled shadow integration. Publication remains
  behind existing review and certification procedures.
