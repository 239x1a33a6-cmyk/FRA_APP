"""Finds the chunks that best match a question. No LLM is used here."""

from dataclasses import dataclass
from typing import Literal

from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from app.embeddings import embed_query

TOP_K = 5
CANDIDATES = 20  # how many results each search passes on to the fusion step
RRF_K = 60  # the usual constant; it stops rank 1 from dominating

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
        rankings = [
            [row[0] for row in conn.execute(VECTOR_SEARCH, {"vector": vector, "limit": CANDIDATES})]
        ]
        if mode == "hybrid":
            rows = conn.execute(KEYWORD_SEARCH, {"question": question, "limit": CANDIDATES})
            rankings.append([row[0] for row in rows])

        best_ids = fuse_rankings(rankings)[:top_k]
        with conn.cursor(row_factory=class_row(SearchResult)) as cursor:
            chunks = {chunk.id: chunk for chunk in cursor.execute(LOAD_CHUNKS, [best_ids])}
    return [chunks[chunk_id] for chunk_id in best_ids if chunk_id in chunks]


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
