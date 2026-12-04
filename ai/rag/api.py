"""
ai/rag/api.py
--------------
FastAPI server for RAG engine.
Endpoints: /retrieve, /generate-plan, /analyze-rating, /health
"""

import os
import time
import asyncio
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .schemas import (
    RetrieveRequest, RetrieveResponse,
    GeneratePlanRequest, GeneratePlanResponse,
    AnalyzeRatingRequest, AnalyzeRatingResponse,
    HealthResponse,
    ImprovementPlan, RatingAnalysis
)
from .retrieve import retrieve_chunks
from .generate import generate_improvement_plan, generate_rating_analysis
from ..ingest.fetch import fetch_all
from ..ingest.cli import ingest_handle


# --- Lifespan ------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("[api] Starting RAG API server...")
    # Warm up models
    from .retrieve import get_chroma_client
    from .rerank import get_reranker
    from ..ingest.embed import get_model
    
    try:
        get_chroma_client()
        print("[api] ChromaDB connected")
    except Exception as e:
        print(f"[api] ChromaDB connection failed: {e}")
    
    try:
        get_model()
        print("[api] Embedding model loaded")
    except Exception as e:
        print(f"[api] Embedding model load failed: {e}")
    
    try:
        get_reranker()
        print("[api] Reranker loaded")
    except Exception as e:
        print(f"[api] Reranker load failed: {e}")
    
    yield
    
    # Shutdown
    print("[api] Shutting down...")


# --- App -----------------------------------------------------------------------

app = FastAPI(
    title="Codeforces RAG API",
    description="Hybrid retrieval + grounded generation for competitive programming improvement",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Health --------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        version="1.0.0",
        services={
            "chromadb": "connected",
            "embeddings": "loaded",
            "reranker": "loaded",
        }
    )


# --- Retrieval -----------------------------------------------------------------

@app.post("/retrieve", response_model=RetrieveResponse)
async def retrieve_endpoint(request: RetrieveRequest):
    """
    Hybrid retrieval of code chunks.
    
    - **handle**: Codeforces handle
    - **query**: Search query (natural language or code snippet)
    - **top_k**: Number of results (default 20)
    - **filters**: Metadata filters (tags, rating range, verdict, etc.)
    """
    try:
        response = retrieve_chunks(
            handle=request.handle,
            query=request.query,
            top_k=request.top_k,
            filters=request.filters
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {str(e)}")


@app.get("/retrieve")
async def retrieve_get(
    handle: str = Query(..., description="Codeforces handle"),
    query: str = Query(..., description="Search query"),
    top_k: int = Query(20, ge=1, le=100),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    min_rating: Optional[int] = Query(None, ge=800, le=3500),
    max_rating: Optional[int] = Query(None, ge=800, le=3500),
    verdict: Optional[str] = Query(None),
):
    """GET endpoint for simple retrieval."""
    filters = {}
    if tags:
        filters["tags"] = [t.strip() for t in tags.split(",")]
    if min_rating:
        filters["min_rating"] = min_rating
    if max_rating:
        filters["max_rating"] = max_rating
    if verdict:
        filters["verdict"] = verdict
    
    return await retrieve_endpoint(RetrieveRequest(
        handle=handle, query=query, top_k=top_k, filters=filters
    ))


# --- Improvement Plan Generation -----------------------------------------------

@app.post("/generate-plan", response_model=GeneratePlanResponse)
async def generate_plan_endpoint(request: GeneratePlanRequest):
    """
    Generate a complete improvement plan with citations.
    
    - **handle**: Codeforces handle
    - **focus**: Optional focus area (e.g., "data structures", "dp", "graphs")
    - **top_k**: Number of chunks to retrieve (default 20)
    - **filters**: Metadata filters
    - **mode**: Optional data source override ("live" or "fixture")
    """
    try:
        start = time.perf_counter()
        plan = await asyncio.to_thread(
            generate_improvement_plan,
            handle=request.handle,
            focus=request.focus,
            top_k=request.top_k,
            filters=request.filters,
            mode=request.mode,
        )
        generation_time = (time.perf_counter() - start) * 1000
        
        return GeneratePlanResponse(
            plan=plan,
            generationTimeMs=generation_time
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


# --- Rating Analysis -----------------------------------------------------------

@app.post("/analyze-rating", response_model=AnalyzeRatingResponse)
async def analyze_rating_endpoint(request: AnalyzeRatingRequest):
    """
    Analyze rating trajectory with statistics.
    
    - **handle**: Codeforces handle
    - **include_prediction**: Include TensorFlow rating prediction
    """
    try:
        start = time.perf_counter()
        
        # Fetch rating history (uses fixtures in test mode)
        result = await fetch_all(request.handle, mode=os.getenv("INGEST_MODE", "fixture"))
        
        analysis_data = generate_rating_analysis(
            handle=request.handle,
            rating_history=result.rating_history,
            include_prediction=request.include_prediction
        )
        
        analysis = RatingAnalysis(**analysis_data)
        analysis_time = (time.perf_counter() - start) * 1000
        
        return AnalyzeRatingResponse(
            analysis=analysis,
            analysisTimeMs=analysis_time
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.get("/analyze-rating/{handle}")
async def analyze_rating_get(
    handle: str,
    include_prediction: bool = Query(True)
):
    """GET endpoint for rating analysis."""
    return await analyze_rating_endpoint(AnalyzeRatingRequest(
        handle=handle, includePrediction=include_prediction
    ))


# --- Ingestion Trigger ---------------------------------------------------------

@app.post("/ingest/{handle}")
async def ingest_endpoint(
    handle: str,
    mode: str = Query("fixture", pattern="^(live|fixture)$"),
    max_submissions: int = Query(500, ge=1, le=5000),
    skip_indexing: bool = Query(False)
):
    """Trigger ingestion pipeline for a handle."""
    try:
        summary = await ingest_handle(handle, mode, max_submissions, skip_indexing)
        return {"status": "success", "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


# --- Stats ---------------------------------------------------------------------

@app.get("/stats/{handle}")
async def get_stats(handle: str):
    """Get collection statistics for a handle."""
    try:
        from .retrieve import get_chroma_client, get_or_create_collection
        
        client = get_chroma_client()
        collection = get_or_create_collection(client)
        
        results = collection.get(
            where={"handle": handle},
            include=["metadatas"]
        )
        
        # Aggregate stats
        verdict_counts = {}
        tag_counts = {}
        chunk_types = {}
        
        for meta in results["metadatas"]:
            if meta.get("verdict"):
                verdict_counts[meta["verdict"]] = verdict_counts.get(meta["verdict"], 0) + 1
            if meta.get("tags"):
                for tag in meta["tags"].split(","):
                    if tag:
                        tag_counts[tag] = tag_counts.get(tag, 0) + 1
            if meta.get("chunk_type"):
                chunk_types[meta["chunk_type"]] = chunk_types.get(meta["chunk_type"], 0) + 1
        
        return {
            "handle": handle,
            "total_chunks": len(results["ids"]),
            "verdict_distribution": verdict_counts,
            "top_tags": dict(sorted(tag_counts.items(), key=lambda x: -x[1])[:20]),
            "chunk_types": chunk_types,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stats failed: {str(e)}")


# --- Main ----------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("RAG_API_PORT", "8001"))
    uvicorn.run(app, host="0.0.0.0", port=port)
