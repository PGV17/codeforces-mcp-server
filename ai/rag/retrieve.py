"""
ai/rag/retrieve.py
------------------
Telemetry-backed retrieval for Codeforces improvement plans.

This module intentionally does not use ChromaDB, BM25, embeddings, or
source-code chunks. It fetches the requested handle's public Codeforces
telemetry and turns rating history, verdicts, tags, and problem attempts
into the existing ``RetrievedChunk`` contract.
"""

import os
import re
import time
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..ingest.fetch import fetch_all, sort_rating_history
from .rerank import rerank_chunks
from .schemas import RetrievedChunk, RetrieveResponse


# --- Configuration -------------------------------------------------------------
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "20"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "8"))
TELEMETRY_CACHE_TTL = int(os.getenv("TELEMETRY_CACHE_TTL_SECONDS", "30"))

_RATING_BUCKETS = [
    ("800-1099", 800, 1099),
    ("1100-1299", 1100, 1299),
    ("1300-1499", 1300, 1499),
    ("1500-1699", 1500, 1699),
    ("1700-1899", 1700, 1899),
    ("1900-2099", 1900, 2099),
    ("2100-2399", 2100, 2399),
    ("2400+", 2400, None),
]


class TelemetryEvidenceChunk(RetrievedChunk):
    """RetrievedChunk with a ``language`` attribute for the existing dashboard."""

    language: str = "text"


@dataclass
class RetrievalStats:
    """Statistics for retrieval observability.

    The legacy fields are kept for callers that imported this dataclass, but
    telemetry retrieval only populates the new fields.
    """

    vector_time_ms: float = 0.0
    bm25_time_ms: float = 0.0
    fusion_time_ms: float = 0.0
    total_time_ms: float = 0.0
    vector_results: int = 0
    bm25_results: int = 0
    final_results: int = 0
    cache_hit: bool = False

    fetch_time_ms: float = 0.0
    aggregation_time_ms: float = 0.0
    evidence_items: int = 0


@dataclass
class TelemetrySnapshot:
    """Normalized Codeforces telemetry for one handle."""

    handle: str
    rating_history: List[Dict[str, Any]]
    submissions: List[Dict[str, Any]]
    user_info: Optional[Dict[str, Any]] = None
    tag_stats: List[Dict[str, Any]] = field(default_factory=list)
    rating_buckets: List[Dict[str, Any]] = field(default_factory=list)
    current_rating: Optional[int] = None
    max_rating: Optional[int] = None
    plateau: bool = False
    recent_rating_range: int = 0
    recent_ratings: List[int] = field(default_factory=list)

    def verdict_distribution(self) -> Dict[str, int]:
        return dict(Counter(
            submission.get("verdict") or "UNKNOWN"
            for submission in self.submissions
        ))


_SNAPSHOT_CACHE: Dict[Tuple[str, str], Tuple[float, TelemetrySnapshot]] = {}


# --- Sync bridge ---------------------------------------------------------------

def _run_sync(coro):
    """Run an async coroutine from synchronous dashboard/API callers."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


# --- Telemetry aggregation -----------------------------------------------------

def _problem_key(problem: Dict[str, Any]) -> Optional[Tuple[int, str]]:
    contest_id = problem.get("contestId")
    index = problem.get("index")
    if contest_id is None or not index:
        return None
    try:
        return (int(contest_id), str(index))
    except (TypeError, ValueError):
        return None


def _bucket_for_rating(rating: Optional[int]) -> str:
    if rating is None:
        return "unrated"
    for label, low, high in _RATING_BUCKETS:
        if rating >= low and (high is None or rating <= high):
            return label
    if rating < 800:
        return "below-800"
    return "2400+"


def _build_tag_stats(submissions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate solved count, failed attempts, verdict ratios, and ratings."""
    stats: Dict[str, Dict[str, Any]] = {}

    for submission in submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue

        verdict = submission.get("verdict") or "UNKNOWN"
        rating = problem.get("rating")
        for tag in problem.get("tags") or []:
            entry = stats.setdefault(tag, {
                "attempted_problems": set(),
                "solved_problems": set(),
                "failed_problems": set(),
                "solved_ratings": [],
                "failed_ratings": [],
                "failed_attempts": 0,
                "verdicts": Counter(),
            })
            entry["attempted_problems"].add(key)
            if verdict == "OK":
                entry["solved_problems"].add(key)
                if rating is not None:
                    entry["solved_ratings"].append(rating)
            else:
                entry["failed_attempts"] += 1
                entry["failed_problems"].add(key)
                entry["verdicts"][verdict] += 1
                if rating is not None:
                    entry["failed_ratings"].append(rating)

    result = []
    for tag, entry in stats.items():
        failed_attempts = entry["failed_attempts"]
        solved = len(entry["solved_problems"])
        attempted = len(entry["attempted_problems"])
        wa_attempts = entry["verdicts"].get("WRONG_ANSWER", 0)
        tle_attempts = entry["verdicts"].get("TIME_LIMIT_EXCEEDED", 0)
        solved_ratings = entry["solved_ratings"]
        failed_ratings = entry["failed_ratings"]

        result.append({
            "tag": tag,
            "solved": solved,
            "failedAttempts": failed_attempts,
            "attemptedProblems": attempted,
            "failedProblems": len(entry["failed_problems"]),
            "waAttempts": wa_attempts,
            "tleAttempts": tle_attempts,
            "waRatio": round(wa_attempts / failed_attempts, 3) if failed_attempts else 0.0,
            "tleRatio": round(tle_attempts / failed_attempts, 3) if failed_attempts else 0.0,
            "successRate": round(solved / attempted, 3) if attempted else 0.0,
            "avgSolvedRating": (
                round(sum(solved_ratings) / len(solved_ratings))
                if solved_ratings else None
            ),
            "avgFailedRating": (
                round(sum(failed_ratings) / len(failed_ratings))
                if failed_ratings else None
            ),
            "verdicts": dict(entry["verdicts"]),
        })

    result.sort(key=lambda item: (
        -item["failedAttempts"],
        item["successRate"],
        -item["solved"],
        item["tag"],
    ))
    return result


def _build_rating_buckets(
    rating_history: List[Dict[str, Any]],
    submissions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {
        label: {
            "bucket": label,
            "contests": 0,
            "ratingValues": [],
            "ranks": [],
            "solved": set(),
            "failedAttempts": 0,
            "solvedRatings": [],
        }
        for label, _, _ in _RATING_BUCKETS
    }

    for record in rating_history:
        rating = record.get("newRating")
        label = _bucket_for_rating(rating)
        if label not in buckets:
            continue
        entry = buckets[label]
        entry["contests"] += 1
        if rating is not None:
            entry["ratingValues"].append(rating)
        if record.get("rank") is not None:
            entry["ranks"].append(record["rank"])

    for submission in submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue
        label = _bucket_for_rating(problem.get("rating"))
        if label not in buckets:
            continue
        entry = buckets[label]
        if submission.get("verdict") == "OK":
            entry["solved"].add(key)
            if problem.get("rating") is not None:
                entry["solvedRatings"].append(problem["rating"])
        else:
            entry["failedAttempts"] += 1

    current_label = _bucket_for_rating(
        rating_history[-1].get("newRating") if rating_history else None
    )

    result = []
    for label, _, _ in _RATING_BUCKETS:
        entry = buckets[label]
        contests = entry["contests"]
        solved = len(entry["solved"])
        failed = entry["failedAttempts"]
        ratings = entry["ratingValues"]
        solved_ratings = entry["solvedRatings"]
        result.append({
            "bucket": label,
            "current": label == current_label,
            "contests": contests,
            "solved": solved,
            "failedAttempts": failed,
            "successRate": (
                round(solved / (solved + failed), 3)
                if (solved + failed) else 0.0
            ),
            "avgContestRating": (
                round(sum(ratings) / len(ratings)) if ratings else None
            ),
            "avgSolvedRating": (
                round(sum(solved_ratings) / len(solved_ratings))
                if solved_ratings else None
            ),
            "bestRank": min(entry["ranks"]) if entry["ranks"] else None,
        })
    return result


def _detect_plateau(rating_history: List[Dict[str, Any]]) -> Tuple[bool, int, List[int]]:
    recent = [
        int(record["newRating"])
        for record in rating_history[-6:]
        if record.get("newRating") is not None
    ]
    if len(recent) < 3:
        return False, 0, recent

    rating_range = max(recent) - min(recent)
    net_change = recent[-1] - recent[0]
    plateau = rating_range <= 75 and abs(net_change) <= 25
    return plateau, rating_range, recent


def _build_snapshot(
    handle: str,
    rating_history: List[Dict[str, Any]],
    submissions: List[Dict[str, Any]],
    user_info: Optional[Dict[str, Any]] = None,
) -> TelemetrySnapshot:
    ordered_ratings = sort_rating_history(rating_history or [])
    ordered_submissions = sorted(
        submissions or [],
        key=lambda submission: (
            submission.get("creationTimeSeconds", 0),
            submission.get("id", 0),
        ),
        reverse=True,
    )

    current_rating = None
    if ordered_ratings:
        current_rating = ordered_ratings[-1].get("newRating")

    all_ratings = [
        record.get("newRating")
        for record in ordered_ratings
        if record.get("newRating") is not None
    ]
    max_rating = max(all_ratings) if all_ratings else current_rating
    plateau, recent_range, recent_ratings = _detect_plateau(ordered_ratings)

    return TelemetrySnapshot(
        handle=handle.lower(),
        rating_history=ordered_ratings,
        submissions=ordered_submissions,
        user_info=user_info,
        tag_stats=_build_tag_stats(ordered_submissions),
        rating_buckets=_build_rating_buckets(ordered_ratings, ordered_submissions),
        current_rating=current_rating,
        max_rating=max_rating,
        plateau=plateau,
        recent_rating_range=recent_range,
        recent_ratings=recent_ratings,
    )


def _load_snapshot(
    handle: str,
    mode: Optional[str] = None,
    rating_history: Optional[List[Dict[str, Any]]] = None,
    submissions: Optional[List[Dict[str, Any]]] = None,
    user_info: Optional[Dict[str, Any]] = None,
) -> TelemetrySnapshot:
    """Load telemetry from the API or use data already fetched by a caller."""
    handle = handle.lower()
    if rating_history is not None or submissions is not None:
        return _build_snapshot(
            handle,
            rating_history or [],
            submissions or [],
            user_info,
        )

    mode = mode or os.getenv("INGEST_MODE", "fixture")
    cache_key = (handle, mode)
    now = time.monotonic()
    cached = _SNAPSHOT_CACHE.get(cache_key)
    if cached and now - cached[0] < TELEMETRY_CACHE_TTL:
        return cached[1]

    result = _run_sync(fetch_all(handle, mode))
    snapshot = _build_snapshot(
        handle,
        result.rating_history,
        result.submissions,
        result.user_info,
    )
    if snapshot.rating_history or snapshot.submissions:
        _SNAPSHOT_CACHE[cache_key] = (now, snapshot)
    return snapshot


# --- Evidence builders ---------------------------------------------------------

def _failure_patterns_for_verdict(verdict: Optional[str]) -> List[str]:
    if verdict == "WRONG_ANSWER":
        return ["wrong_answer"]
    if verdict == "TIME_LIMIT_EXCEEDED":
        return ["complexity_mismatch"]
    if verdict == "MEMORY_LIMIT_EXCEEDED":
        return ["memory_inefficiency"]
    if verdict == "RUNTIME_ERROR":
        return ["runtime_error"]
    if verdict == "COMPILATION_ERROR":
        return ["compilation_error"]
    return []


def _dominant_verdict(verdicts: Dict[str, int]) -> Optional[str]:
    if not verdicts:
        return None
    return max(verdicts.items(), key=lambda item: item[1])[0]


def _make_chunk(
    handle: str,
    evidence_id: str,
    chunk_type: str,
    name: str,
    content: str,
    score: float,
    metadata: Optional[Dict[str, Any]] = None,
    *,
    contest_id: Optional[int] = None,
    submission_id: Optional[int] = None,
    problem_index: Optional[str] = None,
    problem_name: Optional[str] = None,
    problem_rating: Optional[int] = None,
    tags: Optional[List[str]] = None,
    verdict: Optional[str] = None,
    failure_patterns: Optional[List[str]] = None,
) -> TelemetryEvidenceChunk:
    tags = tags or []
    failure_patterns = failure_patterns or []
    meta = dict(metadata or {})
    meta.update({
        "handle": handle,
        "source": "codeforces_api",
        "chunk_type": chunk_type,
        "chunkType": chunk_type,
        "language": "text",
        "tags": tags,
        "failurePatterns": failure_patterns,
        "problemRating": problem_rating,
        "contestId": contest_id,
        "submissionId": submission_id,
        "problemIndex": problem_index,
        "problemName": problem_name,
        "verdict": verdict,
    })
    return TelemetryEvidenceChunk(
        id=evidence_id,
        score=float(score),
        content=content,
        metadata=meta,
        contestId=contest_id,
        submissionId=submission_id,
        problemIndex=problem_index,
        problemName=problem_name,
        problemRating=problem_rating,
        tags=tags,
        verdict=verdict,
        chunkType=chunk_type,
        name=name,
        failurePatterns=failure_patterns,
        language="text",
    )


def _unique_problem_attempts(
    submissions: Iterable[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    seen = set()
    result = []
    for submission in submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None or key in seen:
            continue
        seen.add(key)
        result.append(submission)
    return result


def _build_recent_attempt_chunks(snapshot: TelemetrySnapshot) -> List[TelemetryEvidenceChunk]:
    chunks = []
    attempts = _unique_problem_attempts(snapshot.submissions)[:25]

    for rank, submission in enumerate(attempts):
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue

        contest_id, index = key
        submission_id = submission.get("id")
        verdict = submission.get("verdict")
        rating = problem.get("rating")
        tags = list(problem.get("tags") or [])
        created = submission.get("creationTimeSeconds")
        failed = verdict not in (None, "OK")
        problem_name = problem.get("name") or f"Problem {contest_id}{index}"
        verdict_text = verdict or "UNKNOWN"
        status = "failed attempt" if failed else "accepted attempt"

        content = (
            f"Recent Codeforces problem attempt ({status}): contest {contest_id}, "
            f"problem {index} '{problem_name}', rating {rating or 'unrated'}, "
            f"tags: {', '.join(tags) or 'none'}. Verdict: {verdict_text}. "
            f"Submission ID: {submission_id or 'unknown'}. "
            f"Created at {created or 'unknown'} (Unix seconds)."
        )

        score = 0.64 + (0.06 if failed else 0.0) - min(rank * 0.004, 0.08)
        chunks.append(_make_chunk(
            snapshot.handle,
            f"{snapshot.handle}_recent_{submission_id or f'{contest_id}_{index}'}",
            "recent_attempt",
            f"Recent attempt {contest_id}{index}",
            content,
            score,
            {
                "creationTimeSeconds": created,
                "ratingUpdateTimeSeconds": created,
                "failed": failed,
                "language": submission.get("programmingLanguage") or "unknown",
            },
            contest_id=contest_id,
            submission_id=submission_id,
            problem_index=index,
            problem_name=problem_name,
            problem_rating=rating,
            tags=tags,
            verdict=verdict,
            failure_patterns=_failure_patterns_for_verdict(verdict),
        ))
    return chunks


def _build_weak_tag_chunks(snapshot: TelemetrySnapshot) -> List[TelemetryEvidenceChunk]:
    chunks = []
    tag_stats = sorted(
        [entry for entry in snapshot.tag_stats if entry["failedAttempts"] > 0],
        key=lambda item: (
            -item["failedAttempts"],
            item["successRate"],
            -item["solved"],
        ),
    )[:12]

    for entry in tag_stats:
        tag = entry["tag"]
        examples = []
        seen = set()
        for submission in snapshot.submissions:
            problem = submission.get("problem") or {}
            if tag.lower() not in {str(item).lower() for item in problem.get("tags") or []}:
                continue
            if submission.get("verdict") == "OK":
                continue
            key = _problem_key(problem)
            if key is None or key in seen:
                continue
            seen.add(key)
            examples.append((submission, problem))
            if len(examples) >= 3:
                break

        example_text = "; ".join(
            f"{problem.get('contestId')}{problem.get('index')} "
            f"'{problem.get('name', 'Unknown')}' "
            f"(rating {problem.get('rating', 'unrated')}, "
            f"{submission.get('verdict')})"
            for submission, problem in examples
        ) or "no failed attempts in the fetched window"

        content = (
            f"Telemetry weak-tag evidence for '{tag}': "
            f"solved {entry['solved']} problem(s), "
            f"{entry['failedAttempts']} failed attempt(s) across "
            f"{entry['attemptedProblems']} attempted problem(s). "
            f"WRONG_ANSWER ratio {entry['waRatio']:.2f}, "
            f"TIME_LIMIT_EXCEEDED ratio {entry['tleRatio']:.2f}, "
            f"average solved rating {entry['avgSolvedRating'] or 'unknown'}, "
            f"average failed rating {entry['avgFailedRating'] or 'unknown'}. "
            f"Struggled examples: {example_text}."
        )

        first_submission = examples[0][0] if examples else {}
        first_problem = examples[0][1] if examples else {}
        failure_patterns = []
        for verdict in entry["verdicts"]:
            failure_patterns.extend(_failure_patterns_for_verdict(verdict))
        failure_patterns = sorted(set(failure_patterns))

        score = (
            0.70
            + min(entry["failedAttempts"] / 50.0, 0.12)
            + min(entry["waRatio"] + entry["tleRatio"], 1.0) * 0.05
        )

        chunks.append(_make_chunk(
            snapshot.handle,
            f"{snapshot.handle}_weak_tag_{re.sub(r'[^a-z0-9]+', '_', tag.lower()).strip('_')}",
            "weak_tag",
            f"Weak tag: {tag}",
            content,
            score,
            {
                "tag": tag,
                "solved": entry["solved"],
                "failedAttempts": entry["failedAttempts"],
                "attemptedProblems": entry["attemptedProblems"],
                "waRatio": entry["waRatio"],
                "tleRatio": entry["tleRatio"],
                "avgSolvedRating": entry["avgSolvedRating"],
                "ratingUpdateTimeSeconds": first_submission.get("creationTimeSeconds"),
            },
            contest_id=first_problem.get("contestId"),
            submission_id=first_submission.get("id"),
            problem_index=first_problem.get("index"),
            problem_name=first_problem.get("name"),
            problem_rating=entry["avgSolvedRating"] or entry["avgFailedRating"],
            tags=[tag],
            verdict=_dominant_verdict(entry["verdicts"]),
            failure_patterns=failure_patterns,
        ))
    return chunks


def _build_rating_gap_chunks(snapshot: TelemetrySnapshot) -> List[TelemetryEvidenceChunk]:
    current = snapshot.current_rating
    candidates_by_problem: Dict[Tuple[int, str], Tuple[int, Dict[str, Any], Dict[str, Any], Tuple[int, str], bool]] = {}

    for submission in snapshot.submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue
        rating = problem.get("rating")
        if rating is None:
            continue
        gap = rating - current if current is not None else 0
        failed = submission.get("verdict") not in (None, "OK")
        existing = candidates_by_problem.get(key)
        # Prefer a failed attempt when the same problem also has an accepted one.
        if existing is None or (failed and not existing[4]):
            candidates_by_problem[key] = (gap, submission, problem, key, failed)

    candidates = list(candidates_by_problem.values())
    positive = [item for item in candidates if item[0] > 0]
    if positive:
        positive.sort(key=lambda item: (item[0], item[1].get("creationTimeSeconds", 0)))
        selected = positive[:12]
    else:
        selected = sorted(
            candidates,
            key=lambda item: (-item[2].get("rating", 0), item[1].get("creationTimeSeconds", 0)),
        )[:12]

    chunks = []
    for gap, submission, problem, key, failed in selected:
        contest_id, index = key
        rating = problem.get("rating")
        verdict = submission.get("verdict")
        tags = list(problem.get("tags") or [])
        failed = verdict not in (None, "OK")
        gap_text = (
            f"{gap:+d} above current rating"
            if gap > 0 else
            f"{gap:+d} relative to current rating"
        )
        content = (
            f"Telemetry rating-gap evidence: current rating {current or 'unknown'}; "
            f"problem {contest_id}{index} '{problem.get('name', 'Unknown')}' "
            f"is rated {rating} ({gap_text}). "
            f"User verdict: {verdict or 'UNKNOWN'}. "
            f"Tags: {', '.join(tags) or 'none'}. "
            f"Submission ID: {submission.get('id') or 'unknown'}."
        )

        score = 0.66 + (0.08 if failed else 0.0) + min(max(gap, 0) / 1000.0, 0.08)
        chunks.append(_make_chunk(
            snapshot.handle,
            f"{snapshot.handle}_rating_gap_{contest_id}_{index}",
            "rating_gap",
            f"Rating gap {contest_id}{index}",
            content,
            score,
            {
                "currentRating": current,
                "ratingGap": gap,
                "ratingUpdateTimeSeconds": submission.get("creationTimeSeconds"),
            },
            contest_id=contest_id,
            submission_id=submission.get("id"),
            problem_index=index,
            problem_name=problem.get("name"),
            problem_rating=rating,
            tags=tags,
            verdict=verdict,
            failure_patterns=_failure_patterns_for_verdict(verdict),
        ))
    return chunks


def _build_rating_progress_chunk(snapshot: TelemetrySnapshot) -> List[TelemetryEvidenceChunk]:
    if not snapshot.rating_history and not snapshot.rating_buckets:
        return []

    progression = "; ".join(
        f"{entry['bucket']}: {entry['contests']} contest(s), "
        f"{entry['solved']} solved, {entry['failedAttempts']} failed attempt(s)"
        for entry in snapshot.rating_buckets
        if entry["contests"] or entry["solved"] or entry["failedAttempts"]
    ) or "no bucket data available"

    plateau_text = "detected" if snapshot.plateau else "not detected"
    content = (
        f"Rating-bucket progression: current rating {snapshot.current_rating or 'unknown'}, "
        f"max rating {snapshot.max_rating or 'unknown'}, "
        f"recent ratings {snapshot.recent_ratings or 'unknown'}, "
        f"recent range {snapshot.recent_rating_range}. "
        f"Plateau {plateau_text}. Buckets: {progression}."
    )

    return [_make_chunk(
        snapshot.handle,
        f"{snapshot.handle}_rating_progress",
        "rating_progress",
        "Rating bucket progression",
        content,
        0.60 + (0.04 if snapshot.plateau else 0.0),
        {
            "currentRating": snapshot.current_rating,
            "maxRating": snapshot.max_rating,
            "plateau": snapshot.plateau,
            "recentRatings": snapshot.recent_ratings,
            "recentRatingRange": snapshot.recent_rating_range,
            "ratingBuckets": snapshot.rating_buckets,
        },
    )]


def _build_evidence_pool(snapshot: TelemetrySnapshot) -> List[TelemetryEvidenceChunk]:
    if not snapshot.rating_history and not snapshot.submissions:
        return []

    evidence: List[TelemetryEvidenceChunk] = []
    evidence.extend(_build_recent_attempt_chunks(snapshot))
    evidence.extend(_build_weak_tag_chunks(snapshot))
    evidence.extend(_build_rating_gap_chunks(snapshot))
    evidence.extend(_build_rating_progress_chunk(snapshot))
    return evidence


# --- Filters -------------------------------------------------------------------

def _filter_value(filters: Optional[Dict[str, Any]], *keys: str) -> Any:
    if not filters:
        return None
    for key in keys:
        if key in filters and filters[key] is not None:
            return filters[key]
    return None


def _apply_filters(
    chunks: List[TelemetryEvidenceChunk],
    filters: Optional[Dict[str, Any]],
) -> List[TelemetryEvidenceChunk]:
    if not filters:
        return chunks

    tags = _filter_value(filters, "tags")
    if isinstance(tags, str):
        tags = [item.strip() for item in tags.split(",") if item.strip()]
    tag_set = {str(tag).lower() for tag in tags or []}

    min_rating = _filter_value(filters, "min_rating", "minRating")
    max_rating = _filter_value(filters, "max_rating", "maxRating")
    verdict = _filter_value(filters, "verdict")
    chunk_type = _filter_value(filters, "chunk_type", "chunkType")
    date_from = _filter_value(filters, "date_from", "dateFrom")
    date_to = _filter_value(filters, "date_to", "dateTo")

    result = []
    for chunk in chunks:
        if tag_set and not tag_set.intersection({tag.lower() for tag in chunk.tags}):
            continue
        if min_rating is not None and (
            chunk.problem_rating is None or chunk.problem_rating < int(min_rating)
        ):
            continue
        if max_rating is not None and (
            chunk.problem_rating is None or chunk.problem_rating > int(max_rating)
        ):
            continue
        if verdict and chunk.verdict != verdict:
            continue
        if chunk_type and chunk.chunk_type != chunk_type:
            continue

        timestamp = (
            chunk.metadata.get("ratingUpdateTimeSeconds")
            or chunk.metadata.get("creationTimeSeconds")
        )
        if date_from is not None and (timestamp is None or timestamp < int(date_from)):
            continue
        if date_to is not None and (timestamp is None or timestamp > int(date_to)):
            continue

        result.append(chunk)
    return result


# --- Selection -----------------------------------------------------------------

def _select_evidence(
    chunks: List[TelemetryEvidenceChunk],
    top_k: int,
) -> List[TelemetryEvidenceChunk]:
    """Select top evidence while keeping recent/weak/gap signals represented."""
    if not chunks or top_k <= 0:
        return []

    ranked = sorted(chunks, key=lambda chunk: (-chunk.score, chunk.id))
    selected = list(ranked[:top_k])

    if top_k >= 3:
        required = ["recent_attempt", "weak_tag", "rating_gap"]
        present = {chunk.chunk_type for chunk in selected}
        for required_type in required:
            if required_type in present:
                continue
            candidate = next(
                (chunk for chunk in ranked if chunk.chunk_type == required_type),
                None,
            )
            if candidate is None:
                continue

            replace_index = None
            for index in range(len(selected) - 1, -1, -1):
                if selected[index].chunk_type not in required:
                    replace_index = index
                    break
            if replace_index is None:
                replace_index = len(selected) - 1
            selected[replace_index] = candidate
            present.add(required_type)

    deduped = {}
    for chunk in selected:
        deduped[chunk.id] = chunk
    return sorted(deduped.values(), key=lambda chunk: (-chunk.score, chunk.id))[:top_k]


# --- Public API ----------------------------------------------------------------

def retrieve_chunks(
    handle: str,
    query: str,
    top_k: int = RETRIEVAL_TOP_K,
    filters: Optional[Dict[str, Any]] = None,
    client: Optional[Any] = None,
    bm25_index: Optional[Any] = None,
    mode: Optional[str] = None,
) -> RetrieveResponse:
    """
    Retrieve telemetry-backed evidence for a handle.

    ``client`` and ``bm25_index`` are accepted for backward compatibility with
    older callers and are intentionally ignored.
    """
    start_time = time.perf_counter()
    snapshot = _load_snapshot(handle, mode)
    evidence = _apply_filters(_build_evidence_pool(snapshot), filters)

    if not evidence:
        return RetrieveResponse(
            chunks=[],
            totalFound=0,
            queryTimeMs=(time.perf_counter() - start_time) * 1000,
        )

    ranked = rerank_chunks(query, evidence, top_k=len(evidence))
    selected = _select_evidence(ranked, int(top_k))

    return RetrieveResponse(
        chunks=selected,
        totalFound=len(evidence),
        queryTimeMs=(time.perf_counter() - start_time) * 1000,
    )


def retrieve_for_plan_generation(
    handle: str,
    focus: Optional[str] = None,
    top_k: int = RETRIEVAL_TOP_K,
    filters: Optional[Dict[str, Any]] = None,
    mode: Optional[str] = None,
    rating_history: Optional[List[Dict[str, Any]]] = None,
    submissions: Optional[List[Dict[str, Any]]] = None,
    user_info: Optional[Dict[str, Any]] = None,
) -> List[RetrievedChunk]:
    """
    Retrieve telemetry evidence specifically for improvement plan generation.

    Callers that already fetched a handle's data can pass ``rating_history``
    and ``submissions`` to avoid a duplicate Codeforces API request.
    """
    snapshot = _load_snapshot(
        handle,
        mode,
        rating_history=rating_history,
        submissions=submissions,
        user_info=user_info,
    )
    evidence = _apply_filters(_build_evidence_pool(snapshot), filters)
    if not evidence:
        return []

    query = focus or (
        "recent failed attempts weak tags rating gap rating progression "
        "improvement plan"
    )
    ranked = rerank_chunks(query, evidence, top_k=len(evidence))
    return _select_evidence(ranked, int(top_k))


def get_telemetry_stats(
    handle: str,
    mode: Optional[str] = None,
    rating_history: Optional[List[Dict[str, Any]]] = None,
    submissions: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Return telemetry statistics for the existing /stats endpoint."""
    snapshot = _load_snapshot(
        handle,
        mode,
        rating_history=rating_history,
        submissions=submissions,
    )
    evidence = _build_evidence_pool(snapshot)
    verdicts = snapshot.verdict_distribution()
    chunk_types = dict(Counter(chunk.chunk_type for chunk in evidence if chunk.chunk_type))
    top_tags = {
        entry["tag"]: entry["solved"] + entry["failedAttempts"]
        for entry in snapshot.tag_stats[:20]
    }

    return {
        "handle": snapshot.handle,
        "source": "codeforces_telemetry",
        "total_chunks": len(evidence),
        "verdict_distribution": verdicts,
        "top_tags": dict(sorted(top_tags.items(), key=lambda item: -item[1])),
        "chunk_types": chunk_types,
        "current_rating": snapshot.current_rating,
        "max_rating": snapshot.max_rating,
        "rating_contests": len(snapshot.rating_history),
        "total_submissions": len(snapshot.submissions),
        "plateau": snapshot.plateau,
        "recent_rating_range": snapshot.recent_rating_range,
        "tag_stats": snapshot.tag_stats,
        "rating_buckets": snapshot.rating_buckets,
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python -m ai.rag.retrieve <handle> <query>")
        sys.exit(1)

    handle = sys.argv[1]
    query = sys.argv[2]
    response = retrieve_chunks(handle, query, top_k=10)

    print(f"Retrieved {len(response.chunks)} evidence items in {response.queryTimeMs:.1f}ms")
    for i, chunk in enumerate(response.chunks):
        print(f"\n{i+1}. {chunk.id} ({chunk.chunk_type}, score: {chunk.score:.4f})")
        print(f"   Contest: {chunk.contest_id}, Problem: {chunk.problem_index} ({chunk.problem_name})")
        print(f"   Rating: {chunk.problem_rating}, Verdict: {chunk.verdict}")
        print(f"   Tags: {chunk.tags}")
        print(f"   Content: {chunk.content[:220]}...")
