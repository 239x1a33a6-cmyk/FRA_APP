"""Load the official PDFs into the database.

Run from ai-service: python -m scripts.ingest
Add --dry-run to print the chunks without touching the database.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import psycopg

from app.chunking import Chunk, chunk_lines
from app.config import get_settings
from app.embeddings import MODEL_NAME, count_tokens, embed_passages
from app.pdf_reader import IngestionError, Source, read_source

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

INSERT = """
    INSERT INTO public.chunks
        (document, page, page_end, section, content, embedding, content_hash)
    VALUES (%s, %s, %s, %s, %s, %s::extensions.vector, %s)
    ON CONFLICT (content_hash) DO NOTHING
"""


def load_sources() -> list[Source]:
    entries = json.loads((DATA_DIR / "sources.json").read_text(encoding="utf-8"))
    return [Source(**entry) for entry in entries]


def hash_chunk(document: str, chunk: Chunk) -> str:
    """Same chunk, same hash. The model name is included, so changing the
    embedding model re-embeds everything."""
    fields = [MODEL_NAME, document, chunk.page, chunk.page_end, chunk.section, chunk.content]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def text_to_embed(document: str, chunk: Chunk) -> str:
    """Add the titles, so a chunk from the middle of a rule keeps its context."""
    return f"{document}\n{chunk.section}\n{chunk.content}"


def save_document(conn: psycopg.Connection, document: str, chunks: list[Chunk]) -> tuple[int, int]:
    """Make the database match these chunks. Returns (added, removed)."""
    by_hash = {hash_chunk(document, chunk): chunk for chunk in chunks}
    rows = conn.execute("SELECT content_hash FROM public.chunks WHERE document = %s", [document])
    stored = {row[0] for row in rows}

    new = {key: chunk for key, chunk in by_hash.items() if key not in stored}
    vectors = embed_passages([text_to_embed(document, chunk) for chunk in new.values()])
    for (key, chunk), vector in zip(new.items(), vectors, strict=True):
        conn.execute(
            INSERT,
            [document, chunk.page, chunk.page_end, chunk.section, chunk.content, str(vector), key],
        )

    outdated = list(stored - by_hash.keys())
    conn.execute("DELETE FROM public.chunks WHERE content_hash = ANY(%s)", [outdated])
    return len(new), len(outdated)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    dry_run = parser.parse_args().dry_run

    # Read and check every PDF before changing anything in the database.
    documents = {
        source.document: chunk_lines(
            read_source(source, DATA_DIR / "docs"), source.style, count_tokens
        )
        for source in load_sources()
    }
    if dry_run:
        for document, chunks in documents.items():
            for chunk in chunks:
                print(f"\n=== {document} | p{chunk.page}-{chunk.page_end} | {chunk.section}")
                print(chunk.content)
        return

    # One transaction: either every document is updated, or none is.
    with psycopg.connect(get_settings().database_url.get_secret_value()) as conn:
        for document, chunks in documents.items():
            added, removed = save_document(conn, document, chunks)
            print(f"{document}: {len(chunks)} chunks ({added} added, {removed} removed)")


if __name__ == "__main__":
    try:
        main()
    except IngestionError as error:
        sys.exit(f"Ingestion stopped: {error}")
