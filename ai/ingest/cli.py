"""
ai/ingest/cli.py
----------------
CLI entry point for ingestion pipeline.
"""

import os
import sys
import asyncio
import argparse
from pathlib import Path
from typing import List

from .fetch import fetch_all, fetch_source_codes
from .chunker import chunk_submission
from .patterns import detect_all_patterns
from .embed import embed_chunks_with_context
from .index import upsert_chunks_to_chroma, build_bm25_index


async def ingest_handle(
    handle: str,
    mode: str = "live",
    max_submissions: int = 500,
    skip_indexing: bool = False
) -> dict:
    """
    Full ingestion pipeline for a handle.
    
    Args:
        handle: Codeforces handle
        mode: "live" (API), "fixture" (offline)
        max_submissions: Max submissions to process
        skip_indexing: Skip ChromaDB/BM25 indexing (for testing)
    
    Returns:
        Summary statistics
    """
    handle = handle.lower()
    print(f"[ingest] Starting ingestion for {handle} (mode: {mode})")
    
    # 1. Fetch data
    result = await fetch_all(handle, mode)
    print(f"[ingest] Fetched: {len(result.rating_history)} ratings, {len(result.submissions)} submissions")
    
    # 2. Fetch source codes (from fixtures in offline mode)
    if mode == "fixture":
        source_codes = await fetch_source_codes(handle, result.submissions)
    else:
        # In live mode, source code not available via API
        # Would need to scrape or use different approach
        source_codes = {}
        print("[ingest] Live mode: source code not available via API")
    
    # 3. Chunk submissions with source code
    all_chunks = []
    for submission in result.submissions:
        sub_id = submission.get("id")
        code = source_codes.get(sub_id)
        
        if not code:
            # Skip submissions without source code
            continue
        
        # Base metadata
        base_meta = {
            "handle": handle,
            "contestId": submission.get("contestId"),
            "problemIndex": submission.get("problem", {}).get("index"),
            "problemName": submission.get("problem", {}).get("name"),
            "problemRating": submission.get("problem", {}).get("rating"),
            "tags": submission.get("problem", {}).get("tags", []),
            "verdict": submission.get("verdict"),
            "language": submission.get("programmingLanguage"),
            "timeConsumedMillis": submission.get("timeConsumedMillis"),
            "memoryConsumedBytes": submission.get("memoryConsumedBytes"),
            # Submission time, used by date filters (ratingUpdateTimeSeconds).
            "ratingUpdateTimeSeconds": submission.get("creationTimeSeconds"),
        }
        
        # Chunk the submission
        chunks = chunk_submission(submission, code, base_meta)
        
        # Detect failure patterns
        for chunk in chunks:
            patterns = detect_all_patterns(chunk, submission.get("verdict"))
            chunk.metadata["failurePatterns"] = [p.pattern.value for p in patterns]
            chunk.metadata["patternDetails"] = [
                {"pattern": p.pattern.value, "confidence": p.confidence, "suggestion": p.suggestion}
                for p in patterns
            ]
        
        all_chunks.extend(chunks)
    
    print(f"[ingest] Generated {len(all_chunks)} chunks from {len(source_codes)} submissions with code")
    
    # 4. Convert to dicts for embedding/indexing
    chunk_dicts = [c.to_dict() for c in all_chunks]
    
    # 5. Generate embeddings
    if chunk_dicts:
        print("[ingest] Generating embeddings...")
        chunk_dicts = embed_chunks_with_context(chunk_dicts)
    
    # 6. Index to ChromaDB and BM25
    if not skip_indexing and chunk_dicts:
        print("[ingest] Indexing to ChromaDB...")
        upsert_chunks_to_chroma(chunk_dicts, handle)
        
        print("[ingest] Building BM25 index...")
        build_bm25_index(chunk_dicts, handle)
    
    # 7. Summary
    verdict_counts = {}
    tag_counts = {}
    pattern_counts = {}
    
    for chunk in all_chunks:
        verdict = chunk.metadata.get("verdict")
        if verdict:
            verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1
        
        for tag in chunk.metadata.get("tags", []):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        for pattern in chunk.metadata.get("failurePatterns", []):
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
    
    summary = {
        "handle": handle,
        "mode": mode,
        "rating_contests": len(result.rating_history),
        "total_submissions": len(result.submissions),
        "submissions_with_code": len(source_codes),
        "total_chunks": len(all_chunks),
        "verdict_distribution": verdict_counts,
        "top_tags": dict(sorted(tag_counts.items(), key=lambda x: -x[1])[:20]),
        "failure_patterns": dict(sorted(pattern_counts.items(), key=lambda x: -x[1])),
    }
    
    print(f"[ingest] Complete! Summary: {summary}")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Codeforces Ingestion Pipeline")
    parser.add_argument("handle", help="Codeforces handle")
    parser.add_argument("--mode", choices=["live", "fixture"], default="fixture", help="Data source mode")
    parser.add_argument("--max-submissions", type=int, default=500, help="Max submissions to process")
    parser.add_argument("--skip-indexing", action="store_true", help="Skip ChromaDB/BM25 indexing")
    parser.add_argument("--output", help="Output summary JSON file")
    
    args = parser.parse_args()
    
    summary = asyncio.run(ingest_handle(
        args.handle,
        mode=args.mode,
        max_submissions=args.max_submissions,
        skip_indexing=args.skip_indexing
    ))
    
    if args.output:
        import json
        with open(args.output, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"[ingest] Summary written to {args.output}")


if __name__ == "__main__":
    main()
