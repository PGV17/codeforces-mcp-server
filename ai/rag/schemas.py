"""
ai/rag/schemas.py
-----------------
Pydantic v2 schemas for RAG inputs/outputs.
Ensures structured, validated JSON for improvement plans and analytics.
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# --- Enums ---------------------------------------------------------------------

class TrendDirection(str, Enum):
    IMPROVING = "improving"
    DECLINING = "declining"
    STABLE = "stable"
    VOLATILE = "volatile"
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class PriorityLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class VerdictType(str, Enum):
    OK = "OK"
    WRONG_ANSWER = "WRONG_ANSWER"
    TIME_LIMIT_EXCEEDED = "TIME_LIMIT_EXCEEDED"
    MEMORY_LIMIT_EXCEEDED = "MEMORY_LIMIT_EXCEEDED"
    RUNTIME_ERROR = "RUNTIME_ERROR"
    COMPILATION_ERROR = "COMPILATION_ERROR"
    PRESENTATION_ERROR = "PRESENTATION_ERROR"
    IDLENESS_LIMIT_EXCEEDED = "IDLENESS_LIMIT_EXCEEDED"
    SECURITY_VIOLATION = "SECURITY_VIOLATION"
    SKIPPED = "SKIPPED"


# --- Core Models ---------------------------------------------------------------

class RetrievedChunk(BaseModel):
    """A retrieved code chunk with citation metadata."""
    id: str
    score: float
    content: str
    metadata: Dict[str, Any]
    
    # Citation fields
    contest_id: Optional[int] = Field(None, alias="contestId")
    submission_id: Optional[int] = Field(None, alias="submissionId")
    problem_index: Optional[str] = Field(None, alias="problemIndex")
    problem_name: Optional[str] = Field(None, alias="problemName")
    problem_rating: Optional[int] = Field(None, alias="problemRating")
    tags: List[str] = Field(default_factory=list)
    verdict: Optional[str] = None
    chunk_type: Optional[str] = Field(None, alias="chunkType")
    name: Optional[str] = None
    failure_patterns: List[str] = Field(default_factory=list, alias="failurePatterns")
    
    model_config = {"populate_by_name": True}


class Citation(BaseModel):
    """Citation referencing a specific chunk."""
    chunk_id: str = Field(alias="chunkId")
    contest_id: Optional[int] = Field(None, alias="contestId")
    submission_id: Optional[int] = Field(None, alias="submissionId")
    problem_index: Optional[str] = Field(None, alias="problemIndex")
    problem_name: Optional[str] = Field(None, alias="problemName")
    problem_rating: Optional[int] = Field(None, alias="problemRating")
    verdict: Optional[str] = None
    quote: str  # Relevant excerpt

    model_config = {"populate_by_name": True}

    def to_short_string(self) -> str:
        """Short citation format: contestId:submissionId"""
        parts = []
        if self.contest_id:
            parts.append(str(self.contest_id))
        if self.submission_id:
            parts.append(str(self.submission_id))
        return ":".join(parts) if parts else self.chunk_id[:16]


class CodeIssue(BaseModel):
    """Identified issue in user code."""
    pattern: str
    description: str
    severity: PriorityLevel
    citations: List[Citation]
    locations: List[str]  # e.g., ["function:solve", "loop:line 42"]


class PracticeProblem(BaseModel):
    """Recommended practice problem."""
    contest_id: int = Field(alias="contestId")
    index: str
    name: str
    rating: Optional[int] = None
    tags: List[str] = Field(default_factory=list)
    reason: str  # Why this problem helps
    url: Optional[str] = None
    
    model_config = {"populate_by_name": True}


class RefactoredPattern(BaseModel):
    """Refactored code pattern fixing an issue."""
    original_pattern: str = Field(alias="originalPattern")
    fixed_pattern: str = Field(alias="fixedPattern")
    explanation: str
    language: str = "cpp"
    citations: List[Citation] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class Recommendation(BaseModel):
    """Single improvement recommendation."""
    priority: PriorityLevel
    tag: str
    issue_summary: str = Field(alias="issueSummary")
    practice_problems: List[PracticeProblem] = Field(default_factory=list, alias="practiceProblems")
    refactored_patterns: List[RefactoredPattern] = Field(default_factory=list, alias="refactoredPatterns")
    citations: List[Citation] = Field(default_factory=list)
    
    model_config = {"populate_by_name": True}


class Diagnosis(BaseModel):
    """Diagnostic summary of user performance."""
    rating_trend: TrendDirection = Field(alias="ratingTrend")
    volatility: Literal["low", "medium", "high"]
    current_rating: Optional[int] = Field(None, alias="currentRating")
    max_rating: Optional[int] = Field(None, alias="maxRating")
    total_contests: int = Field(alias="totalContests")
    major_drops: List[Dict[str, Any]] = Field(default_factory=list, alias="majorDrops")
    major_gains: List[Dict[str, Any]] = Field(default_factory=list, alias="majorGains")
    weak_tags: List[Dict[str, Any]] = Field(default_factory=list, alias="weakTags")
    failure_patterns: Dict[str, int] = Field(default_factory=dict, alias="failurePatterns")
    verdict_distribution: Dict[str, int] = Field(default_factory=dict, alias="verdictDistribution")
    
    model_config = {"populate_by_name": True}


class StudyBlock(BaseModel):
    """One day in a personalized training cycle."""
    day: str
    focus: str
    warmup_rating: Optional[int] = Field(None, alias="warmupRating")
    core_rating: Optional[str] = Field(None, alias="coreRating")
    stretch_rating: Optional[int] = Field(None, alias="stretchRating")
    time_limit_minutes: int = Field(45, alias="timeLimitMinutes")
    editorial_guidance: str = Field(
        "Read the editorial only after a focused attempt.",
        alias="editorialGuidance",
    )
    tasks: List[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class ImprovementPlan(BaseModel):
    """Complete improvement plan for a user."""
    handle: str
    diagnosis: Diagnosis
    recommendations: List[Recommendation]
    citations: List[Citation] = Field(default_factory=list)
    generated_at: str = Field(alias="generatedAt")
    model_version: str = Field(default="rag-v1", alias="modelVersion")
    total_chunks_analyzed: int = Field(alias="totalChunksAnalyzed")
    retrieval_stats: Dict[str, Any] = Field(default_factory=dict, alias="retrievalStats")
    coach_summary: str = Field("", alias="coachSummary")
    weekly_schedule: List[StudyBlock] = Field(default_factory=list, alias="weeklySchedule")
    contest_strategy: List[str] = Field(default_factory=list, alias="contestStrategy")
    
    model_config = {"populate_by_name": True}


class RatingAnalysis(BaseModel):
    """Structured rating trajectory analysis."""
    handle: str
    current_rating: Optional[int] = Field(None, alias="currentRating")
    max_rating: Optional[int] = Field(None, alias="maxRating")
    trend: TrendDirection
    volatility: Literal["low", "medium", "high"]
    volatility_score: float = Field(alias="volatilityScore")
    total_contests: int = Field(alias="totalContests")
    rating_history: List[int] = Field(alias="ratingHistory")
    contest_details: List[Dict[str, Any]] = Field(alias="contestDetails")
    major_drops: List[Dict[str, Any]] = Field(default_factory=list, alias="majorDrops")
    major_gains: List[Dict[str, Any]] = Field(default_factory=list, alias="majorGains")
    weak_tags: List[Dict[str, Any]] = Field(default_factory=list, alias="weakTags")
    predictions: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = {"populate_by_name": True}


# --- Request/Response Models ---------------------------------------------------

class RetrieveRequest(BaseModel):
    handle: str
    query: str
    top_k: int = Field(default=20, alias="topK")
    filters: Optional[Dict[str, Any]] = None
    
    model_config = {"populate_by_name": True}


class RetrieveResponse(BaseModel):
    chunks: List[RetrievedChunk]
    total_found: int = Field(alias="totalFound")
    query_time_ms: float = Field(alias="queryTimeMs")
    
    model_config = {"populate_by_name": True}


class GeneratePlanRequest(BaseModel):
    handle: str
    focus: Optional[str] = None  # e.g., "data structures", "dp", "graphs"
    top_k: int = Field(default=20, alias="topK")
    filters: Optional[Dict[str, Any]] = None
    mode: Optional[Literal["live", "fixture"]] = None  # data source override
    
    model_config = {"populate_by_name": True}


class GeneratePlanResponse(BaseModel):
    plan: ImprovementPlan
    generation_time_ms: float = Field(alias="generationTimeMs")
    
    model_config = {"populate_by_name": True}


class AnalyzeRatingRequest(BaseModel):
    handle: str
    include_prediction: bool = Field(default=True, alias="includePrediction")
    
    model_config = {"populate_by_name": True}


class AnalyzeRatingResponse(BaseModel):
    analysis: RatingAnalysis
    analysis_time_ms: float = Field(alias="analysisTimeMs")
    
    model_config = {"populate_by_name": True}


class HealthResponse(BaseModel):
    status: str
    version: str
    services: Dict[str, str]
    
    model_config = {"populate_by_name": True}


# --- Evaluation Models ---------------------------------------------------------

class RetrievalEvalResult(BaseModel):
    query: str
    relevant_ids: List[str]
    retrieved_ids: List[str]
    recall_at_k: Dict[int, float] = Field(alias="recallAtK")
    ndcg_at_k: Dict[int, float] = Field(alias="ndcgAtK")
    precision_at_k: Dict[int, float] = Field(alias="precisionAtK")
    mrr: float = 0.0
    
    model_config = {"populate_by_name": True}


class GenerationEvalResult(BaseModel):
    handle: str
    citation_accuracy: float = Field(alias="citationAccuracy")
    schema_validity: bool = Field(alias="schemaValidity")
    recommendation_count: int = Field(alias="recommendationCount")
    unique_citations: int = Field(alias="uniqueCitations")
    
    model_config = {"populate_by_name": True}


class AnalyticsEvalResult(BaseModel):
    handle: str
    mae: float
    rmse: float
    baseline_mae: float = Field(alias="baselineMAE")
    baseline_rmse: float = Field(alias="baselineRMSE")
    prediction_within_50: float = Field(alias="predictionWithin50")
    
    model_config = {"populate_by_name": True}


class FullEvalReport(BaseModel):
    retrieval: List[RetrievalEvalResult]
    generation: List[GenerationEvalResult]
    analytics: List[AnalyticsEvalResult]
    summary: Dict[str, Any]
    
    model_config = {"populate_by_name": True}


if __name__ == "__main__":
    # Test schema validation
    import json
    
    # Test ImprovementPlan
    plan = ImprovementPlan(
        handle="tourist",
        diagnosis=Diagnosis(
            ratingTrend=TrendDirection.IMPROVING,
            volatility="low",
            currentRating=3821,
            maxRating=3842,
            totalContests=10,
            majorDrops=[],
            majorGains=[],
            weakTags=[{"tag": "data structures", "count": 3}],
            failurePatterns={"off_by_one": 2},
            verdictDistribution={"OK": 8, "WRONG_ANSWER": 2}
        ),
        recommendations=[
            Recommendation(
                priority=PriorityLevel.HIGH,
                tag="data structures",
                issueSummary="Off-by-one errors in segment tree lazy propagation",
                practiceProblems=[
                    PracticeProblem(contestId=1740, index="E", name="Segment Tree Beats", rating=2400, tags=["data structures"], reason="Practice lazy propagation")
                ],
                refactoredPatterns=[
                    RefactoredPattern(
                        original_pattern="apply_max(v<<1, lazy[v])",
                        fixed_pattern="apply_max(v<<1, lazy[v]); apply_max(v<<1|1, lazy[v])",
                        explanation="Missing right child in lazy push",
                        citations=[]
                    )
                ],
                citations=[]
            )
        ],
        generatedAt="2024-01-15T10:00:00Z",
        totalChunksAnalyzed=50,
        retrievalStats={}
    )
    
    print("ImprovementPlan JSON:")
    print(plan.model_dump_json(indent=2, by_alias=True))
