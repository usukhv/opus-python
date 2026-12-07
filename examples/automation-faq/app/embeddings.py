"""Embedding providers: a local hashing embedder by default, or any OpenAI-compatible embeddings API."""

from __future__ import annotations

import hashlib
import math
import os
from collections.abc import Sequence
from typing import Any, Protocol

import httpx

from .text import normalize


class Embedder(Protocol):
    """Turns texts into vectors; the store compares them by cosine similarity."""

    @property
    def name(self) -> str: ...

    @property
    def dimensions(self) -> int: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


def unit(vector: list[float]) -> list[float]:
    """The vector scaled to length 1 (a zero vector stays zero)."""
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector] if norm else vector


# Question particles and other words every question has, normalized (у for ү): without them two questions that
# share only "болох уу?" do not look alike. Mongolian first, then English.
STOPWORDS = frozenset(
    normalize(
        "вэ бэ уу юу юм уу биз болох болно болж байгаа байна байдаг бол нь та би миний маань чи энэ тэр ямар хэд хэдэн "
        "a an the is are am do does can i you your we our my me to of for in on or and what how when where which it be"
    ).split()
)


class HashingEmbedder:
    """Local and deterministic, no service and no model: the character 3-grams of each word (with its boundaries)
    and the words of the normalized text, hashed into `dimensions` buckets with blake2b, then L2-normalized.

    It matches wording, not meaning: paraphrases that share words or word stems score high, and a typo costs only a
    few 3-grams. Good for a small FAQ in any script (Mongolian Cyrillic included); for meaning, plug in a model.
    """

    def __init__(self, dimensions: int = 512) -> None:
        self._dimensions = dimensions

    @property
    def name(self) -> str:
        return f"hashing-{self._dimensions}"

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _bucket(self, feature: str) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        # The lowest bit picks the sign, so collisions cancel out on average instead of piling up.
        return (value >> 1) % self._dimensions, 1.0 if value & 1 else -1.0

    def _features(self, text: str) -> list[str]:
        features: list[str] = []
        words = [word for word in normalize(text).split() if word not in STOPWORDS]
        for word in words:
            features.append(f"w:{word}")
            padded = f"<{word}>"
            features.extend(f"c:{padded[i : i + 3]}" for i in range(len(padded) - 2))
        return features

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self._dimensions
            for feature in self._features(text):
                index, sign = self._bucket(feature)
                vector[index] += sign
            vectors.append(unit(vector))
        return vectors


class OpenAICompatibleEmbedder:
    """Any OpenAI-compatible embeddings API (OpenAI, Gemini's OpenAI endpoint, Ollama, vLLM, ...), with httpx."""

    def __init__(self, *, base_url: str, api_key: str, model: str, http_client: httpx.Client | None = None) -> None:
        self._url = base_url.rstrip("/") + "/embeddings"
        self._api_key = api_key
        self._model = model
        self._http = http_client or httpx.Client(timeout=60)
        self._dimensions = 0

    @property
    def name(self) -> str:
        return f"openai-compatible:{self._model}"

    @property
    def dimensions(self) -> int:
        """Known after the first call."""
        return self._dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        response = self._http.post(
            self._url,
            json={"model": self._model, "input": list(texts)},
            headers={"authorization": f"Bearer {self._api_key}"},
        )
        response.raise_for_status()
        body: dict[str, Any] = response.json()
        rows = sorted(body["data"], key=lambda row: int(row["index"]))
        vectors = [unit([float(x) for x in row["embedding"]]) for row in rows]
        if vectors:
            self._dimensions = len(vectors[0])
        return vectors


def embedder_from_env() -> Embedder:
    """`EMBEDDING_PROVIDER=hashing` (the default, local) or `openai` (EMBEDDING_BASE_URL, EMBEDDING_API_KEY,
    EMBEDDING_MODEL). Fails at once when the provider is unknown or its settings are missing."""
    provider = os.environ.get("EMBEDDING_PROVIDER", "hashing")
    if provider == "hashing":
        return HashingEmbedder()
    if provider == "openai":
        missing = [name for name in ("EMBEDDING_API_KEY", "EMBEDDING_MODEL") if not os.environ.get(name)]
        if missing:
            raise RuntimeError(f"{', '.join(missing)} not set; see README.md")
        return OpenAICompatibleEmbedder(
            base_url=os.environ.get("EMBEDDING_BASE_URL", "https://api.openai.com/v1"),
            api_key=os.environ["EMBEDDING_API_KEY"],
            model=os.environ["EMBEDDING_MODEL"],
        )
    raise RuntimeError(f"EMBEDDING_PROVIDER={provider!r} is not hashing or openai; see README.md")
