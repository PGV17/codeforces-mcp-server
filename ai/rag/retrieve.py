"""
ai/rag/retrieve.py
------------------
Hybrid retrieval with metadata filtering.
"""

import os
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings

from ..ingest.index import (
    get_chroma_client,
    get_or_create_collection,
    hybrid_search,
    load_bm25_index,
    BM25Index
)
from ..ingest.embed import embed_query
from .schemas import RetrievedChunk, RetrieveRequest, RetrieveResponse


# --- Configuration -------------------------------------------------------------
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "20"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "8"))


@dataclass
class RetrievalStats:
    """Statistics for retrieval observability."""
    vector_time_ms: float = 0.0
    bm25_time_ms: float = 0.0
    fusion_time_ms: float = 0.0
    total_time_ms: float = 0.0
    vector_results: int = 0
    bm25_results: int = 0
    final_results: int = 0
    cache_hit: bool = False


def build_metadata_filters(filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Build ChromaDB where clause from filters."""
    where = {}
    
    if not filters:
        return where
    
    if filters.get("tags"):
        where["tags"] = {"$in": filters["tags"]}
    
    if filters.get("min_rating") is not None:
        where["problemRating"] = {"$gte": filters["min_rating"]}
    
    if filters.get("max_rating") is not None:
        if "problemRating" in where:
            where["problemRating"]["$lte"] = filters["max_rating"]
        else:
            where["problemRating"] = {"$lte": filters["max_rating"]}
    
    if filters.get("verdict"):
        where["verdict"] = filters["verdict"]
    
    if filters.get("chunk_type"):
        where["chunk_type"] = filters["chunk_type"]
    
    if filters.get("date_from"):
        where["ratingUpdateTimeSeconds"] = {"$gte": filters["date_from"]}
    
    if filters.get("date_to"):
        if "ratingUpdateTimeSeconds" in where:
            where["ratingUpdateTimeSeconds"]["$lte"] = filters["date_to"]
        else:
            where["ratingUpdateTimeSeconds"] = {"$lte": filters["date_to"]}
    
    return where


def retrieve_chunks(
    handle: str,
    query: str,
    top_k: int = RETRIEVAL_TOP_K,
    filters: Optional[Dict[str, Any]] = None,
    client: Optional[chromadb.HttpClient] = None,
    bm25_index: Optional[BM25Index] = None
) -> RetrieveResponse:
    """
    Retrieve relevant code chunks for a user query.
    
    Args:
        handle: Codeforces handle
        query: Search query (natural language or code)
        top_k: Number of results to return
        filters: Metadata filters
        client: ChromaDB client
        bm25_index: Pre-loaded BM25 index
    
    Returns:
        RetrieveResponse with chunks and stats
    """
    start_time = time.perf_counter()
    stats = RetrievalStats()
    
    if client is None:
        client = get_chroma_client()
    
    collection = get_or_create_collection(client)
    
    # Build where clause
    where_clause = {"handle": handle}
    where_clause.update(build_metadata_filters(filters))
    
    # Vector search
    vector_start = time.perf_counter()
    query_embedding = embed_query(query)
    vector_results_raw = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k * 3,  # Get more for fusion
        where=where_clause,
        include=["documents", "metadatas", "distances"]
    )
    stats.vector_time_ms = (time.perf_counter() - vector_start) * 1000
    
    vector_results = []
    if vector_results_raw["ids"] and vector_results_raw["ids"][0]:
        for doc_id, distance in zip(vector_results_raw["ids"][0], vector_results_raw["distances"][0]):
            score = 1.0 - distance  # Cosine similarity
            vector_results.append((doc_id, score))
    stats.vector_results = len(vector_results)
    
    # BM25 search
    bm25_start = time.perf_counter()
    bm25_results = []
    if bm25_index is None:
        bm25_index = load_bm25_index(handle)
    
    if bm25_index:
        bm25_results = bm25_index.search(query, top_k=top_k * 3)
    stats.bm25_time_ms = (time.perf_counter() - bm25_start) * 1000
    stats.bm25_results = len(bm25_results)
    
    # RRF fusion
    fusion_start = time.perf_counter()
    from ..ingest.index import reciprocal_rank_fusion
    fused = reciprocal_rank_fusion(vector_results, bm25_results)
    stats.fusion_time_ms = (time.perf_counter() - fusion_start) * 1000
    
    # Fetch full documents for top results
    top_ids = [doc_id for doc_id, _ in fused[:top_k]]
    
    chunks = []
    if top_ids:
        results = collection.get(
            ids=top_ids,
            include=["documents", "metadatas"]
        )
        
        for i, doc_id in enumerate(top_ids):
            try:
                idx = results["ids"].index(doc_id)
                meta = results["metadatas"][idx]
                
                chunk = RetrievedChunk(
                    id=doc_id,
                    score=fused[i][1],
                    content=results["documents"][idx],
                    metadata=meta,
                    contestId=int(meta.get("contestId", 0)) if meta.get("contestId") else None,
                    submissionId=int(meta.get("submissionId", 0)) if meta.get("submissionId") else None,
                    problemIndex=meta.get("problemIndex"),
                    problemName=meta.get("problemName"),
                    problemRating=int(meta.get("problemRating", 0)) if meta.get("problemRating") else None,
                    tags=meta.get("tags", "").split(",") if meta.get("tags") else [],
                    verdict=meta.get("verdict"),
                    chunkType=meta.get("chunk_type"),
                    name=meta.get("name"),
                    failurePatterns=meta.get("failure_patterns", "").split(",") if meta.get("failure_patterns") else [],
                )
                chunks.append(chunk)
            except (ValueError, IndexError) as e:
                print(f"[retrieve] Error parsing chunk {doc_id}: {e}")
                continue
    
    stats.final_results = len(chunks)
    stats.total_time_ms = (time.perf_counter() - start_time) * 1000
    
    return RetrieveResponse(
        chunks=chunks,
        totalFound=len(fused),
        queryTimeMs=stats.total_time_ms
    )


def retrieve_for_plan_generation(
    handle: str,
    focus: Optional[str] = None,
    top_k: int = RETRIEVAL_TOP_K,
    filters: Optional[Dict[str, Any]] = None
) -> List[RetrievedChunk]:
    """
    Retrieve chunks specifically for improvement plan generation.
    Uses multiple queries to cover different aspects.
    """
    queries = []
    
    if focus:
        queries.append(focus)
    else:
        # Default queries covering common weak areas
        queries = [
            "wrong answer bug fix",
            "time limit exceeded optimization",
            "memory limit exceeded",
            "runtime error segmentation fault",
            "off by one error",
            "integer overflow",
            "dynamic programming",
            "graph algorithm",
            "data structure segment tree",
            "binary search",
        ]
    
    all_chunks = []
    seen_ids = set()
    
    for query in queries:
        response = retrieve_chunks(handle, query, top_k=top_k // len(queries) + 2, filters=filters)
        for chunk in response.chunks:
            if chunk.id not in seen_ids:
                seen_ids.add(chunk.id)
                all_chunks.append(chunk)
    
    # Sort by score
    all_chunks.sort(key=lambda c: c.score, reverse=True)
    return all_chunks[:top_k]


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python -m ai.rag.retrieve <handle> <query>")
        sys.exit(1)
    
    handle = sys.argv[1]
    query = sys.argv[2]
    
    response = retrieve_chunks(handle, query, top_k=10)
    
    print(f"Retrieved {len(response.chunks)} chunks in {response.queryTimeMs:.1f}ms")
    for i, chunk in enumerate(response.chunks):
        print(f"\n{i+1}. {chunk.id} (score: {chunk.score:.4f})")
        print(f"   Contest: {chunk.contest_id}, Problem: {chunk.problem_index} ({chunk.problem_name})")
        print(f"   Rating: {chunk.problem_rating}, Verdict: {chunk.verdict}")
        print(f"   Tags: {chunk.tags}")
        print(f"   Patterns: {chunk.failure_patterns}")
        print(f"   Content: {chunk.content[:200]}...")
