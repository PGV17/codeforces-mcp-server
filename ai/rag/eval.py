"""
ai/rag/eval.py
--------------
Evaluation harness for RAG system.
Metrics: Recall@K, nDCG, citation accuracy, schema validity, MAE/RMSE.
"""

import os
import re
import json
import time
import asyncio
import concurrent.futures
from typing import List, Dict, Any, Optional, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from sklearn.metrics import ndcg_score

from .schemas import (
    RetrievalEvalResult, GenerationEvalResult, AnalyticsEvalResult,
    FullEvalReport, RetrievedChunk
)
from .retrieve import retrieve_chunks
from .generate import generate_improvement_plan, generate_rating_analysis
from .context import create_citation, extract_citations_from_response
from ..ingest.fetch import fetch_all


# --- Configuration -------------------------------------------------------------
EVAL_K_VALUES = [1, 3, 5, 10, 20]
EVAL_FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "eval"


@dataclass
class RetrievalMetrics:
    """Retrieval evaluation metrics."""
    recall_at_k: Dict[int, float] = field(default_factory=dict)
    ndcg_at_k: Dict[int, float] = field(default_factory=dict)
    precision_at_k: Dict[int, float] = field(default_factory=dict)
    mrr: float = 0.0  # Mean Reciprocal Rank


def run_sync(coro):
    """Run a coroutine from synchronous code, even inside an active event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


def load_eval_queries(handle: str) -> List[Dict[str, Any]]:
    """Load evaluation queries with ground truth relevant chunk IDs."""
    fixture_path = EVAL_FIXTURES_DIR / f"{handle}_eval_queries.jsonl"
    if not fixture_path.exists():
        # Return default test queries
        return [
            {
                "query": "segment tree lazy propagation bug",
                "relevant_ids": ["tourist_123456792_method_push_46"],
                "focus": "data structures"
            },
            {
                "query": "bitmask DP optimization meet in the middle",
                "relevant_ids": ["tourist_123456793_main_main_17"],
                "focus": "dp"
            },
            {
                "query": "off by one error fix",
                "relevant_ids": ["tourist_123456792_method_push_46"],
                "focus": "bugs"
            },
        ]
    
    queries = []
    with open(fixture_path, "r") as f:
        for line in f:
            queries.append(json.loads(line.strip()))
    return queries


def _relevant_submission_ids(relevant_ids: Iterable[str]) -> set:
    """Extract submission IDs from legacy code-chunk ground-truth IDs."""
    submission_ids = set()
    for relevant_id in relevant_ids:
        match = re.search(r"_(\d{5,12})(?:_|$)", relevant_id)
        if match:
            submission_ids.add(int(match.group(1)))
    return submission_ids


def evaluate_retrieval(handle: str, top_k: int = 20) -> List[RetrievalEvalResult]:
    """
    Evaluate telemetry retrieval quality against ground truth.

    Ground-truth fixtures contain legacy code-chunk IDs. Their embedded
    submission IDs are matched to telemetry evidence for the same submission.

    Metrics:
    - Recall@K: Fraction of relevant problems in top-K
    - nDCG@K: Normalized Discounted Cumulative Gain
    - Precision@K: Relevant problems in top-K / K
    - MRR: Mean Reciprocal Rank
    """
    queries = load_eval_queries(handle)
    results = []
    
    for q in queries:
        query = q["query"]
        relevant_ids = set(q["relevant_ids"])
        relevant_submission_ids = _relevant_submission_ids(relevant_ids)
        
        # Retrieve
        response = retrieve_chunks(handle, query, top_k=top_k)
        retrieved_ids = [c.id for c in response.chunks]

        def is_relevant(chunk: RetrievedChunk) -> bool:
            if chunk.id in relevant_ids:
                return True
            if chunk.submission_id in relevant_submission_ids:
                return True
            return bool(relevant_ids.intersection({
                str(chunk.submission_id) if chunk.submission_id else "",
            }))

        relevance = [1 if is_relevant(chunk) else 0 for chunk in response.chunks]
        relevant_count = max(
            len(relevant_submission_ids) or len(relevant_ids),
            1,
        )
        
        # Compute metrics
        recall_at_k = {}
        ndcg_at_k = {}
        precision_at_k = {}
        y_score = [chunk.score for chunk in response.chunks]
        
        for k in EVAL_K_VALUES:
            if k <= len(retrieved_ids):
                hits = sum(relevance[:k])
                recall_at_k[k] = min(1.0, hits / relevant_count) if relevant_ids else 0.0
                precision_at_k[k] = hits / k
                
                # nDCG@K (needs at least 2 samples and a positive label)
                if k >= 2 and len(relevance) >= k and any(relevance[:k]):
                    ndcg_at_k[k] = float(ndcg_score(
                        [relevance[:k]],
                        [y_score[:k]],
                    ))
                else:
                    ndcg_at_k[k] = 0.0
        
        # MRR
        mrr = 0.0
        for rank, relevant in enumerate(relevance, 1):
            if relevant:
                mrr = 1.0 / rank
                break
        
        results.append(RetrievalEvalResult(
            query=query,
            relevant_ids=list(relevant_ids),
            retrieved_ids=retrieved_ids,
            recall_at_k=recall_at_k,
            ndcg_at_k=ndcg_at_k,
            precision_at_k=precision_at_k,
            mrr=mrr,
        ))
    
    return results


def evaluate_generation(handle: str) -> List[GenerationEvalResult]:
    """
    Evaluate generation quality.
    
    Metrics:
    - Citation accuracy: % of citations that reference actual retrieved chunks
    - Schema validity: Does output conform to ImprovementPlan schema?
    - Recommendation count: Number of actionable recommendations
    - Unique citations: Diversity of sources used
    """
    # Generate plan
    plan = generate_improvement_plan(handle)
    
    # Retrieve chunks used for generation (to verify citations)
    chunks = retrieve_chunks(handle, "improvement plan", top_k=20).chunks
    available_citations = [create_citation(c) for c in chunks]
    available_ids = {c.to_short_string() for c in available_citations}
    
    # Check citations in plan
    plan_json = plan.model_dump_json(by_alias=True)
    cited_ids = extract_citations_from_response(plan_json, available_citations)
    cited_id_strings = {c.to_short_string() for c in cited_ids}
    
    # Citation accuracy: how many cited IDs are valid
    valid_citations = cited_id_strings & available_ids
    citation_accuracy = len(valid_citations) / len(cited_id_strings) if cited_id_strings else 1.0
    
    # Schema validity (Pydantic already validated)
    schema_validity = True
    
    # Count recommendations
    recommendation_count = len(plan.recommendations)
    
    # Unique citations used
    unique_citations = len(cited_id_strings)
    
    return [GenerationEvalResult(
        handle=handle,
        citationAccuracy=citation_accuracy,
        schemaValidity=schema_validity,
        recommendationCount=recommendation_count,
        uniqueCitations=unique_citations
    )]


def evaluate_analytics(handle: str) -> List[AnalyticsEvalResult]:
    """
    Evaluate rating prediction/analytics against baseline.
    
    Metrics:
    - MAE: Mean Absolute Error vs actual next rating
    - RMSE: Root Mean Squared Error
    - Baseline comparison: Simple linear extrapolation
    - Prediction within 50: % predictions within +/-50 rating points
    """
    # Fetch rating history (sync helper so eval can be called from Streamlit)
    result = run_sync(fetch_all(handle, mode=os.getenv("INGEST_MODE", "fixture")))
    
    if len(result.rating_history) < 3:
        return [AnalyticsEvalResult(
            handle=handle,
            mae=0, rmse=0, baselineMAE=0, baselineRMSE=0, predictionWithin50=0
        )]
    
    # Use last N contests for evaluation
    ratings = [r["newRating"] for r in result.rating_history]
    
    # Leave-one-out evaluation
    maes = []
    rmses = []
    baseline_maes = []
    baseline_rmses = []
    within_50 = 0
    total = 0
    
    for i in range(2, len(ratings) - 1):
        train_ratings = ratings[:i+1]
        actual_next = ratings[i+1]
        
        # Our prediction (TensorFlow)
        try:
            from ..predict import predict_rating
            pred_result = predict_rating(train_ratings)
            predicted = pred_result.get("predicted_rating", train_ratings[-1])
        except Exception:
            predicted = train_ratings[-1]
        
        # Baseline: linear extrapolation
        if len(train_ratings) >= 2:
            x = np.arange(len(train_ratings))
            coeffs = np.polyfit(x, train_ratings, 1)
            baseline_pred = float(np.polyval(coeffs, len(train_ratings)))
        else:
            baseline_pred = train_ratings[-1]
        
        # Errors
        maes.append(abs(predicted - actual_next))
        rmses.append((predicted - actual_next) ** 2)
        baseline_maes.append(abs(baseline_pred - actual_next))
        baseline_rmses.append((baseline_pred - actual_next) ** 2)
        
        if abs(predicted - actual_next) <= 50:
            within_50 += 1
        total += 1
    
    if total == 0:
        return [AnalyticsEvalResult(
            handle=handle,
            mae=0, rmse=0, baselineMAE=0, baselineRMSE=0, predictionWithin50=0
        )]
    
    return [AnalyticsEvalResult(
        handle=handle,
        mae=np.mean(maes),
        rmse=np.sqrt(np.mean(rmses)),
        baselineMAE=np.mean(baseline_maes),
        baselineRMSE=np.sqrt(np.mean(baseline_rmses)),
        predictionWithin50=within_50 / total
    )]


def run_full_evaluation(handle: str = "tourist") -> FullEvalReport:
    """Run complete evaluation suite."""
    print(f"[eval] Running full evaluation for {handle}...")
    
    retrieval = evaluate_retrieval(handle)
    generation = evaluate_generation(handle)
    analytics = evaluate_analytics(handle)
    
    # Summary
    summary = {
        "handle": handle,
        "retrieval": {
            "avg_recall_at_5": np.mean([r.recall_at_k.get(5, 0) for r in retrieval]),
            "avg_ndcg_at_10": np.mean([r.ndcg_at_k.get(10, 0) for r in retrieval]),
            "avg_precision_at_5": np.mean([r.precision_at_k.get(5, 0) for r in retrieval]),
            "avg_mrr": np.mean([r.mrr for r in retrieval]),
        },
        "generation": {
            "citation_accuracy": np.mean([g.citation_accuracy for g in generation]),
            "schema_validity": all(g.schema_validity for g in generation),
            "avg_recommendations": np.mean([g.recommendation_count for g in generation]),
            "avg_unique_citations": np.mean([g.unique_citations for g in generation]),
        },
        "analytics": {
            "mae": np.mean([a.mae for a in analytics]),
            "rmse": np.mean([a.rmse for a in analytics]),
            "baseline_mae": np.mean([a.baseline_mae for a in analytics]),
            "improvement_vs_baseline": (
                (np.mean([a.baseline_mae for a in analytics]) - np.mean([a.mae for a in analytics]))
                / np.mean([a.baseline_mae for a in analytics]) * 100
                if np.mean([a.baseline_mae for a in analytics]) > 0 else 0
            ),
            "prediction_within_50": np.mean([a.prediction_within_50 for a in analytics]),
        }
    }
    
    return FullEvalReport(
        retrieval=retrieval,
        generation=generation,
        analytics=analytics,
        summary=summary
    )


def print_eval_report(report: FullEvalReport):
    """Pretty print evaluation report."""
    print("\n" + "="*60)
    print("EVALUATION REPORT")
    print("="*60)
    
    print("\nRETRIEVAL METRICS")
    for k in EVAL_K_VALUES:
        recalls = [r.recall_at_k.get(k, 0) for r in report.retrieval]
        ndcgs = [r.ndcg_at_k.get(k, 0) for r in report.retrieval]
        precs = [r.precision_at_k.get(k, 0) for r in report.retrieval]
        if recalls:
            print(f"  @{k}: Recall={np.mean(recalls):.3f}, nDCG={np.mean(ndcgs):.3f}, Precision={np.mean(precs):.3f}")
    
    print(f"  MRR: {np.mean([r.mrr for r in report.retrieval]):.3f}")
    
    print("\nGENERATION METRICS")
    print(f"  Citation Accuracy: {np.mean([g.citation_accuracy for g in report.generation]):.1%}")
    print(f"  Schema Validity: {all(g.schema_validity for g in report.generation)}")
    print(f"  Avg Recommendations: {np.mean([g.recommendation_count for g in report.generation]):.1f}")
    print(f"  Avg Unique Citations: {np.mean([g.unique_citations for g in report.generation]):.1f}")
    
    print("\nANALYTICS METRICS")
    print(f"  MAE: {np.mean([a.mae for a in report.analytics]):.1f}")
    print(f"  RMSE: {np.mean([a.rmse for a in report.analytics]):.1f}")
    print(f"  Baseline MAE: {np.mean([a.baseline_mae for a in report.analytics]):.1f}")
    print(f"  Improvement vs Baseline: {report.summary['analytics']['improvement_vs_baseline']:.1f}%")
    print(f"  Prediction within +/-50: {np.mean([a.prediction_within_50 for a in report.analytics]):.1%}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    import sys
    
    handle = sys.argv[1] if len(sys.argv) > 1 else "tourist"
    
    report = run_full_evaluation(handle)
    print_eval_report(report)
    
    # Save report
    output_path = EVAL_FIXTURES_DIR / f"{handle}_eval_report.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(report.model_dump(by_alias=True), f, indent=2)
    print(f"\nReport saved to {output_path}")
