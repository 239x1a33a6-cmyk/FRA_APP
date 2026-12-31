"""Mark each answer yourself: python -m eval.mark --label improved

Compare the answer with the PDF page, then press y (correct), n (wrong),
s (skip) or q (quit). Your marks are saved after every answer.
"""

import argparse

from eval.common import load_questions, load_results, save_results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    label = parser.parse_args().label
    questions = {item["id"]: item for item in load_questions()}
    results = load_results(label)

    for result in results:
        if result["correct"] is not None:
            continue
        item = questions[result["id"]]
        pages = [f"{s['document']}, page {s['page']}" for s in item["expected_sources"]]
        print(f"\n{'=' * 70}\n{item['id']}. {item['question']}")
        print(f"EXPECTED: {item['expected_answer']}\nCHECK:    {pages or 'nothing to find'}")
        print(f"ANSWER:   {result['answer']}\nCITED:    {result['citations']}")
        choice = input("Correct? [y/n/s/q] ").strip().lower()
        if choice == "q":
            break
        if choice in ("y", "n"):
            result["correct"] = choice == "y"
            save_results(label, results)


if __name__ == "__main__":
    main()
