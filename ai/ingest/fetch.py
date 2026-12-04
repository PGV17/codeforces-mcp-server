"""
ai/ingest/fetch.py
------------------
Fetch Codeforces data from live API or offline fixtures.
Supports deterministic fixture mode for testing/CI.
"""

import os
import json
import time
import httpx
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from tqdm import tqdm

from dotenv import load_dotenv
load_dotenv()

CF_API_BASE = "https://codeforces.com/api"
FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
MAX_SUBMISSIONS = int(os.getenv("MAX_SUBMISSIONS", "500"))
REQUEST_TIMEOUT = 30.0
PROBLEMSET_CACHE_SECONDS = 3600

_PROBLEMSET_CACHE: Optional[List[Dict[str, Any]]] = None
_PROBLEMSET_CACHE_AT = 0.0


@dataclass
class FetchResult:
    rating_history: List[Dict[str, Any]]
    submissions: List[Dict[str, Any]]
    user_info: Optional[Dict[str, Any]] = None


async def fetch_user_info(client: httpx.AsyncClient, handle: str) -> Optional[Dict[str, Any]]:
    """Fetch user profile info."""
    try:
        resp = await client.get(f"{CF_API_BASE}/user.info", params={"handles": handle})
        resp.raise_for_status()
        data = resp.json()
        if data["status"] == "OK" and data["result"]:
            return data["result"][0]
    except Exception as e:
        print(f"[fetch] user.info failed for {handle}: {e}")
    return None


async def fetch_rating_history(client: httpx.AsyncClient, handle: str) -> List[Dict[str, Any]]:
    """Fetch complete rating history."""
    try:
        resp = await client.get(f"{CF_API_BASE}/user.rating", params={"handle": handle})
        resp.raise_for_status()
        data = resp.json()
        if data["status"] == "OK":
            return data["result"]
    except Exception as e:
        print(f"[fetch] user.rating failed for {handle}: {e}")
    return []


async def fetch_submissions(client: httpx.AsyncClient, handle: str, max_count: int = MAX_SUBMISSIONS) -> List[Dict[str, Any]]:
    """Fetch submissions with pagination."""
    all_submissions = []
    from_idx = 1
    count = 100  # API max per request
    
    while len(all_submissions) < max_count:
        try:
            resp = await client.get(
                f"{CF_API_BASE}/user.status",
                params={"handle": handle, "from": from_idx, "count": count}
            )
            resp.raise_for_status()
            data = resp.json()
            if data["status"] != "OK":
                break
            
            batch = data["result"]
            if not batch:
                break
                
            all_submissions.extend(batch)
            if len(batch) < count:
                break
            from_idx += count
            
            # Rate limit courtesy
            await asyncio.sleep(0.1)
        except Exception as e:
            print(f"[fetch] user.status failed for {handle}: {e}")
            break
    
    return all_submissions[:max_count]


def sort_rating_history(rating_history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return rating records in chronological order.

    The live API is already chronological, but fixtures and downstream callers
    may provide newest-first data. Every analytics path depends on the final
    record being the current rating.
    """
    return sorted(
        rating_history,
        key=lambda record: (
            record.get("ratingUpdateTimeSeconds", 0),
            record.get("contestId", 0),
        ),
    )


def load_fixture(handle: str, fixture_type: str) -> List[Dict[str, Any]]:
    """Load data from offline JSONL fixture."""
    fixture_path = FIXTURES_DIR / f"{handle}_{fixture_type}.jsonl"
    if not fixture_path.exists():
        print(f"[fixture] Not found: {fixture_path}")
        return []
    
    data = []
    with open(fixture_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    print(f"[fixture] Loaded {len(data)} {fixture_type} records for {handle}")
    return data


def load_source_code(handle: str, submission_id: int) -> Optional[str]:
    """Load source code from fixture file."""
    fixture_path = FIXTURES_DIR / f"{handle}_submission_{submission_id}.cpp"
    if fixture_path.exists():
        return fixture_path.read_text(encoding="utf-8")
    
    # Try other extensions
    for ext in [".py", ".java", ".cs", ".js", ".ts", ".go", ".rs"]:
        fixture_path = FIXTURES_DIR / f"{handle}_submission_{submission_id}{ext}"
        if fixture_path.exists():
            return fixture_path.read_text(encoding="utf-8")
    
    return None


async def fetch_all(handle: str, mode: str = "live") -> FetchResult:
    """
    Fetch all data for a handle.
    
    Args:
        handle: Codeforces handle
        mode: "live" (API), "fixture" (offline), "cached" (MongoDB - not implemented here)
    
    Returns:
        FetchResult with rating_history, submissions, user_info
    """
    handle = handle.lower()
    
    if mode == "fixture":
        rating_history = load_fixture(handle, "rating")
        submissions = load_fixture(handle, "submissions")

        # Fixture mode is meant for deterministic demos, but a user may enter
        # any Codeforces handle in the dashboard. Fall back to the live API
        # when no fixture exists for that handle.
        if rating_history or submissions:
            return FetchResult(
                rating_history=sort_rating_history(rating_history),
                submissions=submissions,
                user_info=None
            )

        print(f"[fetch] No fixture for {handle}; falling back to the live Codeforces API")
        mode = "live"
    
    # Live API mode
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        user_info, rating_history, submissions = await asyncio.gather(
            fetch_user_info(client, handle),
            fetch_rating_history(client, handle),
            fetch_submissions(client, handle),
        )
    
    return FetchResult(
        rating_history=sort_rating_history(rating_history),
        submissions=submissions,
        user_info=user_info
    )


async def _get_problemset() -> List[Dict[str, Any]]:
    """Load and cache the Codeforces problemset."""
    global _PROBLEMSET_CACHE, _PROBLEMSET_CACHE_AT

    now = time.monotonic()
    if (
        _PROBLEMSET_CACHE is not None
        and now - _PROBLEMSET_CACHE_AT < PROBLEMSET_CACHE_SECONDS
    ):
        return _PROBLEMSET_CACHE

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            resp = await client.get(f"{CF_API_BASE}/problemset.problems")
            resp.raise_for_status()
            data = resp.json()
        if data.get("status") != "OK":
            print("[fetch] problemset.problems returned a non-OK status")
            _PROBLEMSET_CACHE = []
            _PROBLEMSET_CACHE_AT = now
            return []

        problems = data.get("result", {}).get("problems", [])
        _PROBLEMSET_CACHE = problems
        _PROBLEMSET_CACHE_AT = now
        return problems
    except Exception as e:
        print(f"[fetch] problemset.problems failed: {e}")
        # Cache the failure so one plan request does not retry the problemset
        # for every weak tag.
        _PROBLEMSET_CACHE = []
        _PROBLEMSET_CACHE_AT = now
        return []


async def fetch_recommended_problems(
    tags: List[str],
    preferred_rating: Optional[int] = None,
    exclude: Optional[set] = None,
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """Pick real Codeforces problems matching the user's weak tags."""
    normalized_tags = {tag.strip().lower() for tag in tags if tag and tag.strip()}
    if not normalized_tags:
        return []

    problems = await _get_problemset()
    if not problems:
        return []

    target_rating = preferred_rating or 1500
    excluded = exclude or set()
    candidates = []

    for problem in problems:
        contest_id = problem.get("contestId")
        index = problem.get("index")
        rating = problem.get("rating")
        if contest_id is None or not index or rating is None:
            continue
        if (contest_id, index) in excluded:
            continue

        problem_tags = {
            str(tag).lower() for tag in problem.get("tags", []) if tag
        }
        overlap = normalized_tags.intersection(problem_tags)
        if not overlap:
            continue

        # Keep practice near the user's current level, with a little stretch.
        if abs(rating - target_rating) > 400:
            continue

        candidates.append((len(overlap), abs(rating - target_rating), problem, overlap))

    candidates.sort(key=lambda item: (-item[0], item[1], -item[2].get("rating", 0)))

    recommendations = []
    seen = set()
    for _, _, problem, overlap in candidates:
        key = (problem["contestId"], problem["index"])
        if key in seen:
            continue
        seen.add(key)
        recommendations.append({
            "contestId": problem["contestId"],
            "index": problem["index"],
            "name": problem.get("name", "Unknown"),
            "rating": problem.get("rating"),
            "tags": problem.get("tags", []),
            "reason": f"Practice {', '.join(sorted(overlap))} at rating {problem.get('rating')}",
            "url": (
                f"https://codeforces.com/problemset/problem/"
                f"{problem['contestId']}/{problem['index']}"
            ),
        })
        if len(recommendations) >= limit:
            break

    return recommendations


async def fetch_source_codes(handle: str, submissions: List[Dict[str, Any]]) -> Dict[int, str]:
    """Fetch source code for submissions (from fixtures in offline mode)."""
    source_codes = {}
    for sub in tqdm(submissions, desc="Loading source codes"):
        sub_id = sub.get("id")
        if sub_id:
            code = load_source_code(handle, sub_id)
            if code:
                source_codes[sub_id] = code
    return source_codes


if __name__ == "__main__":
    import sys
    handle = sys.argv[1] if len(sys.argv) > 1 else "tourist"
    mode = sys.argv[2] if len(sys.argv) > 2 else "fixture"
    
    result = asyncio.run(fetch_all(handle, mode))
    print(f"Rating history: {len(result.rating_history)} contests")
    print(f"Submissions: {len(result.submissions)}")
    if result.user_info:
        print(f"User: {result.user_info.get('handle')} (rating: {result.user_info.get('rating')})")
