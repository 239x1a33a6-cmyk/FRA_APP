"""The list of official documents, read from data/sources.json."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DOCS_DIR = DATA_DIR / "docs"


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


@lru_cache
def load_sources() -> tuple[Source, ...]:
    entries = json.loads((DATA_DIR / "sources.json").read_text(encoding="utf-8"))
    return tuple(Source(**entry) for entry in entries)


def page_url(document: str, page: int) -> str:
    """Link that opens the official PDF at the cited page."""
    url = next(source.url for source in load_sources() if source.document == document)
    return f"{url}#page={page}"
