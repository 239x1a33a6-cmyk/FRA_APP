"""Checks the splitting rules, using small examples and the real PDFs."""

import hashlib
from dataclasses import replace

import pytest
from pypdf import PdfWriter

from app.checklist import CHECKS
from app.chunking import MAX_TOKENS, chunk_lines, join_lines, split_by_size
from app.pdf_reader import IngestionError, Line, clean_page, read_source
from app.sources import DOCS_DIR, load_sources


def count_words(text):
    """Stands in for the real tokenizer, so these tests stay fast and offline."""
    return len(text.split())


@pytest.fixture(scope="module")
def documents():
    return {
        source.style: chunk_lines(
            read_source(source, DOCS_DIR), source.style, count_words
        )
        for source in load_sources()
    }


def section_numbers(chunks, word):
    names = [c.section.split(":")[0] for c in chunks if c.section.startswith(word)]
    return [name.removeprefix(word).strip() for name in dict.fromkeys(names)]


def test_every_section_and_rule_is_found_in_order(documents):
    assert section_numbers(documents["act"], "Section") == [str(n) for n in range(1, 15)]
    assert section_numbers(documents["rules"], "Rule") == (
        "1 2 2A 3 4 5 6 7 8 9 10 11 12 12A 12B 13 14 15 16".split()
    )
    assert section_numbers(documents["guidelines"], "Guideline") == "i ii iii iv v vi".split()


def test_outdated_2007_wording_is_not_stored(documents):
    text = " ".join(chunk.content for chunk in documents["rules"])
    assert "not be less than one-half of all members" in text  # current quorum
    assert "two thirds of all members" not in text  # replaced in 2012
    assert "Substituted by" not in text and "#" not in text


def test_page_numbers_match_the_pdf(documents):
    chunk = next(c for c in documents["rules"] if "voter identity card" in c.content)
    assert chunk.section.startswith("Rule 13:")
    assert chunk.page == 30


def test_footnotes_and_their_markers_are_removed():
    page = "16\nIndiaCode\nof those present and voting.10\n10 Substituted by Rule 5(ii)\nold text"
    assert clean_page(page) == ["of those present and voting."]


def test_real_numbers_are_kept():
    page = "See rule 10 and 10 Gram Sabhas, 2010.\n10 Inserted by Rule 3"
    assert clean_page(page) == ["See rule 10 and 10 Gram Sabhas, 2010."]


def test_long_sections_split_with_overlap_and_lose_nothing():
    lines = [Line(1, f"word{n} " + "filler " * 19) for n in range(60)]  # 20 words each
    parts = split_by_size(lines, count_words)
    assert all(sum(count_words(line.text) for line in part) <= MAX_TOKENS for part in parts)
    assert {line for part in parts for line in part} == set(lines)
    assert parts[0][-3:] == parts[1][:3]  # 3 lines x 20 words = 60


def test_wrapped_lines_are_joined():
    assert join_lines([Line(1, "the Sub-"), Line(1, "Divisional Committee")]) == (
        "the Sub-Divisional Committee"
    )


def test_changed_or_missing_file_stops_ingestion(tmp_path):
    source = load_sources()[0]
    with pytest.raises(IngestionError, match="missing"):
        read_source(source, tmp_path)
    (tmp_path / source.file).write_bytes(b"different")
    with pytest.raises(IngestionError, match="has changed"):
        read_source(source, tmp_path)


def test_scanned_page_stops_ingestion(tmp_path):
    path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    source = replace(
        load_sources()[0], file="scan.pdf", sha256=digest, first_page=1, last_page=1
    )
    with pytest.raises(IngestionError, match="scanned"):
        read_source(source, tmp_path)


def test_website_serves_the_same_pdfs_we_ingested():
    website_dir = DOCS_DIR.parents[2] / "frontend" / "public" / "documents"
    for source in load_sources():
        served = hashlib.sha256((website_dir / source.file).read_bytes()).hexdigest()
        assert served == source.sha256


def test_every_checklist_rule_is_really_in_the_documents(documents):
    chunks = {"Forest Rights Act, 2006": documents["act"]}
    for check in CHECKS:
        source = check.source
        assert any(
            chunk.section.split(":")[0] == source.section
            and chunk.page <= source.page <= chunk.page_end
            and source.phrase in chunk.content
            for chunk in chunks.get(source.document, documents["rules"])
        ), check.key
