"""Quick search check, no LLM. The full evaluation comes in Phase 5.

Run from ai-service: python -m eval.smoke_check
"""

import json
from pathlib import Path

from app.config import get_settings
from app.db import create_pool
from app.retrieval import SearchResult, search

QUESTIONS = Path(__file__).with_name("smoke_questions.json")
MODES = ("vector", "hybrid")


def rank_of_expected(results: list[SearchResult], expected: list[str]) -> int | None:
    """Position of the first chunk from an expected section, or None."""
    for rank, chunk in enumerate(results, start=1):
        if chunk.section.split(":")[0] in expected:
            return rank
    return None


def main() -> None:
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    ranks: dict[str, list[int | None]] = {mode: [] for mode in MODES}
    print("vector  hybrid  question")
    with create_pool(get_settings().database_url.get_secret_value()) as pool:
        for item in questions:
            for mode in MODES:
                results = search(pool, item["question"], mode)
                ranks[mode].append(rank_of_expected(results, item["expected"]))
            shown = [str(ranks[mode][-1] or "miss") for mode in MODES]
            print(f"{shown[0]:<8}{shown[1]:<8}{item['question']}")

    for mode in MODES:
        found = [rank for rank in ranks[mode] if rank]
        first = sum(rank == 1 for rank in found)
        print(f"{mode}: in top 5: {len(found)}/{len(questions)}, ranked first: {first}/{len(questions)}")


if __name__ == "__main__":
    main()
