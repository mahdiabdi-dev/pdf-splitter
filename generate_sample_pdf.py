from pathlib import Path

try:
    import pymupdf
except ImportError:  # older PyMuPDF versions use the name "fitz"
    import fitz as pymupdf


def make_pdf(path, pages):
    """Create a PDF with one page per text in `pages`."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=12)
    doc.save(str(path))
    doc.close()


def main():
    out = Path(__file__).parent / "sample_pdfs"
    out.mkdir(exist_ok=True)

    # IDs are scattered across pages and across both files.
    make_pdf(out / "report_a.pdf", [
        "ID: 100001\nCustomer: Alice\nBalance: 120",
        "ID: 100002\nCustomer: Bob\nBalance: 75",
        "ID: 100001\nAlice - continued\nNotes: paid on time",
        "Cover note\nThis page has no ID",
    ])
    make_pdf(out / "report_b.pdf", [
        "ID: 100003\nCustomer: Carol\nBalance: 300",
        "ID: 100001\nAlice - second statement",
        "ID: 100002 and ID: 100003\nShared page for Bob and Carol",
        "ID: 100004\nCustomer: Dan\nBalance: 10",
    ])
    print("Created 2 sample PDFs in", out)


if __name__ == "__main__":
    main()