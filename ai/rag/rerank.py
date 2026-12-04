"""
ai/rag/rerank.py
----------------
Lightweight telemetry reranking.

The previous implementation loaded a SentenceTransformers CrossEncoder. That
model is no longer part of the stack, so this module scores evidence using
query-token overlap, tag matches, problem metadata, and verdict signals. It
keeps the same public function signatures for existing callers.
"""

import os
import re
import time
from functools import lru_cache
from typing import List, Optional

from .schemas import RetrievedChunk


# --- Configuration -------------------------------------------------------------
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "telemetry-lexical-v1")
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "8"))
RERANK_BATCH_SIZE = int(os.getenv("RERANK_BATCH_SIZE", "32"))

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "how", "in", "is", "it", "its", "of", "on", "or", "that", "the",
    "their", "this", "to", "was", "were", "what", "when", "where", "which",
    "with", "my", "me", "i", "you", "your", "fix", "bug", "issue", "code",
    "problem", "problems", "solve", "solving", "improvement", "plan",
}


class TelemetryReranker:
    """Small compatibility object for health/info callers."""

    model_name = RERANKER_MODEL
    max_length = 512
    device = "cpu"
    method = "telemetry_lexical"


_reranker = TelemetryReranker()


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-zA-Z0-9_+.]+", (text or "").lower())
    return [token for token in tokens if token not in _STOPWORDS and len(token) > 1]


def _lexical_score(query_tokens: set, chunk: RetrievedChunk) -> float:
    if not query_tokens:
        return 0.0

    content_tokens = set(_tokenize(chunk.content))
    tag_tokens = set(_tokenize(" ".join(chunk.tags or [])))
    problem_tokens = set(_tokenize(
        " ".join(filter(None, [chunk.problem_name, chunk.name]))
    ))

    matched = 0.0
    for token in query_tokens:
        if token in tag_tokens:
            matched += 2.5
        elif token in problem_tokens:
            matched += 1.6
        elif token in content_tokens:
            matched += 1.0
        else:
            # Simple prefix matching helps with e.g. "graph" vs "graphs".
            if any(token.startswith(candidate) or candidate.startswith(token)
                   for candidate in tag_tokens | problem_tokens):
                matched += 0.5

    max_score = len(query_tokens) * 2.5
    return min(1.0, matched / max_score) if max_score else 0.0


def get_reranker() -> TelemetryReranker:
    """Return the lightweight reranker singleton."""
    return _reranker


def rerank_chunks(
    query: str,
    chunks: List[RetrievedChunk],
    top_k: int = RERANK_TOP_K,
    batch_size: int = RERANK_BATCH_SIZE,
) -> List[RetrievedChunk]:
    """
    Rerank telemetry evidence with lexical relevance.

    ``batch_size`` is accepted for backward compatibility and is unused.
    """
    if not chunks:
        return []

    start = time.perf_counter()
    query_tokens = set(_tokenize(query))

    for chunk in chunks:
        lexical = _lexical_score(query_tokens, chunk)
        base = float(chunk.score)
        # The evidence builder already encodes verdict/rating/recency signals.
        # Query relevance refines that ordering without requiring a model.
        chunk.score = round((0.55 * base) + (0.45 * lexical), 6)
        chunk.metadata["rerank_score"] = lexical
        chunk.metadata["rerank_method"] = "telemetry_lexical"

    rerank_time = (time.perf_counter() - start) * 1000
    for chunk in chunks:
        chunk.metadata["rerank_time_ms"] = rerank_time

    chunks.sort(key=lambda chunk: (-chunk.score, chunk.id))
    if os.getenv("RERANK_DEBUG", "0") == "1":
        print(
            f"[rerank] Ranked {len(chunks)} telemetry evidence items "
            f"in {rerank_time:.1f}ms, returning top {top_k}"
        )
    return chunks[:top_k]


def rerank_for_generation(
    query: str,
    chunks: List[RetrievedChunk],
    top_k: int = RERANK_TOP_K,
) -> List[RetrievedChunk]:
    """Rerank evidence for generation using the same lightweight scorer."""
    return rerank_chunks(query, chunks, top_k=top_k)


@lru_cache(maxsize=1)
def get_reranker_info() -> dict:
    """Get reranker info without loading a model."""
    return {
        "model_name": RERANKER_MODEL,
        "max_length": _reranker.max_length,
        "device": _reranker.device,
        "method": _reranker.method,
    }


if __name__ == "__main__":
    import sys
    from .retrieve import retrieve_chunks

    if len(sys.argv) < 3:
        print("Usage: python -m ai.rag.rerank <handle> <query>")
        sys.exit(1)

    handle = sys.argv[1]
    query = sys.argv[2]

    response = retrieve_chunks(handle, query, top_k=20)
    print(f"Initial retrieval: {len(response.chunks)} evidence items")

    reranked = rerank_chunks(query, response.chunks, top_k=8)
    print(f"\nReranked top {len(reranked)}:")
    for i, chunk in enumerate(reranked):
        print(f"\n{i+1}. {chunk.id} ({chunk.chunk_type})")
        print(f"   score: {chunk.score:.4f}, lexical: {chunk.metadata.get('rerank_score', 0):.4f}")
        print(f"   {chunk.problem_name} ({chunk.problem_rating}) - {chunk.verdict}")
        print(f"   {chunk.content[:150]}...")
