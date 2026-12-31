"""Vector search against hybrid search. Uses no LLM, so it is free to repeat.

Run from ai-service: python -m eval.compare_retrieval
"""

from app.config import get_settings
from app.db import create_pool
from app.retrieval import search
from eval.common import load_questions, rank_of_source

MODES = ("vector", "hybrid")


def main() -> None:
    questions = [item for item in load_questions() if item["expected_sources"]]
    ranks: dict[str, list[int | None]] = {mode: [] for mode in MODES}
    print("vector  hybrid  question")
    with create_pool(get_settings().database_url.get_secret_value()) as pool:
        for item in questions:
            for mode in MODES:
                chunks = search(pool, item["question"], mode)
                ranks[mode].append(rank_of_source(chunks, item["expected_sources"]))
            vector, hybrid = (str(ranks[mode][-1] or "miss") for mode in MODES)
            print(f"{vector:<8}{hybrid:<8}{item['id']}. {item['question']}")

    print("\n| Search | Correct source in top 5 | Ranked first | MRR |\n|---|---|---|---|")
    for mode in MODES:
        found = [rank for rank in ranks[mode] if rank]
        total = len(questions)
        mrr = sum(1 / rank for rank in found) / total
        print(f"| {mode} | {len(found)}/{total} | {found.count(1)}/{total} | {mrr:.2f} |")


if __name__ == "__main__":
    main()
