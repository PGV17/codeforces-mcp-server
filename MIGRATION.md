# Migration Guide: v1 to v2 (RAG System)

## Overview

This document tracks the changes introduced when upgrading the original Codeforces MCP server to the RAG-enhanced system.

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
| `retrieve_code_chunks` | New | Hybrid search over ingested code chunks with metadata filters |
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
| `chromadb` | 8000 | New vector database |
| `rag-api` | 8001 | New FastAPI RAG backend |
| `mcp-server` | 8080 | Existing Express and SSE server |
| `dashboard` | 8501 | New Streamlit UI |

### Environment Variables

```bash
# Vector database
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Embedding and reranker models
EMBEDDING_MODEL=microsoft/codebert-base
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
EMBEDDING_DEVICE=cpu
HF_HOME=/models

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
BM25_INDEX_DIR=./bm25_index
```

## Dependency Changes

### Python

Added:

- `sentence-transformers` for CodeBERT embeddings
- `chromadb` for the vector database client
- `rank-bm25` for lexical search
- `tree-sitter` for AST parsing
- `fastapi` and `uvicorn` for the RAG API
- `pydantic` v2 for schema validation
- `streamlit` and `plotly` for the dashboard
- `scikit-learn` for evaluation metrics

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

### ChromaDB

The `code_chunks` collection stores embedded code segments with flat metadata:

- `handle`
- `contestId`
- `submissionId`
- `problemIndex`
- `problemName`
- `problemRating`
- `tags` as a comma-separated string
- `verdict`
- `language`
- `chunk_type`
- `name`
- `parent_name`
- `start_line`
- `end_line`
- `failure_patterns` as a comma-separated string
- `ratingUpdateTimeSeconds`
- `tag_<slug>` boolean flags for exact tag filters

Chroma metadata values must be flat scalars. Tags are therefore stored both as the `tags` string and as per-tag boolean fields such as `tag_dp=true`.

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
- [ ] Ingest data before using the handle.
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

1. New required services: ChromaDB, RAG API, and dashboard.
2. New environment variables for ChromaDB, models, ingestion, and LLM selection.
3. Expanded Python dependency set, split by service.
4. Docker Compose now orchestrates five services.
5. MCP tools are extended; the original tools remain backward compatible.
6. The default LLM provider is `mock`. Set `LLM_PROVIDER` to use a real provider.

## Troubleshooting

- Check `README.md` for run and deployment instructions.
- Review `docker-compose.yml` for service dependencies and health checks.
- Start the full stack with `docker compose up --build -d`.
- Follow logs with `docker compose logs -f <service>`.
- Inspect collection counts with `curl http://localhost:8001/stats/tourist`.
