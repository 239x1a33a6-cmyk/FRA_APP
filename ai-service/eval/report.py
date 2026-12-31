"""Print the results as a table: python -m eval.report baseline improved"""

import statistics
import sys

from eval.common import load_questions, load_results

# Groq's paid prices for gpt-oss-120b in USD per million tokens (31 Dec 2026).
# On the free plan the real cost is zero.
INPUT_PRICE, OUTPUT_PRICE = 0.33, 0.71


def cost(result: dict) -> float:
    tokens = result["input_tokens"] * INPUT_PRICE + result["output_tokens"] * OUTPUT_PRICE
    return tokens / 1_000_000


def summarize(label: str) -> dict[str, str]:
    behavior = {item["id"]: item["expected_behavior"] for item in load_questions()}
    results = load_results(label)
    if not results:
        sys.exit(f"No results saved for '{label}'")
    must_refuse = [r for r in results if behavior[r["id"]] == "refuse"]
    must_answer = [r for r in results if behavior[r["id"]] == "answer"]
    marked = [r for r in results if r["correct"] is not None]
    correct = sum(r["correct"] for r in marked)
    return {
        "Questions run": str(len(results)),
        "Refused when it should": f"{sum(not r['found'] for r in must_refuse)}/{len(must_refuse)}",
        "Refused when it should not": f"{sum(not r['found'] for r in must_answer)}/{len(must_answer)}",
        "Blocked by citation check": str(sum(r["blocked"] for r in results)),
        "Answers marked correct by a person": (
            f"{correct}/{len(marked)} ({len(results) - len(marked)} not marked yet)"
        ),
        "Average time": f"{statistics.mean(r['seconds'] for r in results):.2f}s",
        "Average cost at paid prices": f"${statistics.mean(cost(r) for r in results):.5f}",
    }


def main() -> None:
    labels = sys.argv[1:]
    if not labels:
        sys.exit("Usage: python -m eval.report <label> [<label> ...]")
    summaries = [summarize(label) for label in labels]
    print(f"| Measure | {' | '.join(labels)} |\n|{'---|' * (len(labels) + 1)}")
    for name in summaries[0]:
        print(f"| {name} | {' | '.join(summary[name] for summary in summaries)} |")


if __name__ == "__main__":
    main()
