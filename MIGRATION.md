# Migration Guide: v1 to v2 (RAG System)

## Overview

This document tracks the changes introduced when upgrading the original Codeforces MCP server to the RAG-enhanced system. The v2 RAG layer now retrieves Codeforces telemetry directly; ChromaDB, BM25, and embedding models have been removed.

## Interface Changes

### MCP Tools

| Tool | Status | Changes |
|------|--------|---------|
| `get_user_info` | Preserved | Unchanged |
| `get_user_submissions` | Preserved | Unchanged |
| `get_user_rating` | Preserved | Unchanged |
| `get_contest_list` | Preserved | Unchanged |
| `get_contest_standings` | Preserved | Unchanged |
| `get_problems` | Preserved | Unchanged |
| `predict_future_rating` | Preserved | Uses TensorFlow when available, linear fallback otherwise |
| `retrieve_code_chunks` | New | Telemetry evidence retrieval with metadata filters |
| `generate_improvement_plan` | New | Full RAG pipeline returning a schema-validated, cited plan |
| `analyze_rating_trajectory` | New | Structured rating analytics and optional prediction |

### MCP Resources

| Resource | Status | Changes |
|----------|--------|---------|
| `codeforces://users` | Preserved | Lists the new RAG tools |
| `codeforces://contests` | Preserved | Unchanged |
| `codeforces://problems` | Preserved | Unchanged |
| `codeforces://user/{handle}` | New | Per-user RAG context and available operations |

## Deployment Changes

### New Services in `docker-compose.yml`

| Service | Port | Purpose |
|---------|------|---------|
| `mongodb` | 27017 | Existing user and rating cache |
| `rag-api` | 8001 | FastAPI telemetry and RAG backend |
| `mcp-server` | 8080 | Existing Express and SSE server |
| `dashboard` | 8501 | Streamlit UI |

### Environment Variables

```bash
# RAG API
RAG_API_URL=http://localhost:8001
RAG_API_HOST=0.0.0.0
RAG_API_PORT=8001

# Ingestion and generation
INGEST_MODE=fixture
LLM_PROVIDER=mock
MAX_SUBMISSIONS=500
RETRIEVAL_TOP_K=20
RERANK_TOP_K=8
MAX_CONTEXT_TOKENS=4096
TELEMETRY_CACHE_TTL_SECONDS=30
```

## Dependency Changes

### Python

Added:

- `fastapi` and `uvicorn` for the RAG API
- `pydantic` v2 for schema validation
- `streamlit` and `plotly` for the dashboard
- `scikit-learn` for evaluation metrics
- `tree-sitter` for the fixture-only ingestion summary

Removed:

- `chromadb` for the vector database client
- `sentence-transformers`, `torch`, `transformers`, and `accelerate`
- `rank-bm25` for lexical search

Kept:

- `tensorflow-cpu` for rating prediction
- `numpy`, `pandas`, `httpx`, and `python-dotenv`

The Python dependency files are split by service:

- `requirements-core.txt`
- `requirements-rag.txt`
- `requirements-dashboard.txt`
- `requirements-mcp.txt`
- `requirements.txt` for full local development

### TypeScript

Added:

- `zod` for runtime validation
- `zod-to-json-schema` for MCP schema generation
- ESLint and TypeScript ESLint for linting

## Database Schema Changes

### MongoDB

Existing collections are unchanged:

- `UserProfileCache`
- `RatingHistoryCache`

### Telemetry Evidence

There is no vector collection. `/retrieve` builds evidence from the Codeforces API (or fixtures) on demand:

- Recent problem attempts from `user.status`
- Weak-tag statistics from verdicts and problem tags
- Rating-gap examples from problem ratings and the current rating
- Rating-bucket progression and plateau detection from `user.rating`

Each evidence item is returned in the existing `RetrievedChunk` shape with `chunkType` set to `recent_attempt`, `weak_tag`, `rating_gap`, or `rating_progress`. Legacy code-chunk IDs in the evaluation fixtures are matched to telemetry evidence through their embedded submission IDs.

## Code Migration Checklist

### MCP Clients

- [ ] Update clients if they assume the original seven tools are the complete list.
- [ ] Add calls to `retrieve_code_chunks`, `generate_improvement_plan`, and `analyze_rating_trajectory` where needed.
- [ ] Add the `codeforces://user/{handle}` resource if per-user context is required.

### Direct API Consumers

- [ ] RAG API is available at `http://localhost:8001`, or `http://rag-api:8001` inside Docker.
- [ ] Endpoints: `/retrieve`, `/generate-plan`, `/analyze-rating`, `/ingest/{handle}`, `/stats/{handle}`, and `/health`.
- [ ] Responses follow the Pydantic schemas in `ai/rag/schemas.py`.
- [ ] API JSON uses camelCase aliases such as `topK`, `contestId`, and `generatedAt`.

### Dashboard Users

- [ ] Open `http://localhost:8501`.
- [ ] Enter a handle and load telemetry.
- [ ] Use the Trajectory, Weakness, RAG, and Evaluation tabs.

## Testing and Evaluation

### Offline Fixtures

```bash
# Fixture ingestion
python -m ai.ingest.cli tourist --mode fixture

# Evaluation
python -m ai.rag.eval tourist
```

### Full Stack

```bash
docker compose up --build -d
docker compose exec rag-api python -m ai.ingest.cli tourist --mode fixture
curl http://localhost:8001/health
curl http://localhost:8080/health
```

## Breaking Changes Summary

1. New services: RAG API and dashboard. ChromaDB is no longer required.
2. Retrieval returns Codeforces telemetry evidence instead of code chunks. The response schema is unchanged.
3. Code-chunk IDs in existing evaluation fixtures are mapped by submission ID.
4. Python dependencies are split by service and no longer include embedding or vector-search packages.
5. Docker Compose orchestrates four services: MongoDB, RAG API, MCP server, and dashboard.
6. MCP tools are extended; the original tools remain backward compatible.
7. The default LLM provider is `mock`. Set `LLM_PROVIDER` to use a real provider.

## Troubleshooting

- Check `README.md` for run and deployment instructions.
- Review `docker-compose.yml` for service dependencies and health checks.
- Start the full stack with `docker compose up --build -d`.
- Follow logs with `docker compose logs -f <service>`.
- Inspect telemetry evidence counts with `curl http://localhost:8001/stats/tourist`.
