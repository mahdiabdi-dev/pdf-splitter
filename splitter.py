from pathlib import Path
import argparse
import re

try:
    import pymupdf
except ImportError:  # older PyMuPDF versions use the name "fitz"
    import fitz as pymupdf

# Default ID format: "ID:" followed by 6 digits. Change it with --pattern.
DEFAULT_PATTERN = r"ID:\s*(\d{6})"


def find_ids(text, pattern=DEFAULT_PATTERN):
    """Return the unique IDs found in a page's text, in order of appearance."""
    ids = []
    for match in re.finditer(pattern, text):
        value = match.group(1) if match.groups() else match.group(0)
        if value not in ids:
            ids.append(value)
    return ids


def group_pages(pages, pattern=DEFAULT_PATTERN):
    """Group pages by ID.

    `pages` is a list of (source, page_number, text).
    Returns (groups, unmatched):
      groups    = {id: [(source, page_number), ...]}
      unmatched = [(source, page_number), ...] for pages where no ID was found
    A page that contains several IDs is added to each of them.
    """
    groups = {}
    unmatched = []
    for source, page_number, text in pages:
        ids = find_ids(text, pattern)
        if not ids:
            unmatched.append((source, page_number))
        for pdf_id in ids:
            groups.setdefault(pdf_id, []).append((source, page_number))
    return groups, unmatched


def safe_name(pdf_id):
    """Turn an ID into a safe file name (no slashes or special characters)."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", pdf_id)


def find_pdfs(path):
    """Return a list of PDF files: the file itself, or all PDFs in a folder."""
    path = Path(path)
    if path.is_file():
        return [path] if path.suffix.lower() == ".pdf" else []
    if path.is_dir():
        return sorted(p for p in path.iterdir()
                      if p.is_file() and p.suffix.lower() == ".pdf")
    return []


def open_documents(pdf_paths):
    """Open every PDF once. Files that are broken or password-protected are skipped."""
    documents = {}
    for path in pdf_paths:
        try:
            doc = pymupdf.open(str(path))
        except Exception as error:
            print(f"Could not open {path.name}: {error}")
            continue
        if doc.needs_pass:
            print(f"Skipped (password protected): {path.name}")
            doc.close()
            continue
        documents[path] = doc
    return documents


def read_pages(documents):
    """Yield (source, page_number, text) for every page of every document."""
    for source, doc in documents.items():
        for page_number in range(doc.page_count):
            yield source, page_number, doc[page_number].get_text()


def write_group(pdf_id, pages, documents, output_dir, used_names):
    """Create one PDF that contains all pages of one ID."""
    name = safe_name(pdf_id)
    candidate, counter = name, 2
    while candidate in used_names:  # two IDs can end up with the same safe name
        candidate = f"{name}_{counter}"
        counter += 1
    used_names.add(candidate)

    out = pymupdf.open()
    try:
        for source, page_number in pages:
            out.insert_pdf(documents[source], from_page=page_number, to_page=page_number)
        out.save(str(Path(output_dir) / f"{candidate}.pdf"))
    finally:
        out.close()


def print_report(groups, unmatched, file_count, page_count, limit=20):
    print(f"Files read: {file_count}, pages: {page_count}")
    print(f"Unique IDs found: {len(groups)}")
    for pdf_id in sorted(groups)[:limit]:
        print(f"  {pdf_id}: {len(groups[pdf_id])} page(s)")
    if len(groups) > limit:
        print(f"  ... and {len(groups) - limit} more")
    if unmatched:
        print(f"Pages without an ID: {len(unmatched)}")
        for source, page_number in unmatched[:10]:
            print(f"  {source.name}, page {page_number + 1}")
        if len(unmatched) > 10:
            print(f"  ... and {len(unmatched) - 10} more")


def split(input_path, pattern=DEFAULT_PATTERN, output_dir="output", apply=False):
    """Split PDFs by ID. Without apply=True nothing is written (preview only)."""
    pdf_paths = find_pdfs(input_path)
    if not pdf_paths:
        print("No PDF files found.")
        return None

    documents = open_documents(pdf_paths)
    try:
        pages = list(read_pages(documents))
        if not pages:
            print("No readable pages found.")
            return None
        if not any(text.strip() for _, _, text in pages):
            print("No text found in these PDFs. They may be scanned images, "
                  "which need OCR (not supported by this tool).")
            return None

        groups, unmatched = group_pages(pages, pattern)
        print_report(groups, unmatched, len(documents), len(pages))

        if not groups:
            print("No IDs matched the pattern. Check --pattern.")
            return groups, unmatched

        if apply:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            used_names = set()
            for pdf_id in sorted(groups):
                write_group(pdf_id, groups[pdf_id], documents, output_dir, used_names)
            print(f"\nWrote {len(groups)} file(s) to {output_dir}")
        else:
            print("\nPreview only. Add --apply to write the files.")
        return groups, unmatched
    finally:
        for doc in documents.values():
            doc.close()


def main():
    parser = argparse.ArgumentParser(description="Split PDFs into one PDF per unique ID.")
    parser.add_argument("input", help="A PDF file, or a folder that contains PDF files")
    parser.add_argument("--pattern", default=DEFAULT_PATTERN,
                        help="Regular expression for the ID. If it has a group (...), "
                             "the group is the ID. Default: %(default)s")
    parser.add_argument("--output", default="output", help="Folder for the new PDFs")
    parser.add_argument("--apply", action="store_true",
                        help="Actually write the files (default is preview only)")
    args = parser.parse_args()
    split(args.input, args.pattern, args.output, args.apply)


if __name__ == "__main__":
    main()