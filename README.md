# Codeforces AI Coach

A retrieval-augmented generation system for Codeforces that uses public Codeforces API telemetry directly. It converts rating history, verdicts, problem tags, and problem-attempt metadata into cited evidence, then generates schema-validated improvement plans. No vector database, embedding model, or source-code retrieval is required. The repository includes a FastAPI backend, an MCP server, and a Streamlit dashboard.

## Live Demo

**[https://codeforces.streamlit.app/](https://codeforces.streamlit.app/)** — try the dashboard instantly (uses bundled `tourist` fixture data by default).

## What It Does

- Ingests live Codeforces data or deterministic offline fixtures.
- Computes tag-level solved counts, failed attempts, WRONG_ANSWER and TIME_LIMIT_EXCEEDED ratios, and average solved ratings.
- Computes rating-bucket progression and detects recent rating plateaus.
- Retrieves telemetry evidence for recent attempts, weak tags, and rating-gap problems.
- Filters retrieval by tag, problem rating, verdict, evidence type, and date.
- Returns evidence-cited recommendations tied to contest and submission IDs.
- Builds improvement plans from the selected handle's real rating and submission data, falling back to the live API when no fixture exists.
- Instructs the LLM to analyze telemetry only, because the Codeforces API does not expose submission source code.
- Evaluates retrieval quality, citation accuracy, schema validity, and rating prediction error.
- Exposes the same pipeline through REST, MCP, and a Streamlit dashboard.

## Architecture

```mermaid
flowchart TB
    subgraph Ingestion["Codeforces Data"]
        CF_API["Codeforces API\n(user.rating, user.status, problemset)"]
        FIXTURES["Offline Fixtures\n(JSONL, deterministic)"]
        MONGO["MongoDB\n(API cache, 24h TTL)"]
    end

    subgraph Telemetry["Telemetry Aggregation"]
        TAG_STATS["Tag Stats\n(solved, failed, WA/TLE ratios)"]
        BUCKETS["Rating Buckets\n(progression, plateau detection)"]
        EVIDENCE["Evidence Builder\n(recent attempts, weak tags, rating gaps)"]
    end

    subgraph RAG["RAG Engine (FastAPI)"]
        RETRIEVE["Telemetry Retrieval"]
        FILTER["Metadata Filters\n(tag, rating, verdict, date)"]
        RERANK["Lexical Telemetry Rerank"]
        CONTEXT["Bounded Context Assembly"]
        GENERATE["Grounded Generation\n(Pydantic validation)"]
    end

    subgraph Eval["Evaluation & Observability"]
        METRICS["Recall@K, nDCG\nCitation/Schema Checks\nMAE/RMSE"]
        LATENCY["Retrieval Latency\nEvidence Counts"]
    end

    subgraph Dashboard["Streamlit Dashboard"]
        TRAJ["Rating Trajectory"]
        WEAK["Weak Tags and Verdicts"]
        REC["Evidence and Citations"]
        SYS["System Stats"]
    end

    subgraph MCP["MCP Layer (Express + SSE)"]
        TOOLS["retrieve_code_chunks\ngenerate_improvement_plan\nanalyze_rating_trajectory"]
        SSE["SSE Transport\n/health, /sse, /messages"]
    end

    CF_API --> MONGO
    CF_API --> TAG_STATS
    FIXTURES --> TAG_STATS
    TAG_STATS --> BUCKETS
    BUCKETS --> EVIDENCE

    EVIDENCE --> RETRIEVE
    RETRIEVE --> FILTER
    FILTER --> RERANK
    RERANK --> CONTEXT
    CONTEXT --> GENERATE
    GENERATE --> METRICS

    RETRIEVE --> TRAJ
    RETRIEVE --> WEAK
    RETRIEVE --> REC
    METRICS --> SYS

    GENERATE --> TOOLS
    MONGO --> TOOLS
    TOOLS --> SSE
```

## Key Features

| Feature | Description |
|---------|-------------|
| Tag weakness analysis | Solved counts, failed attempts, WA/TLE ratios, and average solved rating per tag |
| Rating progression | Rating-bucket progression and recent plateau detection |
| Telemetry retrieval | Recent attempts, weak-tag matches, rating-gap examples, and rating progression |
| Lightweight reranking | Lexical, tag, and verdict scoring without an ML reranker |
| Metadata filtering | Tag, problem rating range, verdict, evidence type, and contest/date window |
| Schema-validated output | Pydantic v2 models for `ImprovementPlan` and `RatingAnalysis` |
| Evidence citations | Recommendations reference contest IDs, submission IDs, and evidence excerpts |
| No code hallucination | Prompts explicitly state that source code is unavailable from the API |
| Evaluation harness | Recall@K, precision, nDCG, MRR, citation accuracy, schema validity, MAE/RMSE |
| Observability | Retrieval latency and evidence counts |
| Multiple interfaces | REST API, MCP tools, Streamlit dashboard, and a CLI |
| Offline-first demos | JSONL fixtures for deterministic local runs |

## Quick Start

### Prerequisites

- Docker Engine with Docker Compose v2
- Optional: Node.js 20+ and Python 3.11+ for local development

### 1. Clone and Configure

```bash
git clone https://github.com/PGV17/codeforces-mcp-server.git
cd codeforces-mcp-server
cp .env.example .env
```

### 2. Launch the Stack

```bash
docker compose up --build -d
```

The stack no longer downloads embedding or reranker models, so the RAG and dashboard images build quickly.

| Service | URL | Purpose |
|---------|-----|---------|
| Dashboard | http://localhost:8501 | Streamlit UI |
| MCP server | http://localhost:8080 | SSE endpoint and health check |
| RAG API | http://localhost:8001 | FastAPI REST endpoints |
| MongoDB | localhost:27018 | API cache (host access; internal port 27017) |

### 3. Ingest Demo Data

The fixture load uses the bundled `tourist` data and does not call the Codeforces API:

```bash
docker compose exec rag-api python -m ai.ingest.cli tourist --mode fixture
```

For live data, source code is not available from the public Codeforces API. Live mode therefore builds a rating, verdict, and tag telemetry summary without indexing.

```bash
docker compose exec rag-api python -m ai.ingest.cli <handle> --mode live --max-submissions 200
```

### 4. Open the Dashboard

**Local:** Open http://localhost:8501 and enter a handle, or use `tourist` after loading the fixture data.  
**Live:** https://codeforces.streamlit.app/ — no local setup required.

If a handle has no bundled fixture, plan generation automatically falls back to the live Codeforces API.

### 5. Verify the Stack

```bash
curl http://localhost:8001/health
curl http://localhost:8080/health
curl http://localhost:8001/stats/tourist
```

## REST API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/retrieve` | Retrieve telemetry evidence with optional filters |
| POST | `/generate-plan` | Generate a schema-validated, cited plan |
| POST | `/analyze-rating` | Analyze rating trajectory |
| GET | `/analyze-rating/{handle}` | Convenience GET variant |
| POST | `/ingest/{handle}` | Build an ingestion/telemetry summary for a handle |
| GET | `/stats/{handle}` | Telemetry statistics for a handle |
| GET | `/health` | Service health |

## Local Development

### TypeScript MCP Server

```bash
npm install
npm run dev          # Hot reload with tsx
npm run build        # Compile to dist/
npm run lint         # ESLint
npm run typecheck    # tsc --noEmit
```

### Python RAG API and Dashboard

The Docker stack can provide MongoDB while the Python services run locally. Compose exposes MongoDB on host port `27018` to avoid collisions with a local MongoDB on `27017`, so keep `MONGODB_URI=mongodb://localhost:27018/codeforces` in `.env`.

```bash
docker compose up -d mongodb

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Offline fixture ingestion summary
python -m ai.ingest.cli tourist --mode fixture

# RAG API
uvicorn ai.rag.api:app --reload --port 8001

# Dashboard
streamlit run dashboard/app.py --server.port 8501

# Evaluation
python -m ai.rag.eval tourist
```

Dependency sets are split by service:

- `requirements-core.txt`: shared RAG and dashboard dependencies
- `requirements-rag.txt`: RAG API image dependencies
- `requirements-dashboard.txt`: dashboard image dependencies
- `requirements-mcp.txt`: Python predictor dependency for the MCP image
- `requirements.txt`: full local development set

## MCP Tools

The server exposes the Model Context Protocol over SSE at `http://localhost:8080/sse`. For Claude Desktop or another MCP client, use an SSE bridge such as `mcp-remote`:

```json
{
  "mcpServers": {
    "codeforces": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:8080/sse"]
    }
  }
}
```

Available tools:

| Tool | Description |
|------|-------------|
| `get_user_info` | User profile, cached for 24 hours |
| `get_user_submissions` | Recent submissions with verdicts |
| `get_user_rating` | Rating history, cached for 24 hours |
| `get_contest_list` | Recent contests |
| `get_contest_standings` | Contest standings |
| `get_problems` | Problemset entries, optionally filtered by tags |
| `predict_future_rating` | Rating prediction with TensorFlow when available, otherwise linear extrapolation |
| `retrieve_code_chunks` | Retrieve recent attempts, weak tags, rating gaps, and rating progression |
| `generate_improvement_plan` | Full RAG pipeline returning a cited plan |
| `analyze_rating_trajectory` | Structured rating analytics |

## Sample Output

The default `mock` provider is data-driven. It fetches the requested handle and builds the diagnosis and recommendations from that handle's rating history and submission metadata. The abridged response below uses the bundled `tourist` fixture; live handles produce the same schema from their own API data.

```json
{
  "handle": "tourist",
  "diagnosis": {
    "ratingTrend": "improving",
    "volatility": "low",
    "currentRating": 3842,
    "maxRating": 3842,
    "totalContests": 10,
    "majorDrops": [],
    "majorGains": [],
    "weakTags": [
      {
        "tag": "data structures",
        "count": 1,
        "failedSubmissions": 1,
        "attemptedProblems": 1,
        "avgRating": 2400
      },
      {
        "tag": "bitmask",
        "count": 1,
        "failedSubmissions": 1,
        "attemptedProblems": 1,
        "avgRating": 2800
      }
    ],
    "failurePatterns": {
      "edge_case_single": 2,
      "complexity_or_io": 1
    },
    "verdictDistribution": {
      "OK": 5,
      "WRONG_ANSWER": 1,
      "TIME_LIMIT_EXCEEDED": 1
    }
  },
  "recommendations": [
    {
      "priority": "high",
      "tag": "data structures",
      "issueSummary": "1 failed submission across 1 attempted problem at average rating 2400. Most common verdicts: WRONG_ANSWER (1).",
      "practiceProblems": [
        {
          "contestId": 1890,
          "index": "D",
          "name": "Segment Tree Beats",
          "rating": 2400,
          "tags": ["data structures", "segment tree"],
          "reason": "Revisit this data structures problem (WRONG_ANSWER) and fix the failed implementation.",
          "url": "https://codeforces.com/problemset/problem/1890/D"
        }
      ],
      "refactoredPatterns": [],
      "citations": [
        {
          "chunkId": "tourist_recent_123456792",
          "contestId": 1890,
          "submissionId": 123456792,
          "problemIndex": "D",
          "problemName": "Segment Tree Beats",
          "problemRating": 2400,
          "verdict": "WRONG_ANSWER",
          "quote": "Recent Codeforces problem attempt (failed attempt): contest 1890, problem D 'Segment Tree Beats', rating 2400, tags: data structures, segment tree. Verdict: WRONG_ANSWER. Submission ID: 123456792."
        }
      ]
    }
  ],
  "citations": [
    {
      "chunkId": "tourist_weak_tag_data_structures",
      "contestId": 1890,
      "submissionId": 123456792,
      "problemIndex": "D",
      "problemName": "Segment Tree Beats",
      "problemRating": 2400,
      "verdict": "WRONG_ANSWER",
      "quote": "Telemetry weak-tag evidence for 'data structures': solved 1 problem(s), 1 failed attempt(s) across 2 attempted problem(s). Average solved rating 2400. Struggled examples: 1890D 'Segment Tree Beats' (rating 2400, WRONG_ANSWER)."
    }
  ],
  "generatedAt": "2026-12-04T00:00:00Z",
  "modelVersion": "rag-v1-telemetry",
  "totalChunksAnalyzed": 8,
  "retrievalStats": {
    "chunksRetrieved": 8,
    "chunksUsed": 8,
    "generationTimeMs": 324.0,
    "llmProvider": "mock",
    "dataMode": "fixture",
    "ratingRecords": 10,
    "submissions": 7
  }
}
```

## Evaluation

The bundled evaluation fixture contains six retrieval queries, ten rating records, and seven submissions. Run it with:

```bash
docker compose exec rag-api python -m ai.rag.eval tourist
```

| Metric | Fixture result |
|--------|----------------|
| Recall@5 | 0.667 |
| nDCG@10 | 0.585 |
| MRR | 0.583 |
| Citation accuracy | 1.00 |
| Schema validity | true |
| Rating MAE | 4.0 |
| Baseline MAE | 3.7 |
| Predictions within +/-50 | 100% |

These are fixture smoke-test numbers, not benchmark results. Run the evaluation with live data to measure a real handle.

## Deployment

### Streamlit Cloud (Dashboard Only)

The dashboard runs standalone on Streamlit Community Cloud — no separate RAG API or MongoDB needed for demo/fixture mode:

```bash
# Repository: https://github.com/PGV17/codeforces-mcp-server
# Main file: dashboard/app.py
# Python version: 3.11
# Requirements: requirements-dashboard.txt (includes core deps)
```

Live: https://codeforces.streamlit.app/

### Docker Compose on a VM

Docker Compose is the tested deployment path for the full stack (MCP + RAG API + Dashboard + MongoDB). Start on a Linux host with:

```bash
docker compose up --build -d
docker compose exec rag-api python -m ai.ingest.cli tourist --mode fixture
```

Persistent Docker volumes hold MongoDB data. Telemetry evidence is built on demand from Codeforces data or bundled fixtures, so there is no vector index, BM25 index, or model cache to persist.

### Render, Railway, and Similar Platforms

Render and Railway are application platforms. They run individual containers, not a complete `docker-compose.yml`. Deploy the services separately:

- MCP server: `Dockerfile`, port `8080`
- RAG API: `Dockerfile.rag`, port `8001`
- Dashboard: `Dockerfile.dashboard`, port `8501`
- MongoDB: use MongoDB Atlas or another managed instance

Set the same environment variables described below. Point `MONGODB_URI` at the managed service, and set `RAG_API_URL` to the internal RAG API URL for both the MCP server and dashboard. No model download is required at startup.

### Key Environment Variables

See `.env.example` for the complete list.

```bash
MONGODB_URI=mongodb://localhost:27018/codeforces
RAG_API_URL=http://localhost:8001

INGEST_MODE=fixture
MAX_SUBMISSIONS=500
RETRIEVAL_TOP_K=20
RERANK_TOP_K=8
TELEMETRY_CACHE_TTL_SECONDS=30
LLM_PROVIDER=mock
```

For a real LLM, set `LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama` and provide the matching credentials or host. The default `mock` provider is data-driven and requires no external LLM API key.

### Production Checklist

- Replace the default CORS wildcard in `ai/rag/api.py` with trusted origins.
- Use authentication for public MCP and REST endpoints.
- Set `LLM_PROVIDER` and provider credentials if real generation is required.
- Use managed MongoDB or a persistent MongoDB volume.
- Respect Codeforces API rate limits when using live mode.

## Project Structure

```
codeforces-mcp-server/
├── docker-compose.yml            # Four-service local stack
├── Dockerfile                    # MCP server (Node)
├── Dockerfile.rag                # RAG API (Python)
├── Dockerfile.dashboard          # Dashboard (Streamlit)
├── .env.example                  # Configuration template
├── .dockerignore                 # Build context exclusions
├── MIGRATION.md                  # Version migration notes
├── package.json                  # Node dependencies and scripts
├── requirements.txt              # Full local development dependencies
├── requirements-core.txt         # Shared Python dependencies
├── requirements-rag.txt          # RAG API image dependencies
├── requirements-dashboard.txt    # Dashboard image dependencies
├── requirements-mcp.txt          # MCP image Python dependency
├── tsconfig.json                 # TypeScript configuration
├── src/
│   ├── index.ts                  # Express and MCP SSE server
│   ├── db.ts                     # MongoDB cache models
│   ├── tools/                    # MCP tool implementations
│   └── validation/               # Zod schemas
├── ai/
│   ├── predict.py                # Rating predictor with linear fallback
│   ├── ingest/
│   │   ├── fetch.py              # Codeforces API and fixtures
│   │   ├── chunker.py            # Fixture-only tree-sitter chunking
│   │   ├── patterns.py           # Fixture-only failure pattern detection
│   │   └── cli.py                # Ingestion/telemetry summary CLI
│   ├── rag/
│   │   ├── retrieve.py           # Telemetry aggregation, evidence, filters
│   │   ├── rerank.py             # Lexical telemetry reranking
│   │   ├── context.py            # Bounded context and citations
│   │   ├── generate.py           # Schema-validated generation
│   │   ├── schemas.py            # Pydantic models
│   │   ├── api.py                # FastAPI endpoints
│   │   └── eval.py               # Evaluation harness
│   └── fixtures/                 # Offline JSONL and source fixtures
└── dashboard/
    ├── app.py                    # Streamlit application
    └── __init__.py
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | TypeScript (MCP), Python (RAG and dashboard) |
| MCP transport | SSE via Express |
| Cache | MongoDB with Mongoose, 24-hour TTL |
| Retrieval | Direct Codeforces API telemetry |
| Reranker | Lightweight lexical/tag/verdict scoring |
| Code parsing | tree-sitter (fixture-only ingestion summary) |
| Schema validation | Pydantic v2 and Zod |
| Web framework | FastAPI and Express |
| Dashboard | Streamlit and Plotly |
| Rating prediction | TensorFlow/Keras when installed, linear fallback otherwise |
| Containerization | Docker and Docker Compose |
