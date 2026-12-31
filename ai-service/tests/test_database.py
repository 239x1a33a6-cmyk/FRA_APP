"""Runs the real SQL. Needs a throwaway pgvector database in TEST_DATABASE_URL."""

import os

import psycopg
import pytest

from app import retrieval
from app.chunking import Chunk
from app.db import chunks_table_exists, create_pool
from scripts import ingest
from scripts.setup_db import run_sql_files

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")

INSERT = """
    INSERT INTO chunks (document, page, page_end, section, content, embedding, content_hash)
    VALUES ('test.pdf', 1, 1, 'Rule 1', 'A sample about boats', %s::vector, 'test-hash')
"""


@pytest.fixture
def pool():
    run_sql_files(URL)
    run_sql_files(URL)  # the second run proves the SQL is safe to repeat
    with create_pool(URL) as test_pool:
        yield test_pool


def test_table_is_created(pool):
    assert chunks_table_exists(pool)


def test_vector_search_text_search_and_duplicate_block(pool):
    vector = str([0.1] * 384)
    with pool.connection() as conn:
        conn.execute(INSERT, [vector])
        distance = conn.execute(
            "SELECT embedding <=> %s::vector FROM chunks WHERE content_hash = 'test-hash'",
            [vector],
        ).fetchone()[0]
        assert distance == pytest.approx(0, abs=1e-6)

        matches = conn.execute(
            "SELECT count(*) FROM chunks WHERE content_hash = 'test-hash' "
            "AND search_vector @@ websearch_to_tsquery('english', 'boat')"
        ).fetchone()[0]
        assert matches == 1

        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(INSERT, [vector])
        conn.rollback()  # leaves no test data behind


def test_row_level_security_is_on(pool):
    with pool.connection() as conn:
        enabled = conn.execute(
            "SELECT relrowsecurity FROM pg_class WHERE oid = 'public.chunks'::regclass"
        ).fetchone()[0]
    assert enabled


def test_ingesting_twice_adds_nothing_and_changes_replace_old_text(pool, monkeypatch):
    monkeypatch.setattr(ingest, "embed_passages", lambda texts: [[0.1] * 384 for _ in texts])
    first = Chunk(1, 1, "Rule 1", "first version")
    second = Chunk(1, 1, "Rule 1", "second version")
    with pool.connection() as conn:
        assert ingest.save_document(conn, "test-doc", [first]) == (1, 0)
        assert ingest.save_document(conn, "test-doc", [first]) == (0, 0)
        assert ingest.save_document(conn, "test-doc", [second]) == (1, 1)
        conn.rollback()


def test_hybrid_search_finds_exact_words_that_vector_search_misses(pool, monkeypatch):
    near, far = [1.0] + [0.0] * 383, [0.0, 1.0] + [0.0] * 382
    vectors = {"boats": near, "cattle": far}
    monkeypatch.setattr(
        ingest, "embed_passages", lambda texts: [vectors[text.split()[-1]] for text in texts]
    )
    monkeypatch.setattr(retrieval, "embed_query", lambda text: near)
    chunks = [Chunk(1, 1, "Rule 1", "about boats"), Chunk(2, 2, "Rule 2", "about cattle")]
    with pool.connection() as conn:
        conn.execute("DELETE FROM chunks")
        ingest.save_document(conn, "test-doc", chunks)
    try:
        by_vector = retrieval.search(pool, "who owns the cattle?", "vector")
        by_hybrid = retrieval.search(pool, "who owns the cattle?", "hybrid")
        assert [chunk.section for chunk in by_vector] == ["Rule 1", "Rule 2"]
        assert by_hybrid[0].section == "Rule 2"
        assert retrieval.search(pool, "?!' & | <->", "hybrid")  # odd input does not crash
    finally:
        with pool.connection() as conn:
            conn.execute("DELETE FROM chunks")
