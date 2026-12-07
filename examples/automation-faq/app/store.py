"""The FAQ and its vector store: every question of every entry embedded once, searched by cosine similarity."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .embeddings import Embedder

DEFAULT_FAQ = Path(__file__).parent / "data" / "faq.json"


@dataclass(frozen=True)
class Entry:
    """One answer and the ways people ask for it. `sms` is a short answer for SMS, where Cyrillic costs a segment
    per 70 characters."""

    id: str
    questions: list[str]
    answer: str
    sms: str | None = None
    tags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Hit:
    entry: Entry
    score: float
    """Cosine similarity of the query and the closest question, -1 to 1."""
    question: str
    """The question of the entry that matched best."""


def load_faq(path: Path = DEFAULT_FAQ) -> list[Entry]:
    """The entries of a JSON file: a list of {id, questions, answer, sms?, tags?}."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [
        Entry(
            id=str(row["id"]),
            questions=[str(q) for q in row["questions"]],
            answer=str(row["answer"]),
            sms=str(row["sms"]) if row.get("sms") else None,
            tags=[str(t) for t in row.get("tags", [])],
        )
        for row in rows
    ]


class VectorStore:
    """In memory: a few hundred entries search in microseconds. For thousands, use a vector database."""

    def __init__(self, entries: list[Entry], embedder: Embedder) -> None:
        self.entries = entries
        self.embedder = embedder
        self._rows: list[tuple[Entry, str]] = [(entry, q) for entry in entries for q in entry.questions]
        self._vectors = embedder.embed([q for _, q in self._rows])

    def search(self, query: str, k: int = 3) -> list[Hit]:
        """The `k` best entries for the query, best first; each entry once, with its closest question."""
        [vector] = self.embedder.embed([query])
        best: dict[str, Hit] = {}
        for (entry, question), row in zip(self._rows, self._vectors, strict=True):
            score = sum(a * b for a, b in zip(vector, row, strict=True))
            if entry.id not in best or score > best[entry.id].score:
                best[entry.id] = Hit(entry, score, question)
        return sorted(best.values(), key=lambda hit: hit.score, reverse=True)[:k]
