"""Semantic similarity scorer using embedding cosine similarity."""

from __future__ import annotations

import logging
import math
from typing import Any

from evalkit.results import ScorerResult
from evalkit.scorers.base import Scorer

logger = logging.getLogger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors without numpy."""
    if len(a) != len(b):
        raise ValueError(f"Vector length mismatch: {len(a)} vs {len(b)}")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class SimilarityScorer(Scorer):
    """Scores output by computing cosine similarity between embeddings.

    Supports two backends:
    - ``"openai"`` — uses the OpenAI embeddings API (requires ``openai`` package)
    - ``"local"`` — uses ``sentence-transformers`` for local embeddings

    Falls back to a simple word-overlap Jaccard similarity if neither backend
    is available.
    """

    name = "similarity"

    def __init__(
        self,
        backend: str = "auto",
        model: str = "text-embedding-3-small",
    ) -> None:
        self.backend = backend
        self.model = model
        self._embed_fn = None

    async def _get_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Get embeddings for a batch of texts."""
        if self._embed_fn is not None:
            return self._embed_fn(texts)

        # Try OpenAI first
        if self.backend in ("auto", "openai"):
            try:
                import openai

                client = openai.AsyncOpenAI()

                async def _openai_embed(texts: list[str]) -> list[list[float]]:
                    resp = await client.embeddings.create(input=texts, model=self.model)
                    return [item.embedding for item in resp.data]

                self._embed_fn = _openai_embed
                return await _openai_embed(texts)
            except ImportError:
                if self.backend == "openai":
                    raise
            except Exception as exc:
                if self.backend == "openai":
                    raise
                logger.debug("OpenAI embeddings unavailable, trying fallback: %s", exc)

        # Try sentence-transformers
        if self.backend in ("auto", "local"):
            try:
                from sentence_transformers import SentenceTransformer

                st_model = SentenceTransformer("all-MiniLM-L6-v2")

                def _local_embed(texts: list[str]) -> list[list[float]]:
                    embeddings = st_model.encode(texts)
                    return [emb.tolist() for emb in embeddings]

                self._embed_fn = _local_embed
                return _local_embed(texts)
            except ImportError:
                if self.backend == "local":
                    raise
            except Exception as exc:
                if self.backend == "local":
                    raise
                logger.debug("Local embeddings unavailable, using fallback: %s", exc)

        # Fallback: simple word-overlap embedding (bag of words)
        return self._bow_embeddings(texts)

    @staticmethod
    def _bow_embeddings(texts: list[str]) -> list[list[float]]:
        """Simple bag-of-words embedding as a fallback."""
        vocab: dict[str, int] = {}
        tokenized: list[set[str]] = []
        for text in texts:
            words = set(text.lower().split())
            tokenized.append(words)
            for word in words:
                if word not in vocab:
                    vocab[word] = len(vocab)

        embeddings: list[list[float]] = []
        for words in tokenized:
            vec = [0.0] * len(vocab)
            for word in words:
                vec[vocab[word]] = 1.0
            embeddings.append(vec)
        return embeddings

    async def score(
        self,
        output: str,
        expected: str | None,
        input: dict[str, Any],
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(
                score=0.0,
                reasoning="No expected value provided for similarity comparison",
                scorer_name=self.name,
            )

        embeddings = await self._get_embeddings([output.strip(), expected.strip()])
        sim = _cosine_similarity(embeddings[0], embeddings[1])
        # Clamp to [0, 1] — cosine similarity can be negative
        sim = max(0.0, min(1.0, sim))

        return ScorerResult(
            score=sim,
            reasoning=f"Cosine similarity: {sim:.4f}",
            scorer_name=self.name,
        )
