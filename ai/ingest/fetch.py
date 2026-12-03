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
        return FetchResult(
            rating_history=sort_rating_history(load_fixture(handle, "rating")),
            submissions=load_fixture(handle, "submissions"),
            user_info=None
        )
    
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
