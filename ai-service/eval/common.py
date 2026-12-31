"""Small helpers shared by the evaluation scripts."""

import json
from pathlib import Path

from app.retrieval import SearchResult

EVAL_DIR = Path(__file__).parent
RESULTS_DIR = EVAL_DIR / "results"


def load_questions() -> list[dict]:
    return json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))


def load_results(label: str) -> list[dict]:
    path = RESULTS_DIR / f"{label}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save_results(label: str, results: list[dict]) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    text = json.dumps(results, indent=2, ensure_ascii=False)
    (RESULTS_DIR / f"{label}.json").write_text(text, encoding="utf-8")


def is_expected(chunk: SearchResult, source: dict) -> bool:
    return (
        chunk.document == source["document"]
        and chunk.section.split(":")[0] == source["section"]
        and chunk.page <= source["page"] <= chunk.page_end
    )


def rank_of_source(chunks: list[SearchResult], sources: list[dict]) -> int | None:
    """Position of the first correct chunk, or None if it was not retrieved."""
    for rank, chunk in enumerate(chunks, start=1):
        if any(is_expected(chunk, source) for source in sources):
            return rank
    return None
