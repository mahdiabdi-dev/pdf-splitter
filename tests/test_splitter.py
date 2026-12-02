import splitter

pymupdf = splitter.pymupdf


def make_pdf(path, pages):
    """Create a small PDF with one page per text."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=12)
    doc.save(str(path))
    doc.close()


def page_texts(path):
    """Return the text of every page of a PDF."""
    doc = pymupdf.open(str(path))
    texts = [doc[i].get_text() for i in range(doc.page_count)]
    doc.close()
    return texts


# ---------- pure logic (no PDF files needed) ----------

def test_find_ids_returns_unique_ids_in_order():
    text = "ID: 100002 ... ID: 100001 ... ID: 100002 again"
    assert splitter.find_ids(text) == ["100002", "100001"]


def test_find_ids_without_match_is_empty():
    assert splitter.find_ids("nothing here") == []


def test_find_ids_with_custom_pattern():
    assert splitter.find_ids("Order AB-77 and AB-12", r"AB-\d+") == ["AB-77", "AB-12"]


def test_group_pages_collects_scattered_pages_across_files():
    pages = [
        ("a.pdf", 0, "ID: 100001"),
        ("a.pdf", 1, "ID: 100002"),
        ("b.pdf", 0, "ID: 100001"),
    ]
    groups, unmatched = splitter.group_pages(pages)
    assert groups["100001"] == [("a.pdf", 0), ("b.pdf", 0)]
    assert groups["100002"] == [("a.pdf", 1)]
    assert unmatched == []


def test_group_pages_reports_pages_without_id():
    groups, unmatched = splitter.group_pages([("a.pdf", 0, "ID: 100001"), ("a.pdf", 1, "no id")])
    assert list(groups) == ["100001"]
    assert unmatched == [("a.pdf", 1)]


def test_page_with_two_ids_goes_to_both():
    groups, _ = splitter.group_pages([("a.pdf", 0, "ID: 100001 and ID: 100002")])
    assert groups["100001"] == [("a.pdf", 0)]
    assert groups["100002"] == [("a.pdf", 0)]


def test_safe_name_removes_special_characters():
    assert splitter.safe_name("a/b:c") == "a_b_c"
    assert splitter.safe_name("100001") == "100001"


# ---------- real PDF files ----------

SAMPLE_A = [
    "ID: 100001\nAlice",
    "ID: 100002\nBob",
    "ID: 100001\nAlice continued",
    "Cover note without an id",
]
SAMPLE_B = [
    "ID: 100003\nCarol",
    "ID: 100001\nAlice second",
    "ID: 100002 and ID: 100003\nShared",
    "ID: 100004\nDan",
]


def test_split_writes_one_pdf_per_id(tmp_path):
    make_pdf(tmp_path / "a.pdf", SAMPLE_A)
    make_pdf(tmp_path / "b.pdf", SAMPLE_B)
    out = tmp_path / "out"

    splitter.split(tmp_path, output_dir=out, apply=True)

    names = sorted(p.name for p in out.iterdir())
    assert names == ["100001.pdf", "100002.pdf", "100003.pdf", "100004.pdf"]
    assert len(page_texts(out / "100001.pdf")) == 3
    assert len(page_texts(out / "100002.pdf")) == 2
    assert len(page_texts(out / "100003.pdf")) == 2
    assert len(page_texts(out / "100004.pdf")) == 1


def test_output_pages_contain_the_right_id(tmp_path):
    make_pdf(tmp_path / "a.pdf", SAMPLE_A)
    make_pdf(tmp_path / "b.pdf", SAMPLE_B)
    out = tmp_path / "out"

    splitter.split(tmp_path, output_dir=out, apply=True)

    for pdf_id in ["100001", "100002", "100003", "100004"]:
        for text in page_texts(out / f"{pdf_id}.pdf"):
            assert pdf_id in text


def test_preview_writes_nothing(tmp_path):
    make_pdf(tmp_path / "a.pdf", SAMPLE_A)
    out = tmp_path / "out"

    splitter.split(tmp_path, output_dir=out, apply=False)

    assert not out.exists()


def test_single_file_input(tmp_path):
    make_pdf(tmp_path / "a.pdf", SAMPLE_A)
    out = tmp_path / "out"

    splitter.split(tmp_path / "a.pdf", output_dir=out, apply=True)

    assert sorted(p.name for p in out.iterdir()) == ["100001.pdf", "100002.pdf"]


def test_pdf_without_text_is_not_split(tmp_path, capsys):
    doc = pymupdf.open()
    doc.new_page()  # blank page, like a scanned image without a text layer
    doc.save(str(tmp_path / "blank.pdf"))
    doc.close()
    out = tmp_path / "out"

    result = splitter.split(tmp_path, output_dir=out, apply=True)

    assert result is None
    assert not out.exists()
    assert "No text found" in capsys.readouterr().out


def test_no_matching_ids_writes_nothing(tmp_path, capsys):
    make_pdf(tmp_path / "a.pdf", ["just some text", "more text"])
    out = tmp_path / "out"

    splitter.split(tmp_path, output_dir=out, apply=True)

    assert not out.exists()
    assert "No IDs matched" in capsys.readouterr().out


def test_missing_input_prints_message(tmp_path, capsys):
    assert splitter.split(tmp_path / "nothing-here") is None
    assert "No PDF files found" in capsys.readouterr().out


def test_broken_pdf_is_skipped(tmp_path, capsys):
    make_pdf(tmp_path / "good.pdf", SAMPLE_A)
    (tmp_path / "broken.pdf").write_text("this is not a pdf")
    out = tmp_path / "out"

    splitter.split(tmp_path, output_dir=out, apply=True)

    assert "broken.pdf" in capsys.readouterr().out
    assert (out / "100001.pdf").exists()