"""
ai/rag/generate.py
------------------
Grounded generation with schema validation for improvement plans.
"""

import os
import json
import time
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass

# LLM client (support multiple backends)
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

from .schemas import (
    ImprovementPlan, Diagnosis, Recommendation, PracticeProblem,
    RefactoredPattern, Citation, TrendDirection, PriorityLevel,
    CodeIssue
)
from .context import (
    assemble_context, format_context_for_generation,
    extract_citations_from_response, create_citation
)
from .retrieve import retrieve_for_plan_generation
from ..ingest.fetch import fetch_all, fetch_recommended_problems


# --- Configuration -------------------------------------------------------------
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")  # "openai", "ollama", "mock"
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "codellama:13b")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))


# --- Data-Driven Plan Helpers --------------------------------------------------

def _run_sync(coro):
    """Run an async coroutine from sync code, even inside an event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    # FastAPI and Streamlit can call generation from a running loop. Run the
    # fetch in a dedicated thread so the loop is not re-entered.
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


def _problem_key(problem: Dict[str, Any]) -> Optional[Tuple[int, str]]:
    """Return a stable (contestId, index) key for a Codeforces problem."""
    contest_id = problem.get("contestId")
    index = problem.get("index")
    if contest_id is None or not index:
        return None
    return (int(contest_id), str(index))


def _build_weak_tags(submissions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate tags from the user's failed submissions."""
    stats: Dict[str, Dict[str, Any]] = {}

    for submission in submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue

        failed = submission.get("verdict") not in (None, "OK")
        rating = problem.get("rating")
        for tag in problem.get("tags") or []:
            entry = stats.setdefault(tag, {
                "failed_problems": set(),
                "attempted_problems": set(),
                "ratings": [],
                "failed_submissions": 0,
                "ok_submissions": 0,
            })
            entry["attempted_problems"].add(key)
            if failed:
                entry["failed_problems"].add(key)
                entry["failed_submissions"] += 1
            else:
                entry["ok_submissions"] += 1
            if rating:
                entry["ratings"].append(rating)

    def make_entry(tag: str, entry: Dict[str, Any], use_failed: bool) -> Dict[str, Any]:
        count = len(entry["failed_problems"] if use_failed else entry["attempted_problems"])
        ratings = entry["ratings"]
        result = {
            "tag": tag,
            "count": count,
            "failedSubmissions": entry["failed_submissions"],
            "okSubmissions": entry["ok_submissions"],
            "attemptedProblems": len(entry["attempted_problems"]),
        }
        if ratings:
            result["avgRating"] = round(sum(ratings) / len(ratings))
        return result

    weak_tags = [
        make_entry(tag, entry, use_failed=True)
        for tag, entry in stats.items()
        if entry["failed_problems"]
    ]

    # A user with no failures still deserves a data-driven starting point.
    if not weak_tags:
        weak_tags = [
            make_entry(tag, entry, use_failed=False)
            for tag, entry in stats.items()
        ]

    weak_tags.sort(
        key=lambda item: (
            -item["count"],
            -(item.get("avgRating") or 0),
            item["tag"],
        )
    )
    return weak_tags[:5]


def _build_weak_tags_from_chunks(chunks: List[Any]) -> List[Dict[str, Any]]:
    """Fallback tag aggregation when submissions are unavailable."""
    stats: Dict[str, Dict[str, Any]] = {}
    for chunk in chunks:
        key = (
            chunk.contest_id,
            chunk.problem_index,
        )
        for tag in chunk.tags:
            entry = stats.setdefault(tag, {"problems": set(), "ratings": []})
            if key[0] is not None and key[1]:
                entry["problems"].add(key)
            if chunk.problem_rating:
                entry["ratings"].append(chunk.problem_rating)

    result = []
    for tag, entry in stats.items():
        item = {
            "tag": tag,
            "count": len(entry["problems"]),
            "failedSubmissions": 0,
            "okSubmissions": 0,
            "attemptedProblems": len(entry["problems"]),
        }
        if entry["ratings"]:
            item["avgRating"] = round(sum(entry["ratings"]) / len(entry["ratings"]))
        result.append(item)

    result.sort(key=lambda item: (-item["count"], -(item.get("avgRating") or 0), item["tag"]))
    return result[:5]


def _build_failure_patterns(
    chunks: List[Any],
    verdict_distribution: Dict[str, int],
) -> Dict[str, int]:
    """Combine detected code patterns with clear verdict-level signals."""
    patterns = Counter()
    for chunk in chunks:
        for pattern in chunk.failure_patterns:
            patterns[pattern] += 1

    # Live submissions do not expose source code. TLE/MLE verdicts still give
    # useful, non-hallucinated signals about likely failure modes.
    tle = verdict_distribution.get("TIME_LIMIT_EXCEEDED", 0)
    mle = verdict_distribution.get("MEMORY_LIMIT_EXCEEDED", 0)
    if tle:
        patterns["complexity_or_io"] += tle
    if mle:
        patterns["memory_usage"] += mle

    return dict(patterns.most_common(10))


def _build_diagnosis(
    handle: str,
    rating_history: List[Dict[str, Any]],
    submissions: List[Dict[str, Any]],
    chunks: List[Any],
    focus: Optional[str],
) -> Tuple[Diagnosis, Dict[str, Any], List[Dict[str, Any]]]:
    """Build an authoritative diagnosis from the requested user's data."""
    verdict_distribution = dict(Counter(
        submission.get("verdict") or "UNKNOWN"
        for submission in submissions
    ))

    weak_tags = _build_weak_tags(submissions)
    if not weak_tags:
        weak_tags = _build_weak_tags_from_chunks(chunks)

    if focus:
        focus_lower = focus.lower()
        weak_tags.sort(
            key=lambda item: (
                0 if focus_lower in item["tag"].lower() else 1,
                -item["count"],
            )
        )
        if not weak_tags:
            weak_tags = [{
                "tag": focus,
                "count": 0,
                "failedSubmissions": 0,
                "okSubmissions": 0,
                "attemptedProblems": 0,
            }]

    analysis: Dict[str, Any] = {}
    if rating_history:
        analysis = generate_rating_analysis(
            handle=handle,
            rating_history=rating_history,
            include_prediction=False,
        )
        if analysis.get("error"):
            analysis = {}

    diagnosis = Diagnosis(
        ratingTrend=TrendDirection(analysis.get("trend", TrendDirection.UNKNOWN.value)),
        volatility=analysis.get("volatility", "low"),
        currentRating=analysis.get("currentRating"),
        maxRating=analysis.get("maxRating"),
        totalContests=analysis.get("totalContests", len(rating_history)),
        majorDrops=analysis.get("majorDrops", []),
        majorGains=analysis.get("majorGains", []),
        weakTags=weak_tags,
        failurePatterns=_build_failure_patterns(chunks, verdict_distribution),
        verdictDistribution=verdict_distribution,
    )
    return diagnosis, analysis, weak_tags


def _practice_problems_from_chunks(tag: str, chunks: List[Any]) -> List[PracticeProblem]:
    """Reuse real attempted problems from telemetry evidence when available."""
    tag_lower = tag.lower()
    seen = set()
    problems = []

    for chunk in chunks:
        if tag_lower not in {item.lower() for item in chunk.tags}:
            continue
        if chunk.contest_id is None or not chunk.problem_index:
            continue

        key = (chunk.contest_id, chunk.problem_index)
        if key in seen:
            continue
        seen.add(key)

        reason = f"Revisit this {tag} problem"
        if chunk.verdict:
            reason += f" ({chunk.verdict})"
        reason += " and fix the failed implementation."

        problems.append(PracticeProblem(
            contestId=chunk.contest_id,
            index=chunk.problem_index,
            name=chunk.problem_name or f"Problem {chunk.contest_id}{chunk.problem_index}",
            rating=chunk.problem_rating,
            tags=chunk.tags or [tag],
            reason=reason,
            url=f"https://codeforces.com/problemset/problem/{chunk.contest_id}/{chunk.problem_index}",
        ))
        if len(problems) >= 2:
            break

    return problems


def _practice_problems_from_submissions(
    tag: str,
    submissions: List[Dict[str, Any]],
) -> List[PracticeProblem]:
    """Use the user's own attempted problems as targeted practice."""
    tag_lower = tag.lower()
    candidates: Dict[Tuple[int, str], Dict[str, Any]] = {}

    for submission in submissions:
        problem = submission.get("problem") or {}
        if tag_lower not in {item.lower() for item in problem.get("tags") or []}:
            continue
        key = _problem_key(problem)
        if key is None:
            continue

        failed = submission.get("verdict") not in (None, "OK")
        existing = candidates.get(key)
        if existing is None or (failed and not existing["failed"]):
            candidates[key] = {
                "problem": problem,
                "verdict": submission.get("verdict"),
                "failed": failed,
                "created": submission.get("creationTimeSeconds", 0),
            }

    ordered = sorted(
        candidates.values(),
        key=lambda item: (
            0 if item["failed"] else 1,
            -item["created"],
        ),
    )

    problems = []
    for item in ordered[:2]:
        problem = item["problem"]
        key = _problem_key(problem)
        if key is None:
            continue

        if item["failed"]:
            reason = f"Revisit this {tag} problem"
            if item["verdict"]:
                reason += f" ({item['verdict']})"
            reason += " and fix the failed implementation."
        else:
            reason = (
                f"Reinforce {tag} by re-solving this problem with a clean, "
                "reviewed implementation."
            )

        problems.append(PracticeProblem(
            contestId=key[0],
            index=key[1],
            name=problem.get("name", f"Problem {key[0]}{key[1]}"),
            rating=problem.get("rating"),
            tags=problem.get("tags") or [tag],
            reason=reason,
            url=f"https://codeforces.com/problemset/problem/{key[0]}/{key[1]}",
        ))

    return problems


def _practice_problems_from_api(
    tag: str,
    preferred_rating: Optional[int],
    exclude: Set[Tuple[int, str]],
) -> List[PracticeProblem]:
    """Fetch real practice problems from the Codeforces problemset API."""
    try:
        raw_problems = _run_sync(fetch_recommended_problems(
            tags=[tag],
            preferred_rating=preferred_rating,
            exclude=exclude,
            limit=2,
        ))
    except Exception as e:
        print(f"[generate] Problem recommendation failed for {tag}: {e}")
        return []

    problems = []
    for raw in raw_problems:
        try:
            problems.append(PracticeProblem(**raw))
        except Exception as e:
            print(f"[generate] Skipping invalid practice problem: {e}")
    return problems


def _describe_issue(
    weak_tag: Dict[str, Any],
    verdict_counts: Counter,
    tag: str,
) -> str:
    parts = []
    failed = weak_tag.get("failedSubmissions", 0)
    attempted = weak_tag.get("attemptedProblems", 0)

    if failed:
        parts.append(f"{failed} failed submission{'s' if failed != 1 else ''}")
    elif weak_tag.get("count"):
        parts.append(f"{weak_tag['count']} practiced problem{'s' if weak_tag['count'] != 1 else ''}")
    else:
        parts.append(f"Add focused practice in {tag}")

    if attempted:
        parts.append(f"across {attempted} attempted problem{'s' if attempted != 1 else ''}")
    if weak_tag.get("avgRating"):
        parts.append(f"at average rating {weak_tag['avgRating']}")

    summary = " ".join(parts)
    if verdict_counts:
        common = ", ".join(
            f"{verdict} ({count})"
            for verdict, count in verdict_counts.most_common(3)
        )
        summary += f". Most common verdicts: {common}."
    else:
        summary += f". Focus on {tag} fundamentals and edge cases."

    return summary


def _build_recommendations(
    weak_tags: List[Dict[str, Any]],
    chunks: List[Any],
    submissions: List[Dict[str, Any]],
    current_rating: Optional[int],
    mode: str,
) -> List[Recommendation]:
    """Create recommendations grounded in the requested user's submissions."""
    exclude: Set[Tuple[int, str]] = set()
    for submission in submissions:
        key = _problem_key(submission.get("problem") or {})
        if key is not None:
            exclude.add(key)

    priorities = [PriorityLevel.HIGH, PriorityLevel.MEDIUM, PriorityLevel.LOW]
    recommendations = []

    for index, weak_tag in enumerate(weak_tags[:3]):
        tag = weak_tag["tag"]
        tag_lower = tag.lower()

        tag_chunks = [
            chunk for chunk in chunks
            if tag_lower in {item.lower() for item in chunk.tags}
        ]

        citations = []
        seen_citations = set()
        for chunk in tag_chunks[:3]:
            citation = create_citation(chunk)
            if citation.chunk_id not in seen_citations:
                seen_citations.add(citation.chunk_id)
                citations.append(citation)

        # Prefer problems the user actually attempted, then add fresh
        # problems from the Codeforces problemset when needed.
        practice_problems = _practice_problems_from_submissions(tag, submissions)
        if not practice_problems:
            practice_problems = _practice_problems_from_chunks(tag, tag_chunks)
        if len(practice_problems) < 2:
            preferred = weak_tag.get("avgRating")
            if not preferred and current_rating:
                preferred = max(800, current_rating - 100)
            extra_problems = _practice_problems_from_api(tag, preferred, exclude)
            seen_problem_keys = {
                (problem.contest_id, problem.index)
                for problem in practice_problems
            }
            for problem in extra_problems:
                key = (problem.contest_id, problem.index)
                if key in seen_problem_keys:
                    continue
                seen_problem_keys.add(key)
                practice_problems.append(problem)
                if len(practice_problems) >= 2:
                    break

        verdict_counts = Counter()
        for submission in submissions:
            problem = submission.get("problem") or {}
            if tag_lower not in {item.lower() for item in problem.get("tags") or []}:
                continue
            if submission.get("verdict") in (None, "OK"):
                continue
            verdict_counts[submission.get("verdict")] += 1

        recommendations.append(Recommendation(
            priority=priorities[min(index, len(priorities) - 1)],
            tag=tag,
            issueSummary=_describe_issue(weak_tag, verdict_counts, tag),
            practiceProblems=practice_problems,
            refactoredPatterns=[],
            citations=citations,
        ))

    return recommendations


def _build_user_summary(
    handle: str,
    diagnosis: Diagnosis,
    submissions: List[Dict[str, Any]],
) -> str:
    """Summarize authoritative API data for a real LLM prompt."""
    lines = [
        f"Handle: {handle}",
        f"Current rating: {diagnosis.current_rating}",
        f"Max rating: {diagnosis.max_rating}",
        f"Rating trend: {diagnosis.rating_trend.value}",
        f"Volatility: {diagnosis.volatility}",
        f"Total contests: {diagnosis.total_contests}",
        "Source-code availability: unavailable from the public Codeforces API.",
        "Do not claim to have seen or quote the user's code.",
    ]

    if diagnosis.weak_tags:
        lines.append("Weak tags:")
        for item in diagnosis.weak_tags:
            lines.append(
                f"- {item.get('tag')}: {item.get('count', 0)} problems, "
                f"avg rating {item.get('avgRating', 'unknown')}, "
                f"{item.get('failedSubmissions', 0)} failed submissions"
            )

    if diagnosis.verdict_distribution:
        lines.append("Verdict distribution:")
        for verdict, count in sorted(
            diagnosis.verdict_distribution.items(),
            key=lambda item: -item[1],
        ):
            lines.append(f"- {verdict}: {count}")

    failed = [
        submission for submission in submissions
        if submission.get("verdict") not in (None, "OK")
    ]
    failed.sort(
        key=lambda submission: submission.get("creationTimeSeconds", 0),
        reverse=True,
    )

    if failed:
        lines.append("Recent failed submissions:")
        for submission in failed[:12]:
            problem = submission.get("problem") or {}
            tags = ", ".join(problem.get("tags") or [])
            lines.append(
                f"- {problem.get('contestId')}{problem.get('index')} "
                f"{problem.get('name', 'Unknown')} | rating "
                f"{problem.get('rating', 'unknown')} | "
                f"{submission.get('verdict')} | tags: {tags}"
            )
    else:
        lines.append("No failed submissions in the fetched window.")

    return "\n".join(lines)


def _build_data_driven_plan(
    handle: str,
    rating_history: List[Dict[str, Any]],
    submissions: List[Dict[str, Any]],
    chunks: List[Any],
    focus: Optional[str],
    mode: str,
) -> ImprovementPlan:
    """Build a complete plan without a static tourist template."""
    diagnosis, analysis, weak_tags = _build_diagnosis(
        handle=handle,
        rating_history=rating_history,
        submissions=submissions,
        chunks=chunks,
        focus=focus,
    )
    recommendations = _build_recommendations(
        weak_tags=weak_tags,
        chunks=chunks,
        submissions=submissions,
        current_rating=analysis.get("currentRating"),
        mode=mode,
    )

    return ImprovementPlan(
        handle=handle,
        diagnosis=diagnosis,
        recommendations=recommendations,
        citations=[],
        generatedAt=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        modelVersion="rag-v1-telemetry",
        totalChunksAnalyzed=len(chunks),
        retrievalStats={},
    )


# --- LLM Client ----------------------------------------------------------------

class LLMClient:
    """Unified LLM client supporting multiple backends."""
    
    def __init__(self):
        self.provider = LLM_PROVIDER
        
        if self.provider == "openai" and OPENAI_AVAILABLE:
            self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        elif self.provider == "ollama" and OLLAMA_AVAILABLE:
            self.client = ollama.Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
        else:
            self.provider = "mock"
            self.client = None
            print("[generate] Using mock LLM (set LLM_PROVIDER=openai or ollama for real)")
    
    def generate(self, prompt: str, temperature: float = LLM_TEMPERATURE, max_tokens: int = LLM_MAX_TOKENS) -> str:
        """Generate completion from prompt."""
        if self.provider == "openai":
            return self._generate_openai(prompt, temperature, max_tokens)
        elif self.provider == "ollama":
            return self._generate_ollama(prompt, temperature, max_tokens)
        else:
            raise RuntimeError(
                "Mock provider uses the data-driven plan builder and does not "
                "call the LLM."
            )
    
    def _generate_openai(self, prompt: str, temperature: float, max_tokens: int) -> str:
        response = self.client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are an expert competitive programming coach. Generate valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )
        return response.choices[0].message.content
    
    def _generate_ollama(self, prompt: str, temperature: float, max_tokens: int) -> str:
        response = self.client.generate(
            model=OLLAMA_MODEL,
            prompt=prompt,
            options={
                "temperature": temperature,
                "num_predict": max_tokens,
                "format": "json"
            }
        )
        return response["response"]


# Global client
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


# --- Generation Logic ----------------------------------------------------------

def generate_improvement_plan(
    handle: str,
    focus: Optional[str] = None,
    top_k: int = 20,
    filters: Optional[Dict[str, Any]] = None,
    mode: Optional[str] = None,
    rating_history: Optional[List[Dict[str, Any]]] = None,
    submissions: Optional[List[Dict[str, Any]]] = None,
) -> ImprovementPlan:
    """
    Generate a complete improvement plan for a user.

    Pipeline:
    1. Fetch the requested user's rating history and submissions
    2. Retrieve recent attempts, weak-tag evidence, and rating-gap examples
    3. Build an authoritative diagnosis from the fetched API data
    4. Generate recommendations grounded in that user's weak tags/verdicts
    5. Validate and enrich with citation verification
    """
    start_time = time.perf_counter()
    handle = handle.strip().lower()
    data_mode = mode or os.getenv("INGEST_MODE", "fixture")

    # 1. Fetch the requested user's data. Fixture mode falls back to live when
    # the handle has no bundled fixture.
    if rating_history is None or submissions is None:
        print(f"[generate] Fetching Codeforces data for {handle} ({data_mode})...")
        fetched = _run_sync(fetch_all(handle, data_mode))
        if rating_history is None:
            rating_history = fetched.rating_history
        if submissions is None:
            submissions = fetched.submissions

    rating_history = rating_history or []
    submissions = submissions or []

    if not rating_history and not submissions:
        raise ValueError(
            f"No Codeforces data found for handle '{handle}'. Check the handle "
            "and try again."
        )

    print(
        f"[generate] Loaded {len(rating_history)} rating records and "
        f"{len(submissions)} submissions for {handle}"
    )

    # 2. Retrieve telemetry evidence. Live Codeforces submissions do not
    # expose source code; evidence is rating/verdict/tag/problem-attempt data.
    print(f"[generate] Retrieving telemetry evidence for {handle}...")
    try:
        chunks = retrieve_for_plan_generation(
            handle,
            focus,
            top_k,
            filters,
            mode=data_mode,
            rating_history=rating_history,
            submissions=submissions,
        )
    except Exception as e:
        print(f"[generate] Telemetry retrieval failed; continuing without evidence: {e}")
        chunks = []
    print(f"[generate] Retrieved {len(chunks)} telemetry evidence items")

    # 3. Build the diagnosis from real API data.
    diagnosis, analysis, weak_tags = _build_diagnosis(
        handle=handle,
        rating_history=rating_history,
        submissions=submissions,
        chunks=chunks,
        focus=focus,
    )

    llm = get_llm_client()

    if llm.provider == "mock":
        # The default provider is a deterministic data-driven builder, not a
        # static example. Every handle gets a diagnosis from its own data.
        print("[generate] Building data-driven plan (mock provider)...")
        plan = _build_data_driven_plan(
            handle=handle,
            rating_history=rating_history,
            submissions=submissions,
            chunks=chunks,
            focus=focus,
            mode=data_mode,
        )
    else:
        query = focus or (
            "Analyze my Codeforces telemetry and provide a comprehensive "
            "improvement plan with specific practice problems. Do not invent "
            "or quote source code because the API does not provide it."
        )
        user_summary = _build_user_summary(handle, diagnosis, submissions)
        prompt = format_context_for_generation(
            chunks,
            query,
            focus,
            user_summary=user_summary,
        )

        print(f"[generate] Calling LLM ({llm.provider})...")
        response_text = llm.generate(prompt)

        try:
            plan_data = json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"[generate] JSON parse error: {e}")
            print(f"[generate] Raw response: {response_text[:500]}")
            raise ValueError(f"LLM returned invalid JSON: {e}")

        if not isinstance(plan_data, dict):
            raise ValueError("LLM response must be a JSON object")

        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        plan_data.setdefault("handle", handle)
        plan_data.setdefault("diagnosis", diagnosis.model_dump(by_alias=True))
        plan_data.setdefault("recommendations", [])
        plan_data.setdefault("generatedAt", now)
        plan_data.setdefault("totalChunksAnalyzed", len(chunks))

        plan = ImprovementPlan(**plan_data)

        # The API-derived diagnosis is authoritative; do not let the model
        # invent another user's rating or weak tags.
        plan.handle = handle
        plan.diagnosis = diagnosis
        plan.model_version = "rag-v1"

    # Metadata must describe the real request, not a template.
    plan.generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    plan.total_chunks_analyzed = len(chunks)

    # 4. Verify real-LLM citations. Mock citations are built directly from
    # the retrieved chunks in _build_recommendations.
    available_citations = [create_citation(c) for c in chunks]
    if llm.provider != "mock":
        for rec in plan.recommendations:
            rec.citations = extract_citations_from_response(
                json.dumps(rec.model_dump(by_alias=True)),
                available_citations
            )

        plan.citations = extract_citations_from_response(
            json.dumps(plan.model_dump(by_alias=True)),
            available_citations
        )

    # Aggregate recommendation citations into the plan-level citation list.
    seen_citations = set()
    aggregated = []
    all_citations = list(plan.citations)
    for rec in plan.recommendations:
        all_citations.extend(rec.citations)
        for pattern in rec.refactored_patterns:
            all_citations.extend(pattern.citations)
    for citation in all_citations:
        if citation.chunk_id not in seen_citations:
            seen_citations.add(citation.chunk_id)
            aggregated.append(citation)
    plan.citations = aggregated

    # 5. Add metadata.
    plan.retrieval_stats = {
        "chunksRetrieved": len(chunks),
        "chunksUsed": len(available_citations),
        "generationTimeMs": (time.perf_counter() - start_time) * 1000,
        "llmProvider": llm.provider,
        "dataMode": data_mode,
        "ratingRecords": len(rating_history),
        "submissions": len(submissions),
    }

    print(f"[generate] Plan generated in {(time.perf_counter() - start_time) * 1000:.1f}ms")
    return plan


def generate_rating_analysis(
    handle: str,
    rating_history: List[Dict[str, Any]],
    include_prediction: bool = True
) -> Dict[str, Any]:
    """Generate structured rating analysis (simpler, no LLM needed)."""
    from ..predict import predict_rating  # Reuse existing predictor

    rating_history = sorted(
        rating_history,
        key=lambda record: (
            record.get("ratingUpdateTimeSeconds", 0),
            record.get("contestId", 0),
        ),
    )

    ratings = [r["newRating"] for r in rating_history]
    
    # Basic stats
    if not ratings:
        return {"error": "No rating history"}
    
    current = ratings[-1]
    max_rating = max(ratings)
    total = len(ratings)
    
    # Trend
    if total >= 2:
        delta = ratings[-1] - ratings[0]
        if delta > 50:
            trend = TrendDirection.IMPROVING
        elif delta < -50:
            trend = TrendDirection.DECLINING
        else:
            trend = TrendDirection.STABLE
    else:
        trend = TrendDirection.UNKNOWN
    
    # Volatility
    diffs = [abs(ratings[i] - ratings[i-1]) for i in range(1, len(ratings))]
    avg_delta = sum(diffs) / len(diffs) if diffs else 0
    volatility = "high" if avg_delta > 100 else "medium" if avg_delta > 50 else "low"
    
    # Major drops/gains
    major_drops = []
    major_gains = []
    for i, r in enumerate(rating_history):
        if i > 0:
            change = r["newRating"] - rating_history[i-1]["newRating"]
            if change <= -50:
                major_drops.append({
                    "contestId": r["contestId"],
                    "contestName": r["contestName"],
                    "oldRating": r["oldRating"],
                    "newRating": r["newRating"],
                    "change": change
                })
            elif change >= 50:
                major_gains.append({
                    "contestId": r["contestId"],
                    "contestName": r["contestName"],
                    "oldRating": r["oldRating"],
                    "newRating": r["newRating"],
                    "change": change
                })
    
    # Weak tags (would need submission data)
    weak_tags = []
    
    # Prediction
    prediction = None
    if include_prediction and len(ratings) >= 2:
        try:
            prediction = predict_rating(ratings)
        except Exception as e:
            print(f"[generate] Prediction failed: {e}")
    
    return {
        "handle": handle,
        "currentRating": current,
        "maxRating": max_rating,
        "trend": trend.value,
        "volatility": volatility,
        "volatilityScore": avg_delta,
        "totalContests": total,
        "ratingHistory": ratings,
        "contestDetails": rating_history,
        "majorDrops": major_drops,
        "majorGains": major_gains,
        "weakTags": weak_tags,
        "predictions": prediction or {}
    }


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m ai.rag.generate <handle> [focus]")
        sys.exit(1)
    
    handle = sys.argv[1]
    focus = sys.argv[2] if len(sys.argv) > 2 else None
    
    plan = generate_improvement_plan(handle, focus)
    
    print("=== IMPROVEMENT PLAN ===")
    print(plan.model_dump_json(indent=2, by_alias=True))
