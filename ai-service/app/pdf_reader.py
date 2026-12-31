"""Reads PDFs into clean lines, remembering the page of every line."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

MIN_CHARS_PER_PAGE = 20

# Printed on every page; not part of the law.
PAGE_FURNITURE = {
    "IndiaCode",
    "Annexures",
    "Comprehensive Tribal Rules",
    "Forest Rights Act, 2006: Guidelines",
    "Forest Rights Act, 2006: Act, Rules and Guidelines",
}

# Examples: "10 Substituted by Rule 5(ii) of the ..." and "2. 31st December, 2007, vide ..."
FOOTNOTE_START = re.compile(
    r"^(\d{1,2})\.? (?:Substituted|Inserted|Note\b|The words?\b|\d{1,2}(?:st|nd|rd|th) \w+, \d{4}, vide)"
)


class IngestionError(Exception):
    """The documents cannot be used safely, so ingestion must stop."""


@dataclass(frozen=True)
class Line:
    page: int  # page number in the PDF file, starting at 1
    text: str


@dataclass(frozen=True)
class Source:
    document: str
    file: str
    sha256: str
    url: str
    publisher: str
    first_page: int
    last_page: int
    style: str


def read_source(source: Source, docs_dir: Path) -> list[Line]:
    """Return the clean lines of one document."""
    path = docs_dir / source.file
    if not path.exists():
        raise IngestionError(f"{source.file} is missing from {docs_dir}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != source.sha256:
        raise IngestionError(
            f"{source.file} has changed. Check its page numbers, then update sources.json."
        )
    reader = PdfReader(path)
    lines: list[Line] = []
    for page in range(source.first_page, source.last_page + 1):
        text = reader.pages[page - 1].extract_text() or ""
        if len(text.strip()) < MIN_CHARS_PER_PAGE:
            raise IngestionError(
                f"{source.file} page {page} has no text. It may be scanned and need OCR."
            )
        lines += [Line(page, line) for line in clean_page(text)]
    return lines


def clean_page(text: str) -> list[str]:
    """Remove page numbers, running headers and footnotes from one page."""
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    lines = [
        line for line in lines
        if line and line not in PAGE_FURNITURE and not re.fullmatch(r"\d{1,3}|_+", line)
    ]
    body, footnote_numbers = _drop_footnotes(lines)
    return [_tidy(line, footnote_numbers) for line in body]


def _drop_footnotes(lines: list[str]) -> tuple[list[str], list[str]]:
    """Cut the page at its first footnote.

    This matters for correctness: the footnotes of the Rules repeat the OLD
    2007 wording that the 2012 amendment replaced.
    """
    for index, line in enumerate(lines):
        if FOOTNOTE_START.match(line):
            matches = [FOOTNOTE_START.match(later) for later in lines[index:]]
            return lines[:index], [match[1] for match in matches if match]
    return lines, []


def _tidy(line: str, footnote_numbers: list[str]) -> str:
    for number in footnote_numbers:
        # Footnote markers stick to the word before them: "present and voting.10"
        line = re.sub(rf"(?<=[^\s\d(]){number}(?=$|[\s.])", "", line)
        line = re.sub(rf"\b(20\d\d){number}(?=\.)", r"\1", line)  # "Rules, 20072."
    line = re.sub(r"\s?\d?\*{3}", "", line)  # "1***" marks omitted words
    return line.replace("(f )", "(f)").replace("(**)", "").strip()
