"""
ai/rag/rerank.py
----------------
Cross-encoder reranking for improved retrieval precision.
"""

import os
import time
from typing import List, Optional
from functools import lru_cache

from sentence_transformers import CrossEncoder
from ..rag.schemas import RetrievedChunk


# --- Configuration -------------------------------------------------------------
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "8"))
RERANK_BATCH_SIZE = int(os.getenv("RERANK_BATCH_SIZE", "32"))


# Global model cache
_reranker: Optional[CrossEncoder] = None


def get_reranker() -> CrossEncoder:
    """Get or load the cross-encoder reranker (singleton)."""
    global _reranker
    if _reranker is None:
        print(f"[rerank] Loading reranker: {RERANKER_MODEL}")
        _reranker = CrossEncoder(RERANKER_MODEL, device=os.getenv("EMBEDDING_DEVICE", "cpu"))
        print(f"[rerank] Reranker loaded")
    return _reranker


def rerank_chunks(
    query: str,
    chunks: List[RetrievedChunk],
    top_k: int = RERANK_TOP_K,
    batch_size: int = RERANK_BATCH_SIZE
) -> List[RetrievedChunk]:
    """
    Rerank retrieved chunks using cross-encoder.
    
    Args:
        query: Original search query
        chunks: List of RetrievedChunk from hybrid search
        top_k: Number of top results to return
        batch_size: Batch size for reranker
    
    Returns:
        Reranked list of chunks (top_k)
    """
    if not chunks:
        return []
    
    if len(chunks) <= top_k:
        return chunks
    
    reranker = get_reranker()
    
    # Prepare pairs for cross-encoder
    pairs = []
    for chunk in chunks:
        # Create passage text with context
        passage = chunk.content
        if chunk.name:
            passage = f"{chunk.name}\n{passage}"
        if chunk.problem_name:
            passage = f"Problem: {chunk.problem_name}\n{passage}"
        pairs.append([query, passage])
    
    # Score pairs
    start = time.perf_counter()
    scores = reranker.predict(pairs, batch_size=batch_size, show_progress_bar=False)
    rerank_time = (time.perf_counter() - start) * 1000
    
    # Combine scores with original
    for chunk, score in zip(chunks, scores):
        # Blend: 70% cross-encoder, 30% original hybrid score
        chunk.score = 0.7 * float(score) + 0.3 * chunk.score
        chunk.metadata["rerank_score"] = float(score)
        chunk.metadata["rerank_time_ms"] = rerank_time
    
    # Sort by blended score
    chunks.sort(key=lambda c: c.score, reverse=True)
    
    print(f"[rerank] Reranked {len(chunks)} chunks in {rerank_time:.1f}ms, returning top {top_k}")
    return chunks[:top_k]


def rerank_for_generation(
    query: str,
    chunks: List[RetrievedChunk],
    top_k: int = RERANK_TOP_K
) -> List[RetrievedChunk]:
    """
    Rerank specifically for generation task.
    Uses a more detailed passage construction.
    """
    if not chunks:
        return []
    
    reranker = get_reranker()
    
    # Build richer passages for generation context
    pairs = []
    for chunk in chunks:
        # Include metadata context
        context_parts = []
        if chunk.problem_name:
            context_parts.append(f"Problem: {chunk.problem_name}")
        if chunk.problem_rating:
            context_parts.append(f"Rating: {chunk.problem_rating}")
        if chunk.tags:
            context_parts.append("Tags: " + ", ".join(chunk.tags))
        if chunk.verdict:
            context_parts.append("Verdict: " + chunk.verdict)
        if chunk.failure_patterns:
            context_parts.append("Patterns: " + ", ".join(chunk.failure_patterns))
        
        context = " | ".join(context_parts)
        passage = f"{context}\n{chunk.content}"
        pairs.append([query, passage])
    
    scores = reranker.predict(pairs, batch_size=RERANK_BATCH_SIZE, show_progress_bar=False)
    
    for chunk, score in zip(chunks, scores):
        chunk.score = 0.7 * float(score) + 0.3 * chunk.score
        chunk.metadata["rerank_score"] = float(score)
    
    chunks.sort(key=lambda c: c.score, reverse=True)
    return chunks[:top_k]


@lru_cache(maxsize=1)
def get_reranker_info() -> dict:
    """Get reranker model info."""
    reranker = get_reranker()
    return {
        "model_name": RERANKER_MODEL,
        "max_length": getattr(reranker, "max_length", 512),
        "device": str(reranker.device),
    }


if __name__ == "__main__":
    import sys
    from ..rag.retrieve import retrieve_chunks
    from ..rag.schemas import RetrievedChunk
    
    if len(sys.argv) < 3:
        print("Usage: python -m ai.rag.rerank <handle> <query>")
        sys.exit(1)
    
    handle = sys.argv[1]
    query = sys.argv[2]
    
    # Retrieve first
    response = retrieve_chunks(handle, query, top_k=20)
    print(f"Initial retrieval: {len(response.chunks)} chunks")
    
    # Rerank
    reranked = rerank_chunks(query, response.chunks, top_k=8)
    
    print(f"\nReranked top {len(reranked)}:")
    for i, chunk in enumerate(reranked):
        rerank_score = chunk.metadata.get("rerank_score", 0)
        print(f"\n{i+1}. {chunk.id} (hybrid: {rerank_score:.4f}, final: {chunk.score:.4f})")
        print(f"   {chunk.problem_name} ({chunk.problem_rating}) - {chunk.verdict}")
        print(f"   {chunk.content[:150]}...")
