"""
ai/ingest/cli.py
----------------
CLI entry point for the Codeforces ingestion summary pipeline.

Source-code chunks are no longer embedded or indexed. The ``/ingest`` endpoint
is kept for API compatibility: it fetches a handle, summarizes submissions, and
reports any fixture-only code-pattern analysis that is available.
"""

import asyncio
import argparse
from collections import Counter

from .fetch import fetch_all, fetch_source_codes
from .chunker import chunk_submission
from .patterns import detect_all_patterns


async def ingest_handle(
    handle: str,
    mode: str = "live",
    max_submissions: int = 500,
    skip_indexing: bool = False,
) -> dict:
    """
    Fetch a handle and return a compatible ingestion summary.

    ``skip_indexing`` is retained for API compatibility. No vector or BM25
    index is built in this version.
    """
    handle = handle.lower()
    print(f"[ingest] Starting summary for {handle} (mode: {mode})")

    # 1. Fetch data
    result = await fetch_all(handle, mode)
    print(
        f"[ingest] Fetched: {len(result.rating_history)} ratings, "
        f"{len(result.submissions)} submissions"
    )

    # 2. Source code is only available from local fixtures, not the live API.
    if mode == "fixture":
        source_codes = await fetch_source_codes(handle, result.submissions)
    else:
        source_codes = {}
        print("[ingest] Live mode: source code not available via the public API")

    # 3. Fixture-only code analysis. This is a summary feature, not retrieval.
    all_chunks = []
    for submission in result.submissions:
        sub_id = submission.get("id")
        code = source_codes.get(sub_id)
        if not code:
            continue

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
            "ratingUpdateTimeSeconds": submission.get("creationTimeSeconds"),
        }

        chunks = chunk_submission(submission, code, base_meta)
        for chunk in chunks:
            patterns = detect_all_patterns(chunk, submission.get("verdict"))
            chunk.metadata["failurePatterns"] = [p.pattern.value for p in patterns]
            chunk.metadata["patternDetails"] = [
                {
                    "pattern": p.pattern.value,
                    "confidence": p.confidence,
                    "suggestion": p.suggestion,
                }
                for p in patterns
            ]
        all_chunks.extend(chunks)

    print(
        f"[ingest] Generated {len(all_chunks)} fixture chunks from "
        f"{len(source_codes)} submissions with code; no indexing performed"
    )

    # 4. Summary counts. Fixture mode keeps the old chunk-level counts, while
    # live mode derives counts directly from submission metadata.
    verdict_counts: Counter = Counter()
    tag_counts: Counter = Counter()
    pattern_counts: Counter = Counter()

    if all_chunks:
        for chunk in all_chunks:
            verdict = chunk.metadata.get("verdict")
            if verdict:
                verdict_counts[verdict] += 1
            for tag in chunk.metadata.get("tags", []):
                tag_counts[tag] += 1
            for pattern in chunk.metadata.get("failurePatterns", []):
                pattern_counts[pattern] += 1
    else:
        for submission in result.submissions:
            verdict = submission.get("verdict")
            if verdict:
                verdict_counts[verdict] += 1
            for tag in submission.get("problem", {}).get("tags", []) or []:
                tag_counts[tag] += 1

        # Verdict-level signals are not source-code patterns, but they keep
        # the existing failure_patterns summary useful in live mode.
        pattern_counts["complexity_mismatch"] += verdict_counts.get(
            "TIME_LIMIT_EXCEEDED", 0
        )
        pattern_counts["memory_inefficiency"] += verdict_counts.get(
            "MEMORY_LIMIT_EXCEEDED", 0
        )

    summary = {
        "handle": handle,
        "mode": mode,
        "rating_contests": len(result.rating_history),
        "total_submissions": len(result.submissions),
        "submissions_with_code": len(source_codes),
        "total_chunks": len(all_chunks),
        "verdict_distribution": dict(verdict_counts),
        "top_tags": dict(tag_counts.most_common(20)),
        "failure_patterns": dict(pattern_counts.most_common()),
        "retrieval": "codeforces_telemetry",
        "indexed": False,
        "skip_indexing": bool(skip_indexing),
    }

    print(f"[ingest] Complete! Summary: {summary}")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Codeforces Ingestion Summary Pipeline")
    parser.add_argument("handle", help="Codeforces handle")
    parser.add_argument(
        "--mode",
        choices=["live", "fixture"],
        default="fixture",
        help="Data source mode",
    )
    parser.add_argument(
        "--max-submissions",
        type=int,
        default=500,
        help="Max submissions to process",
    )
    parser.add_argument(
        "--skip-indexing",
        action="store_true",
        help="Retained for compatibility; no index is built",
    )
    parser.add_argument("--output", help="Output summary JSON file")

    args = parser.parse_args()

    summary = asyncio.run(ingest_handle(
        args.handle,
        mode=args.mode,
        max_submissions=args.max_submissions,
        skip_indexing=args.skip_indexing,
    ))

    if args.output:
        import json
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(f"[ingest] Summary written to {args.output}")


if __name__ == "__main__":
    main()
