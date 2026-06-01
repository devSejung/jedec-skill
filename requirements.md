# Task: Build JEDEC LPDDR PDF-to-Markdown/JSONL Conversion Pipeline

## Background

I have JEDEC JESD209 PDF documents for LPDDR4, LPDDR4X, LPDDR5, LPDDR5X, and LPDDR6.

In my company environment, humans can open and read the PDFs, but automated tools cannot reliably read the PDFs because security software locks or blocks programmatic PDF access.

Therefore, I need to convert the PDFs outside that environment into clean Markdown and structured JSONL files. The final output will be used by an internal JEDEC reference skill/search assistant. The runtime skill must not depend on PDF parsing.

The goal is not just to make a pretty Markdown file. The goal is to create reliable, searchable, citation-friendly document data.

The generated output must preserve:
- JEDEC document name
- LPDDR generation
- revision
- page number
- section number
- section title
- tables
- timing parameters
- mode register tables
- command tables
- figures/images metadata
- notes and footnotes

The pipeline should be robust enough to inspect whether the conversion succeeded.

---

## Goal

Build a Python-based pipeline that converts JEDEC JESD209 PDFs into:

```text
docs/
  lpddr4/
    clean.md
    sections.jsonl
    tables.jsonl
    figures.jsonl
    manifest.json
    images/

  lpddr4x/
    clean.md
    sections.jsonl
    tables.jsonl
    figures.jsonl
    manifest.json
    images/

  lpddr5/
    clean.md
    sections.jsonl
    tables.jsonl
    figures.jsonl
    manifest.json
    images/

  lpddr5x/
    clean.md
    sections.jsonl
    tables.jsonl
    figures.jsonl
    manifest.json
    images/

  lpddr6/
    clean.md
    sections.jsonl
    tables.jsonl
    figures.jsonl
    manifest.json
    images/

Also create validation reports:

reports/
  lpddr5_conversion_report.md
  lpddr5_quality.json

The output should be usable by a future RAG/search skill that answers questions like:

LPDDR5에서 tRFC 찾아줘
LPDDR6에서 WCK 관련 내용 찾아줘
MR13 bit 설명해줘
Read timing diagram 찾아줘
Important Requirements
1. Do not rely on PDFs at runtime

The final search skill will only use:

clean.md
sections.jsonl
tables.jsonl
figures.jsonl
manifest.json
images/

PDFs are only used during conversion.

2. Preserve page information

Every section/table/figure record must include source page information.

Example JSONL record:

{
  "doc": "JESD209-5C",
  "generation": "LPDDR5",
  "revision": "C",
  "page_start": 214,
  "page_end": 214,
  "section": "12.3",
  "title": "AC Timing Parameters",
  "record_type": "section",
  "text": "..."
}

Markdown should include page markers:

<!-- doc: JESD209-5C -->
<!-- generation: LPDDR5 -->
<!-- page: 214 -->
<!-- section: 12.3 -->

## 12.3 AC Timing Parameters
3. Preserve technical symbols exactly

Do not normalize, rename, lowercase, or alter JEDEC symbols.

Examples that must be preserved exactly:

tRFC
tRCD
tRP
tRAS
tFAW
tCK
MR13
MR14
MRW
MRR
MPC
WCK
CK
CA
DQS
DQ
ODT
DBI
ZQ
VDD
VDDQ

Do not convert tRFC into trfc.
Do not convert MR13 into mr13.
Do not alter bracket notation like OP[7:0].

4. Tables are critical

JEDEC documents are table-heavy. The pipeline must prioritize tables.

Extract tables into tables.jsonl.

Each table record should include:

{
  "doc": "JESD209-5C",
  "generation": "LPDDR5",
  "revision": "C",
  "page_start": 214,
  "page_end": 215,
  "section": "12.3",
  "table_title": "AC Timing Parameters",
  "table_type": "timing",
  "columns": ["Symbol", "Parameter", "Min", "Max", "Unit", "Notes"],
  "markdown_table": "...",
  "rows": [],
  "notes": [],
  "footnotes": [],
  "source_text": "...",
  "extraction_warnings": []
}

Allowed table_type values:

timing
mode_register
command
electrical
truth_table
feature
unknown

If table reconstruction is uncertain, keep the raw source text and add an extraction warning instead of guessing.

5. Figures and images

Extract useful figures/images into:

images/
figures.jsonl

Do not base64-embed images into Markdown.

Markdown should reference images by relative path:

![Read Timing Diagram](images/p142_fig01.png)

Each figure record should include:

{
  "doc": "JESD209-5C",
  "generation": "LPDDR5",
  "revision": "C",
  "page": 142,
  "section": "8.3.2",
  "figure_number": "Figure 23",
  "caption": "Read Timing Diagram",
  "image_path": "images/p142_fig01.png",
  "keywords": ["READ", "WCK", "DQS", "timing"],
  "extraction_warnings": []
}

Decorative images, logos, watermarks, and blank images should be filtered out if possible.

6. Header/footer cleanup

Remove repeated PDF artifacts from clean output, such as:

JEDEC Standard No. ...
Page ...
Copyright ...
Downloaded by ...
PLEASE! DON'T VIOLATE THE LAW!

But do not lose page metadata.
Page number should be stored in metadata, not repeated as body text.

7. Section detection

Detect JEDEC-style section headings such as:

1 Scope
2 Normative References
3 Terms and Definitions
12 AC Timing Parameters
12.3 AC Timing Parameters
12.3.1 ...

Create sections.jsonl.

Each section should include:

{
  "doc": "JESD209-5C",
  "generation": "LPDDR5",
  "revision": "C",
  "page_start": 214,
  "page_end": 215,
  "section": "12.3",
  "title": "AC Timing Parameters",
  "record_type": "section",
  "text": "...",
  "keywords": ["AC Timing", "tRFC", "tRCD"],
  "extraction_warnings": []
}
8. Output must be deterministic

Running the same command twice should produce stable output paths and stable JSONL ordering.

Preferred Tools

Use Python.

Try these conversion backends in this order:

Marker
Docling
PyMuPDF / PyMuPDF4LLM fallback

The implementation should be modular so the backend can be switched.

Example CLI:

python -m jedec_convert convert \
  --input raw/JESD209-5C.pdf \
  --doc JESD209-5C \
  --generation LPDDR5 \
  --revision C \
  --backend marker \
  --output docs/lpddr5

If Marker is not installed, print clear installation instructions and fail gracefully.

Expected CLI Commands

Implement these commands:

Convert
python -m jedec_convert convert \
  --input raw/JESD209-5C.pdf \
  --doc JESD209-5C \
  --generation LPDDR5 \
  --revision C \
  --backend marker \
  --output docs/lpddr5

This should produce:

docs/lpddr5/clean.md
docs/lpddr5/sections.jsonl
docs/lpddr5/tables.jsonl
docs/lpddr5/figures.jsonl
docs/lpddr5/manifest.json
docs/lpddr5/images/
Validate
python -m jedec_convert validate \
  --input docs/lpddr5 \
  --report reports/lpddr5_conversion_report.md

This should inspect the generated output and create a human-readable report.

Search smoke test
python -m jedec_convert smoke-test \
  --input docs/lpddr5 \
  --terms tRFC,tRCD,tRP,MR13,MR14,MRW,MPC,WCK,ODT,DBI

This should print counts and locations for important terms.

Validation Requirements

Create validation logic that checks:

File existence

Required files:

clean.md
sections.jsonl
tables.jsonl
figures.jsonl
manifest.json
JSONL validity

Every line in JSONL files must be valid JSON.

Check:

sections.jsonl
tables.jsonl
figures.jsonl
Required fields

For sections.jsonl, required fields:

doc
generation
revision
page_start
page_end
section
title
record_type
text
keywords
extraction_warnings

For tables.jsonl, required fields:

doc
generation
revision
page_start
page_end
section
table_title
table_type
columns
markdown_table
rows
notes
footnotes
source_text
extraction_warnings

For figures.jsonl, required fields:

doc
generation
revision
page
section
figure_number
caption
image_path
keywords
extraction_warnings
Page metadata check

Report:

- number of pages detected
- first page number
- last page number
- number of records with missing page metadata
Section quality check

Report:

- number of sections extracted
- top-level section count
- subsection count
- sections with empty text
- suspicious section titles
Table quality check

Report:

- number of tables extracted
- number of timing tables
- number of mode register tables
- number of command/truth tables
- tables with zero columns
- tables with zero rows and empty markdown_table
- tables with extraction warnings
Figure quality check

Report:

- number of figures extracted
- number of image files
- broken image references
- figures with missing caption
Keyword smoke test

Search for important JEDEC terms and report counts.

Default terms:

tRFC
tRCD
tRP
tRAS
tFAW
tCK
MR13
MR14
MRW
MRR
MPC
WCK
ODT
DBI
Refresh
Read
Write
Command

For each term, report:

term
count in clean.md
count in sections.jsonl
count in tables.jsonl
example locations

If important terms have zero hits, mark as suspicious.

Conversion Quality Report

Generate a Markdown report like:

# JEDEC Conversion Report: JESD209-5C / LPDDR5

## Summary

- Output directory: docs/lpddr5
- Clean Markdown: OK
- Sections JSONL: OK
- Tables JSONL: OK
- Figures JSONL: OK
- Images: OK

## Page Metadata

- Pages detected: 384
- Records missing page info: 0

## Sections

- Sections extracted: 182
- Empty sections: 3
- Suspicious headings: 2

## Tables

- Tables extracted: 97
- Timing tables: 12
- Mode register tables: 24
- Command/truth tables: 8
- Tables with warnings: 11

## Figures

- Figures extracted: 34
- Broken image links: 0

## Keyword Smoke Test

| Term | clean.md | sections.jsonl | tables.jsonl | Status |
|---|---:|---:|---:|---|
| tRFC | 18 | 7 | 11 | OK |
| MR13 | 9 | 3 | 6 | OK |
| WCK | 42 | 21 | 14 | OK |

## Warnings

- Page 214 table may have broken columns.
- Page 215 appears to be continuation of previous timing table.
Implementation Notes
Recommended project structure
jedec_convert/
  __init__.py
  __main__.py
  cli.py
  backends/
    __init__.py
    marker_backend.py
    docling_backend.py
    pymupdf_backend.py
  pipeline/
    cleanup.py
    sections.py
    tables.py
    figures.py
    markdown_builder.py
    manifest.py
  validation/
    validate.py
    smoke.py
    report.py
  utils/
    jsonl.py
    text.py
    paths.py

tests/
  test_jsonl.py
  test_cleanup.py
  test_sections.py
  test_validation.py

README.md
requirements.txt
Backend behavior

The backend should produce an intermediate representation:

@dataclass
class ExtractedPage:
    page_number: int
    text: str
    markdown: str | None
    images: list[ExtractedImage]
    raw: dict
@dataclass
class ExtractedImage:
    page_number: int
    image_path: str
    caption: str | None
    bbox: tuple | None

The rest of the pipeline should consume this intermediate representation, not backend-specific output.

Cleanup rules

Implement configurable cleanup patterns.

Remove repeated lines matching patterns like:

JEDEC Standard No\.\s*209.*
Copyright.*JEDEC.*
Downloaded by.*
PLEASE.*DON.?T VIOLATE.*
^\s*Page\s+\d+\s*$

Do not remove technical content.

Keep a log of removed lines in debug mode.

Section extraction

Use regex-based section detection first.

Possible regex:

^(?P<section>\d+(?:\.\d+)*)\s+(?P<title>[A-Z][A-Za-z0-9 ,/\-\(\)\[\]:]+)$

But do not assume this catches everything.
If uncertain, keep text under the previous section.

Table extraction

Use backend-provided tables if available.

If not available, use Markdown table detection:

| A | B |
|---|---|
| x | y |

Also detect table-like blocks containing repeated spacing and known column names:

Symbol
Parameter
Min
Max
Unit
Note

Classify tables using heuristics:

contains Symbol, Min, Max, Unit → timing
contains MR, OP[ or Mode Register → mode_register
contains Command, Truth, CA → command or truth_table
contains Voltage, Current, VDD, VDDQ → electrical

If classification is uncertain, use unknown.

Do not hallucinate missing cells.

Figure extraction

If backend extracts images, copy them to:

images/

Generate stable names:

p{page:03d}_fig{index:02d}.png

Try to detect captions from nearby text:

Figure 12 ...
FIGURE 12 ...

If no caption is found, set caption to null and add an extraction warning.

Manifest

Create manifest.json:

{
  "doc": "JESD209-5C",
  "generation": "LPDDR5",
  "revision": "C",
  "source_pdf_name": "JESD209-5C.pdf",
  "converted_at": "2026-05-18T00:00:00Z",
  "backend": "marker",
  "outputs": {
    "clean_md": "clean.md",
    "sections_jsonl": "sections.jsonl",
    "tables_jsonl": "tables.jsonl",
    "figures_jsonl": "figures.jsonl",
    "images_dir": "images"
  },
  "quality": {
    "sections": 0,
    "tables": 0,
    "figures": 0,
    "warnings": 0
  }
}
README

Create a README explaining:

Why this tool exists
How to install dependencies
How to run conversion
How to validate output
How to inspect reports
Known limitations
How the generated files are intended to be used by a search/RAG skill
Acceptance Criteria

The task is complete when:

I can run a conversion command on one JESD209 PDF.
The tool creates clean.md, sections.jsonl, tables.jsonl, figures.jsonl, manifest.json.
The tool creates an image directory when images exist.
The validation command generates a Markdown quality report.
The smoke-test command finds important terms such as tRFC, MR13, WCK if they exist in the document.
The output preserves page, section, and document metadata.
The code is modular enough to change conversion backend later.
The README explains the full workflow.
Do not do this

Do not build the final chatbot or RAG service yet.

This task is only for the PDF-to-Markdown/JSONL conversion pipeline and validation tooling.

Do not require cloud services.

Do not require external APIs.

Do not send document content outside the local machine.

Do not remove technical notes, conditions, or footnotes.

Do not invent missing table cells.

Do not silently drop pages.

Do not base64-embed images into Markdown.

Final deliverable

Produce the code, README, requirements file, and example commands.

After implementing, run or describe a local test command using a sample input path:

python -m jedec_convert convert \
  --input raw/JESD209-5C.pdf \
  --doc JESD209-5C \
  --generation LPDDR5 \
  --revision C \
  --backend marker \
  --output docs/lpddr5

python -m jedec_convert validate \
  --input docs/lpddr5 \
  --report reports/lpddr5_conversion_report.md

python -m jedec_convert smoke-test \
  --input docs/lpddr5 \
  --terms tRFC,tRCD,tRP,MR13,MR14,MRW,MPC,WCK,ODT,DBI