"""Try a full answer by hand: python -m scripts.ask "What is the quorum?" """

import sys
import time

from app.answering import answer_question
from app.config import get_settings
from app.db import create_pool
from app.llm import LLMError


def main() -> None:
    with create_pool(get_settings().database_url.get_secret_value()) as pool:
        for question in sys.argv[1:]:
            start = time.perf_counter()
            result = answer_question(pool, question)
            seconds = time.perf_counter() - start
            print(f"\nQ: {question}\nA: {result.answer}")
            for source in result.citations:
                print(f"   - {source.document}, page {source.page}, {source.section}")
            print(
                f"   [found={result.found} blocked={result.blocked} {seconds:.1f}s "
                f"{result.input_tokens} in, {result.output_tokens} out]"
            )


if __name__ == "__main__":
    try:
        main()
    except LLMError as error:
        sys.exit(f"The AI model failed: {error}")
