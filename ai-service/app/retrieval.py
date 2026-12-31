"""Finds the chunks that best match a question. No LLM is used here."""

import re
from dataclasses import dataclass
from typing import Literal

from psycopg import Connection
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from app.checklist import RuleSource
from app.embeddings import embed_query

TOP_K = 5
CANDIDATES = 20  # how many results each search passes on to the fusion step
RRF_K = 60  # the usual constant; it stops rank 1 from dominating
MAX_REFERENCED = 2  # places kept for a provision named in the question

SearchMode = Literal["hybrid", "vector"]


@dataclass(frozen=True)
class SearchResult:
    id: int
    document: str
    page: int
    page_end: int
    section: str
    content: str


# <=> is cosine distance: smaller means closer in meaning.
VECTOR_SEARCH = """
    SELECT id FROM public.chunks
    ORDER BY embedding <=> %(vector)s::extensions.vector, id
    LIMIT %(limit)s
"""

# plainto_tsquery needs EVERY word to match, which is too strict for a full
# question. Changing & (and) to | (or) lets ts_rank reward the best matches.
KEYWORD_SEARCH = """
    WITH q AS (
        SELECT replace(plainto_tsquery('english', %(question)s)::text, '&', '|')::tsquery AS query
    )
    SELECT id FROM public.chunks, q
    WHERE search_vector @@ q.query
    ORDER BY ts_rank(search_vector, q.query) DESC, id
    LIMIT %(limit)s
"""

# For questions that name a provision, such as "section 3(1)(m)".
REFERENCE = re.compile(r"\b(section|rule)\s+(\d{1,2}[a-z]?)((?:\([0-9a-z]{1,3}\))*)", re.IGNORECASE)
REFERENCE_SEARCH = """
    SELECT id FROM public.chunks
    WHERE starts_with(section, %(heading)s)
    ORDER BY strpos(content, %(clause)s) = 0, id   -- chunks with the clause come first
    LIMIT %(limit)s
"""

LOAD_CHUNKS = """
    SELECT id, document, page, page_end, section, content
    FROM public.chunks WHERE id = ANY(%s)
"""


def search(
    pool: ConnectionPool, question: str, mode: SearchMode = "hybrid", top_k: int = TOP_K
) -> list[SearchResult]:
    """Return the best chunks for a question, best first."""
    vector = str(embed_query(question))  # done before borrowing a connection
    with pool.connection() as conn:
        rankings = [_ids(conn, VECTOR_SEARCH, vector=vector, limit=CANDIDATES)]
        referenced: list[int] = []
        if mode == "hybrid":
            rankings.append(_ids(conn, KEYWORD_SEARCH, question=question, limit=CANDIDATES))
            referenced = find_referenced(conn, question)

        # dict.fromkeys removes repeats but keeps the order.
        best_ids = list(dict.fromkeys(referenced + fuse_rankings(rankings)))[:top_k]
        with conn.cursor(row_factory=class_row(SearchResult)) as cursor:
            chunks = {chunk.id: chunk for chunk in cursor.execute(LOAD_CHUNKS, [best_ids])}
    return [chunks[chunk_id] for chunk_id in best_ids if chunk_id in chunks]


def _ids(conn: Connection, sql: str, **params: object) -> list[int]:
    return [row[0] for row in conn.execute(sql, params)]


def find_referenced(conn: Connection, question: str) -> list[int]:
    """If the question names a section or rule, look it up directly."""
    reference = parse_reference(question)
    if not reference:
        return []
    heading, clause = reference
    return _ids(conn, REFERENCE_SEARCH, heading=heading, clause=clause, limit=MAX_REFERENCED)


def parse_reference(question: str) -> tuple[str, str] | None:
    """'section 3(1)(m)' becomes ('Section 3:', '(m)')."""
    match = REFERENCE.search(question)
    if not match:
        return None
    word, number, clauses = match.groups()
    last_clause = clauses[clauses.rfind("("):] if clauses else ""
    return f"{word.capitalize()} {number.upper()}:", last_clause.lower()


def fuse_rankings(rankings: list[list[int]]) -> list[int]:
    """Reciprocal rank fusion: every list gives an id 1 / (RRF_K + rank) points.

    Vector distances and keyword scores use different scales, so they cannot
    be added together. Rank positions can.
    """
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))


def find_rule_chunk(pool: ConnectionPool, source: RuleSource) -> SearchResult:
    """Load the chunk that contains a checklist rule."""
    sql = """
        SELECT id, document, page, page_end, section, content FROM public.chunks
        WHERE document = %s AND split_part(section, ':', 1) = %s
          AND %s BETWEEN page AND page_end AND strpos(content, %s) > 0
        ORDER BY id LIMIT 1
    """
    params = [source.document, source.section, source.page, source.phrase]
    with pool.connection() as conn, conn.cursor(row_factory=class_row(SearchResult)) as cursor:
        chunk = cursor.execute(sql, params).fetchone()
    if chunk is None:
        raise LookupError(f"Checklist rule not found in the documents: {source}")
    return chunk
