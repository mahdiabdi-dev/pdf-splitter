# pdf-splitter# PDF Splitter

A Python command-line tool that splits PDF files into one PDF per unique ID.
It reads the text of every page, finds the IDs, and collects all pages of the
same ID into a new file, even when those pages are scattered across the
document or across several input files.

## What it does
- Reads one PDF file or every PDF in a folder
- Finds IDs on each page with a configurable regular expression
- Collects the pages of each ID (from all input files) into one new PDF
- A page that contains several IDs is added to each of them
- Preview mode by default: nothing is written until you add `--apply`
- Lists pages where no ID was found instead of guessing
- Skips broken or password-protected files and tells you which ones
- Detects PDFs without a text layer (scanned images) and stops with a clear message

## Requirements
- Python 3
- [PyMuPDF](https://pymupdf.readthedocs.io/)

```bash
python -m pip install -r requirements.txt
```

## Usage

Create two sample PDFs with scattered IDs:

```bash
python generate_sample_pdf.py
```

Preview (nothing is written):

```bash
python splitter.py sample_pdfs
```

Write one PDF per ID into the `output` folder:

```bash
python splitter.py sample_pdfs --apply
```

Options:

| Option | Meaning |
|---|---|
| `input` | A PDF file, or a folder that contains PDF files |
| `--pattern` | Regular expression for the ID. If it contains a group `(...)`, the group is the ID. Default: `ID:\s*(\d{6})` |
| `--output` | Folder for the new PDFs (default: `output`) |
| `--apply` | Actually write the files |

Example with a different ID format:

```bash
python splitter.py my_pdfs --pattern "Invoice No\.\s*(\d+)" --apply
```

## Example output

```
Files read: 2, pages: 8
Unique IDs found: 4
  100001: 3 page(s)
  100002: 2 page(s)
  100003: 2 page(s)
  100004: 1 page(s)
Pages without an ID: 1
  report_a.pdf, page 4

Preview only. Add --apply to write the files.
```

## How it works
1. Every PDF is opened once and the text of each page is extracted.
2. Pages are grouped by the IDs found in their text.
3. For each ID, its pages are copied (in input order) into a new PDF named after the ID.

## Tests

```bash
python -m pip install pytest
python -m pytest -v
```

The tests cover ID detection, grouping across files, preview mode, scanned
(textless) PDFs, broken files, and the generated output files.

## Limitations
- **Scanned PDFs are not supported.** They have no text to read and would need OCR.
- **The ID format is an assumption.** The default pattern only matches `ID:` followed
  by 6 digits. Real documents need the correct `--pattern`.
- **Pages without an ID are not assigned to any file.** If such pages are continuations
  of the previous page's ID, the logic needs to change.
- Tested only on small sample PDFs created by `generate_sample_pdf.py`. Speed and memory
  with very large files or about 1000 output files have not been tested.
- Output files are named after the ID. Characters that are not letters, digits, `-`
  or `_` are replaced by `_`.

## Author
Mahdi, [GitHub](https://github.com/mahdiabdi-dev)