# Migration Guide: v1 ? v2 (RAG System)

## Overview

This document tracks breaking changes and migration steps when upgrading from the original MCP server to the RAG-enhanced system.

---

## ?? Interface Changes

### MCP Tools (New/Modified)

| Tool | Status | Changes |
|------|--------|---------|
| `get_user_info` | ? Preserved | Unchanged |
| `get_user_submissions` | ? Preserved | Unchanged |
| `get_user_rating` | ? Preserved | Unchanged |
| `get_contest_list` | ? Preserved | Unchanged |
| `get_contest_standings` | ? Preserved | Unchanged |
| `get_problems` | ? Preserved | Unchanged |
| `predict_future_rating` | ? Preserved | Unchanged |
| `retrieve_code_chunks` | ?? New | Hybrid search over user code with filters |
| `generate_improvement_plan` | ?? New | Full RAG pipeline ? schema-validated plan |
| `analyze_rating_trajectory` | ?? New | Structured rating analytics |

### MCP Resources (New/Modified)

| Resource | Status | Changes |
|----------|--------|---------|
| `codeforces://users` | ? Preserved | Added `retrieve_code_chunks`, `generate_improvement_plan`, `analyze_rating_trajectory` |
| `codeforces://contests` | ? Preserved | Unchanged |
| `codeforces://problems` | ? Preserved | Unchanged |
| `codeforces://user/{handle}` | ?? New | Per-user resource with cached RAG context |

---

## ?? Deployment Changes

### New Services (docker-compose.yml)

| Service | Port | Purpose |
|---------|------|---------|
| `mongodb` | 27017 | Existing - user/rating cache |
| `chromadb` | 8000 | **New** - Vector embeddings |
| `rag-api` | 8001 | **New** - FastAPI RAG backend |
| `mcp-server` | 8080 | Existing - Express + SSE |
| `dashboard` | 8501 | **New** - Streamlit UI |

### Environment Variables (New)

```bash
# Vector DB
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Embedding Models
EMBEDDING_MODEL=microsoft/codebert-base
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2

# RAG API
RAG_API_URL=http://localhost:8001
RAG_API_PORT=8001

# Ingestion
MAX_SUBMISSIONS=500
CHUNK_MAX_TOKENS=512
RETRIEVAL_TOP_K=20
RERANK_TOP_K=8
MAX_CONTEXT_TOKENS=4096
```

---

## ?? Dependency Changes

### Python (requirements.txt)

**Added:**
- `sentence-transformers` - Embeddings
- `chromadb` - Vector DB client
- `rank-bm25` - Lexical search
- `tree-sitter` + `tree-sitter-languages` - AST parsing
- `fastapi` + `uvicorn` - RAG API server
- `pydantic` v2 - Schema validation
- `streamlit` + `plotly` - Dashboard
- `scikit-learn` - Evaluation metrics

**Kept:**
- `tensorflow-cpu` - Existing predictor
- `numpy`, `pandas`, `httpx`, `python-dotenv`

### TypeScript (package.json)

**Added:**
- `zod` - Runtime validation
- `zod-to-json-schema` - MCP schema generation
- ESLint + TypeScript ESLint - Linting

---

## ??? Database Schema Changes

### MongoDB (Existing Collections)

No breaking changes to existing collections:
- `UserProfileCache` - Unchanged
- `RatingHistoryCache` - Unchanged

### ChromaDB (New Collections)

| Collection | Purpose | Metadata Fields |
|------------|---------|-----------------|
| `code_chunks` | Embedded code segments | `handle`, `contestId`, `submissionId`, `problemRating`, `tags`, `verdict`, `language`, `failurePattern`, `chunkType`, `startLine`, `endLine` |
| `rating_analyses` | Cached rating analytics | `handle`, `generatedAt`, `trend`, `volatility`, `weakTags` |

---

## ?? Code Migration Checklist

### For MCP Clients (Claude Desktop, etc.)

- [ ] Update tool calls to use new tool names if needed
- [ ] New tools available: `retrieve_code_chunks`, `generate_improvement_plan`, `analyze_rating_trajectory`
- [ ] Resource URIs now include `codeforces://user/{handle}`

### For Direct API Consumers

- [ ] RAG API available at `http://localhost:8001` (or `rag-api:8001` in Docker)
- [ ] Endpoints: `/retrieve`, `/generate-plan`, `/analyze-rating`, `/health`
- [ ] All responses follow Pydantic schemas (see `ai/rag/schemas.py`)

### For Dashboard Users

- [ ] Access at `http://localhost:8501`
- [ ] Enter handle or load fixture
- [ ] Four tabs: Trajectory, Weakness, RAG, Eval

---

## ?? Testing Migration

### Offline Fixtures (Deterministic)

```bash
# Ingestion with fixture
python -m ai.ingest --handle tourist --mode fixture

# Run tests
pytest tests/ -v
```

### Evaluation Baseline

Run evaluation harness to compare before/after:
```bash
python -m ai.rag.eval --handle tourist --baseline
```

---

## ?? Breaking Changes Summary

1. **New required services**: ChromaDB, RAG API, Dashboard
2. **New environment variables** (see .env.example)
3. **Python dependencies** significantly expanded (requirements.txt)
4. **Docker Compose** now orchestrates 5 services
5. **MCP tools** extended (backward compatible - old tools still work)

---

## ?? Support

- Check `README.md` for updated run instructions
- Review `docker-compose.yml` for service dependencies
- Run `docker-compose up --build` for full stack
- Use `docker-compose logs -f <service>` for debugging
