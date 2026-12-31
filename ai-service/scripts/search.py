"""Try the search by hand: python -m scripts.search "What is the quorum?" """

import argparse

from app.config import get_settings
from app.db import create_pool
from app.retrieval import search


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--mode", choices=["hybrid", "vector"], default="hybrid")
    args = parser.parse_args()

    with create_pool(get_settings().database_url.get_secret_value()) as pool:
        for rank, chunk in enumerate(search(pool, args.question, args.mode), start=1):
            print(f"{rank}. {chunk.document} | page {chunk.page} | {chunk.section}")
            print(f"   {chunk.content[:160]!r}\n")


if __name__ == "__main__":
    main()
