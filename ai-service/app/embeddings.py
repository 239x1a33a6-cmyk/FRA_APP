"""Turns text into vectors with a small model that runs on our own server."""

from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 16  # small batches keep memory use low


@lru_cache
def _model() -> TextEmbedding:
    """Load the model once. The first call downloads it (about 70 MB)."""
    return TextEmbedding(MODEL_NAME)


def count_tokens(text: str) -> int:
    return _model().token_count(text)


def embed_passages(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in _model().passage_embed(texts, batch_size=BATCH_SIZE)]


def embed_query(text: str) -> list[float]:
    return next(iter(_model().query_embed(text))).tolist()
