"""Splits a document into chunks: first by section or rule, then by size."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from app.pdf_reader import Line

MAX_TOKENS = 400
OVERLAP_TOKENS = 60
MIN_SECTION_WORDS = 8  # skips a title that has no text of its own
HEADING_LOOKAHEAD = 3  # a heading can wrap over this many lines

# "4. Functions of the Gram Sabha.-" and "12 A. Process of recognition of rights.-"
NUMBERED_HEADING = re.compile(r"^(\d{1,2}) ?([A-Z]?)\. ([A-Z](?:[^.—]|etc\.){2,200}?)\s?\.\s?[-—–]")
FORM_HEADING = re.compile(r"^FORM – ([A-C])\b")
ANNEXURE_HEADING = re.compile(r"^Annexure ([IVX]+)$")
GUIDELINE_HEADING = re.compile(r"^(i|ii|iii|iv|v|vi)\. ([A-Z][^:]{2,100}):")

# A line that starts a new clause, which is a natural place to split.
CLAUSE_START = re.compile(r"^(\(\w{1,4}\)|[a-z]\.|[a-z]\)|\d{1,2}\.|Provided|Explanation)")

CountTokens = Callable[[str], int]


@dataclass(frozen=True)
class Chunk:
    page: int
    page_end: int
    section: str
    content: str


def chunk_lines(lines: list[Line], style: str, count_tokens: CountTokens) -> list[Chunk]:
    chunks = []
    for section, section_lines in split_into_sections(lines, style):
        for part in split_by_size(section_lines, count_tokens):
            chunks.append(Chunk(part[0].page, part[-1].page, section, join_lines(part)))
    return chunks


def split_into_sections(lines: list[Line], style: str) -> list[tuple[str, list[Line]]]:
    """Start a new group of lines at every heading."""
    sections: list[tuple[str, list[Line]]] = [("Introduction", [])]
    for index, line in enumerate(lines):
        upcoming = " ".join(item.text for item in lines[index : index + HEADING_LOOKAHEAD])
        heading = find_heading(upcoming, line.text, style)
        if heading:
            sections.append((heading, []))
        sections[-1][1].append(line)
    return [(name, group) for name, group in sections if _word_count(group) >= MIN_SECTION_WORDS]


def _word_count(lines: list[Line]) -> int:
    return sum(len(line.text.split()) for line in lines)


def find_heading(upcoming: str, line: str, style: str) -> str | None:
    if style == "guidelines":
        match = GUIDELINE_HEADING.match(upcoming)
        return f"Guideline {match[1]}: {match[2]}" if match else None

    match = NUMBERED_HEADING.match(upcoming)
    if match:
        word = "Section" if style == "act" else "Rule"
        return f"{word} {match[1]}{match[2]}: {match[3].strip()}"
    if style == "rules":
        if match := FORM_HEADING.match(line):
            return f"Annexure I, Form {match[1]}"
        if match := ANNEXURE_HEADING.match(line):
            return f"Annexure {match[1]}"
    return None


def split_by_size(lines: list[Line], count_tokens: CountTokens) -> list[list[Line]]:
    """Split a long section into overlapping parts of at most MAX_TOKENS."""
    sizes = [count_tokens(line.text) for line in lines]
    parts, start = [], 0
    while start < len(lines):
        end = _last_line_that_fits(sizes, start)
        if end < len(lines):
            end = _nearest_clause_start(lines, start, end)
        parts.append(lines[start:end])
        if end == len(lines):
            break
        start = max(_overlap_start(sizes, end), start + 1)
    return parts


def _last_line_that_fits(sizes: list[int], start: int) -> int:
    total, end = 0, start
    while end < len(sizes) and (end == start or total + sizes[end] <= MAX_TOKENS):
        total += sizes[end]
        end += 1
    return end


def _nearest_clause_start(lines: list[Line], start: int, end: int) -> int:
    """Move the split back to a clause start, but keep at least half the part."""
    for index in range(end, start + (end - start) // 2, -1):
        if CLAUSE_START.match(lines[index].text):
            return index
    return end


def _overlap_start(sizes: list[int], end: int) -> int:
    """Walk back from the split until OVERLAP_TOKENS are used."""
    total, start = 0, end
    while start > 0 and total + sizes[start - 1] <= OVERLAP_TOKENS:
        start -= 1
        total += sizes[start]
    return start


def join_lines(lines: list[Line]) -> str:
    """Undo PDF line wrapping, but keep each clause on its own line."""
    text = lines[0].text
    for line in lines[1:]:
        if CLAUSE_START.match(line.text):
            text += "\n" + line.text
        elif text.endswith("-") and line.text[:1].isalpha():
            text += line.text  # "Sub-" + "Divisional"
        else:
            text += " " + line.text
    return text
