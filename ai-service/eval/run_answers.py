"""Ask the live LLM every question and save the answers for marking.

Run from ai-service: python -m eval.run_answers --label baseline
It is safe to stop and restart: finished questions are skipped.
"""

import argparse
import time

from app.answering import answer_question
from app.config import get_settings
from app.db import create_pool
from eval.common import load_questions, load_results, save_results

PAUSE_SECONDS = 22  # keeps us under Groq's free limit of 8,000 tokens a minute


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    label = parser.parse_args().label

    results = load_results(label)
    done = {result["id"] for result in results}
    settings = get_settings()
    with create_pool(settings.database_url.get_secret_value()) as pool:
        for item in load_questions():
            if item["id"] in done:
                continue
            start = time.perf_counter()
            answer = answer_question(pool, item["question"])
            seconds = round(time.perf_counter() - start, 2)
            results.append({
                "id": item["id"],
                "question": item["question"],
                "model": settings.llm_model,
                "answer": answer.answer,
                "found": answer.found,
                "blocked": answer.blocked,
                "citations": [
                    f"{c.document}, page {c.page}, {c.section.split(':')[0]}"
                    for c in answer.citations
                ],
                "seconds": seconds,
                "input_tokens": answer.input_tokens,
                "output_tokens": answer.output_tokens,
                "correct": None,  # filled in by a person, using eval.mark
            })
            save_results(label, results)
            print(f"{item['id']}. found={answer.found} {seconds}s", flush=True)
            time.sleep(PAUSE_SECONDS)


if __name__ == "__main__":
    main()
