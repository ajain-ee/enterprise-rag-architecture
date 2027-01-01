# pdf-parser Specification

## Purpose
TBD - created by archiving change p1-s4-pdf-parser-gates. Update Purpose after archive.
## Requirements
### Requirement: PdfParser port reports page count without leaking library types
The system SHALL define a `PdfParser` port in `rag.ports` with `page_count(data: bytes) -> int` and an error type `PdfError`. `page_count` SHALL return the number of pages of a PDF given as bytes, and SHALL raise `PdfError` when the bytes cannot be opened as a PDF. The provider exception SHALL be preserved as `__cause__`. No provider type SHALL appear in the port's signatures or exceptions.

#### Scenario: Valid PDF
- **WHEN** `page_count` is called with the bytes of a three-page PDF
- **THEN** it returns 3

#### Scenario: Not a PDF
- **WHEN** `page_count` is called with HTML bytes
- **THEN** it raises `PdfError`

#### Scenario: Truncated PDF
- **WHEN** `page_count` is called with the first half of a valid PDF
- **THEN** it raises `PdfError` with the provider exception as `__cause__`

#### Scenario: Empty input
- **WHEN** `page_count` is called with zero bytes
- **THEN** it raises `PdfError`

### Requirement: pypdfium2 adapter implements the port and releases the document
The `Pypdfium2PdfParser` adapter SHALL implement `PdfParser` using `pypdfium2`. It SHALL close the opened document on every path, including when reading the page count fails. It SHALL NOT map exceptions other than pdfium open errors and invalid-input errors to `PdfError`.

#### Scenario: Document closed after success
- **WHEN** `page_count` succeeds
- **THEN** the underlying document has been closed

