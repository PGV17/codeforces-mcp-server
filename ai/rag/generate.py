"""
ai/rag/generate.py
------------------
Grounded generation with schema validation for improvement plans.
"""

import os
import json
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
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


# --- Configuration -------------------------------------------------------------
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")  # "openai", "ollama", "mock"
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "codellama:13b")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))


# --- Mock LLM for Testing ------------------------------------------------------

def mock_llm_generate(prompt: str) -> str:
    """Mock LLM that returns a valid ImprovementPlan for testing."""
    # Extract handle from prompt if possible
    handle = "tourist"
    for line in prompt.split("\n"):
        if "Contest:" in line and "tourist" in line.lower():
            handle = "tourist"
            break
    
    # Return a structured mock response
    return json.dumps({
        "handle": handle,
        "diagnosis": {
            "ratingTrend": "improving",
            "volatility": "low",
            "currentRating": 3842,
            "maxRating": 3842,
            "totalContests": 10,
            "majorDrops": [],
            "majorGains": [],
            "weakTags": [
                {"tag": "data structures", "count": 3, "avgRating": 2400},
                {"tag": "segment tree", "count": 2, "avgRating": 2400}
            ],
            "failurePatterns": {
                "off_by_one": 2,
                "complexity_mismatch": 1
            },
            "verdictDistribution": {
                "WRONG_ANSWER": 14,
                "TIME_LIMIT_EXCEEDED": 2
            }
        },
        "recommendations": [
            {
                "priority": "high",
                "tag": "data structures",
                "issueSummary": "Off-by-one errors in segment tree lazy propagation push function",
                "practiceProblems": [
                    {
                        "contestId": 1740,
                        "index": "E",
                        "name": "Segment Tree Beats",
                        "rating": 2400,
                        "tags": ["data structures", "segment tree"],
                        "reason": "Practice lazy propagation with correct child updates"
                    },
                    {
                        "contestId": 1690,
                        "index": "F",
                        "name": "Shifting String",
                        "rating": 2200,
                        "tags": ["data structures", "strings"],
                        "reason": "Practice segment tree with string operations"
                    }
                ],
                "refactoredPatterns": [
                    {
                        "originalPattern": "void push(int v) { apply_max(v<<1, tree[v].lazy); }",
                        "fixedPattern": "void push(int v) { apply_max(v<<1, tree[v].lazy); apply_max(v<<1|1, tree[v].lazy); tree[v].lazy = 0; }",
                        "explanation": "Missing right child update and lazy reset in push function",
                        "language": "cpp",
                        "citations": [
                            {
                                "chunk_id": "tourist_123456792_method_push_46",
                                "contest_id": 1890,
                                "submission_id": 123456792,
                                "problem_index": "D",
                                "problem_name": "Segment Tree Beats",
                                "problem_rating": 2400,
                                "verdict": "WRONG_ANSWER",
                                "quote": "void push(int v) { apply_max(v<<1, tree[v].lazy); }"
                            }
                        ]
                    }
                ],
                "citations": [
                    {
                        "chunk_id": "tourist_123456792_method_push_46",
                        "contest_id": 1890,
                        "submission_id": 123456792,
                        "problem_index": "D",
                        "problem_name": "Segment Tree Beats",
                        "problem_rating": 2400,
                        "verdict": "WRONG_ANSWER",
                        "quote": "void push(int v) { apply_max(v<<1, tree[v].lazy); }"
                    }
                ]
            },
            {
                "priority": "medium",
                "tag": "dp",
                "issueSummary": "O(n * 2^n) bitmask DP too slow for n=20",
                "practiceProblems": [
                    {
                        "contestId": 1650,
                        "index": "G",
                        "name": "Counting Paths",
                        "rating": 2400,
                        "tags": ["dp", "bitmask", "meet in the middle"],
                        "reason": "Practice meet-in-the-middle optimization for bitmask DP"
                    }
                ],
                "refactoredPatterns": [
                    {
                        "originalPattern": "for (int mask = 0; mask < (1<<n); ++mask) for (int u = 0; u < n; ++u) if (mask & (1<<u)) for (auto [v,w] : adj[u]) if (!(mask & (1<<v))) dp[mask|1<<v][v] = min(dp[mask|1<<v][v], dp[mask][u] + w);",
                        "fixedPattern": "// Meet-in-the-middle: split nodes into two halves, compute partial paths, combine",
                        "explanation": "Use meet-in-the-middle to reduce O(n * 2^n) to O(n * 2^(n/2))",
                        "language": "cpp",
                        "citations": [
                            {
                                "chunk_id": "tourist_123456793_main_main_17",
                                "contest_id": 1880,
                                "submission_id": 123456793,
                                "problem_index": "E",
                                "problem_name": "Complex DP",
                                "problem_rating": 2800,
                                "verdict": "TIME_LIMIT_EXCEEDED",
                                "quote": "dp[mask|1<<v][v] = min(dp[mask|1<<v][v], dp[mask][u] + w);"
                            }
                        ]
                    }
                ],
                "citations": [
                    {
                        "chunk_id": "tourist_123456793_main_main_17",
                        "contest_id": 1880,
                        "submission_id": 123456793,
                        "problem_index": "E",
                        "problem_name": "Complex DP",
                        "problem_rating": 2800,
                        "verdict": "TIME_LIMIT_EXCEEDED",
                        "quote": "dp[mask|1<<v][v] = min(dp[mask|1<<v][v], dp[mask][u] + w);"
                    }
                ]
            }
        ],
        "generatedAt": "2024-01-15T10:00:00Z",
        "modelVersion": "rag-v1-mock",
        "totalChunksAnalyzed": 2,
        "retrievalStats": {}
    }, indent=2)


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
            return mock_llm_generate(prompt)
    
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
    filters: Optional[Dict[str, Any]] = None
) -> ImprovementPlan:
    """
    Generate a complete improvement plan for a user.
    
    Pipeline:
    1. Retrieve relevant code chunks
    2. Assemble bounded context with citations
    3. Generate plan via LLM with schema-enforced output
    4. Validate and enrich with citation verification
    """
    start_time = time.perf_counter()
    
    # 1. Retrieve chunks
    print(f"[generate] Retrieving chunks for {handle}...")
    chunks = retrieve_for_plan_generation(handle, focus, top_k, filters)
    print(f"[generate] Retrieved {len(chunks)} chunks")
    
    # 2. Format context
    query = focus or "Analyze my Codeforces performance and provide a comprehensive improvement plan with specific practice problems and code fixes."
    prompt = format_context_for_generation(chunks, query, focus)
    
    # 3. Generate via LLM
    print(f"[generate] Calling LLM ({LLM_PROVIDER})...")
    llm = get_llm_client()
    response_text = llm.generate(prompt)
    
    # 4. Parse and validate
    try:
        plan_data = json.loads(response_text)
    except json.JSONDecodeError as e:
        print(f"[generate] JSON parse error: {e}")
        print(f"[generate] Raw response: {response_text[:500]}")
        raise ValueError(f"LLM returned invalid JSON: {e}")
    
    # 5. Validate with Pydantic
    plan = ImprovementPlan(**plan_data)

    # Metadata must describe the real request, not the mock template.
    plan.generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    plan.total_chunks_analyzed = len(chunks)
    
    # 6. Verify citations
    available_citations = [create_citation(c) for c in chunks]
    for rec in plan.recommendations:
        rec.citations = extract_citations_from_response(
            json.dumps(rec.model_dump(by_alias=True)),
            available_citations
        )
    
    plan.citations = extract_citations_from_response(
        json.dumps(plan.model_dump(by_alias=True)),
        available_citations
    )
    
    # The mock provider uses fixed example citations. When a narrow focus or
    # small top_k excludes those chunks, fall back to retrieved citations so
    # the demo plan stays grounded instead of silently losing all citations.
    if LLM_PROVIDER == "mock" and available_citations:
        for rec in plan.recommendations:
            if not rec.citations:
                rec.citations = [available_citations[0]]
            for pattern in rec.refactored_patterns:
                if not pattern.citations:
                    pattern.citations = [available_citations[0]]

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

    # 7. Add metadata
    plan.retrieval_stats = {
        "chunksRetrieved": len(chunks),
        "chunksUsed": len(available_citations),
        "generationTimeMs": (time.perf_counter() - start_time) * 1000,
        "llmProvider": LLM_PROVIDER,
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
