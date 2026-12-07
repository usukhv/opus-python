"""Searches the FAQ offline and prints the best entries with their scores, to tune FAQ_THRESHOLD and FAQ_MARGIN.

    uv run python -m app.ask "Хүргэлт хэд хоног вэ?" "Do you deliver to Erdenet?"

Uses the embedder the environment names (EMBEDDING_PROVIDER, hashing by default) and FAQ_PATH when set.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .embeddings import embedder_from_env
from .store import DEFAULT_FAQ, VectorStore, load_faq


def main(queries: list[str]) -> None:
    store = VectorStore(load_faq(Path(os.environ.get("FAQ_PATH", str(DEFAULT_FAQ)))), embedder_from_env())
    for query in queries:
        print(query)
        for hit in store.search(query, k=3):
            print(f"  {hit.score:.3f}  {hit.entry.id:<22} {hit.question}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit('usage: python -m app.ask "question" ["question" ...]')
    main(sys.argv[1:])
