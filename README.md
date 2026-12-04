# Codeforces Rating Trajectory & Contest-Code Improvement RAG System

A retrieval-augmented generation (RAG) system for Codeforces. It ingests rating history and contest submissions, splits source code with a tree-sitter parser, retrieves relevant code chunks with hybrid search, and generates cited improvement plans validated by Pydantic schemas. The repository includes a FastAPI RAG backend, an MCP server, and a Streamlit dashboard.

## What It Does

- Ingests live Codeforces data or deterministic offline fixtures.
- Chunks code by functions, methods, classes, and logical blocks instead of fixed character windows.
- Detects likely failure patterns such as off-by-one errors, integer overflow, complexity mismatches, and state bugs.
- Combines BM25, CodeBERT embeddings, reciprocal rank fusion, and cross-encoder reranking.
- Filters retrieval by tag, problem rating, verdict, chunk type, and date.
- Returns source-cited recommendations tied to contest and submission IDs.
- Builds improvement plans from the selected handle's real rating and submission data, falling back to the live API when no fixture exists.
- Evaluates retrieval quality, citation accuracy, schema validity, and rating prediction error.
- Exposes the same pipeline through REST, MCP, and a Streamlit dashboard.

## Architecture

```mermaid
flowchart TB
    subgraph Ingestion["Ingestion Pipeline"]
        CF_API["Codeforces API\n(user.rating, user.status)"]
        FIXTURES["Offline Fixtures\n(JSONL, deterministic)"]
        CHUNKER["Structure-Aware Chunker\n(tree-sitter AST)"]
        ENRICH["Metadata Enrichment\n(tags, rating, verdict, patterns)"]
    end

    subgraph Storage["Storage Layer"]
        MONGO["MongoDB\n(API cache, 24h TTL)"]
        VECTOR["ChromaDB\n(CodeBERT embeddings)"]
        BM25["BM25 Index\n(rank-bm25)"]
    end

    subgraph RAG["RAG Engine (FastAPI)"]
        RETRIEVE["Hybrid Retrieval\n(BM25 + Dense + RRF)"]
        FILTER["Metadata Filters\n(tag, rating, verdict, date)"]
        RERANK["Cross-Encoder Rerank"]
        CONTEXT["Bounded Context Assembly"]
        GENERATE["Grounded Generation\n(Pydantic validation)"]
    end

    subgraph Eval["Evaluation & Observability"]
        METRICS["Recall@K, nDCG\nCitation/Schema Checks\nMAE/RMSE"]
        LATENCY["Stage Latency\nCache Hit/Miss\nToken/Cost"]
    end

    subgraph Dashboard["Streamlit Dashboard"]
        TRAJ["Rating Trajectory"]
        WEAK["Weak Tags and Verdicts"]
        REC["Retrieved Chunks and Citations"]
        SYS["System Stats"]
    end

    subgraph MCP["MCP Layer (Express + SSE)"]
        TOOLS["retrieve_code_chunks\ngenerate_improvement_plan\nanalyze_rating_trajectory"]
        SSE["SSE Transport\n/health, /sse, /messages"]
    end

    CF_API --> CHUNKER
    FIXTURES --> CHUNKER
    CHUNKER --> ENRICH
    ENRICH --> MONGO
    ENRICH --> VECTOR
    ENRICH --> BM25

    MONGO --> RETRIEVE
    VECTOR --> RETRIEVE
    BM25 --> RETRIEVE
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
| Structure-aware chunking | tree-sitter splits code by functions, methods, classes, and blocks |
| Failure pattern detection | Heuristics for off-by-one, overflow, TLE/MLE, complexity mismatch, and state bugs |
| Hybrid retrieval | BM25 plus CodeBERT embeddings, reciprocal rank fusion, and cross-encoder reranking |
| Metadata filtering | Tag, problem rating range, verdict, chunk type, and contest/date window |
| Schema-validated output | Pydantic v2 models for `ImprovementPlan` and `RatingAnalysis` |
| Source citations | Recommendations reference contest IDs, submission IDs, and exact chunks |
| Evaluation harness | Recall@K, precision, nDCG, MRR, citation accuracy, schema validity, MAE/RMSE |
| Observability | Per-stage latency, cache hit/miss, token usage, and cost fields |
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

The first build downloads the CodeBERT embedding model and the cross-encoder reranker, so it can take several minutes.

| Service | URL | Purpose |
|---------|-----|---------|
| Dashboard | http://localhost:8501 | Streamlit UI |
| MCP server | http://localhost:8080 | SSE endpoint and health check |
| RAG API | http://localhost:8001 | FastAPI REST endpoints |
| ChromaDB | http://localhost:8000 | Vector database |
| MongoDB | localhost:27018 | API cache (host access; internal port 27017) |

### 3. Ingest Demo Data

The fixture load uses the bundled `tourist` data and does not call the Codeforces API:

```bash
docker compose exec rag-api python -m ai.ingest.cli tourist --mode fixture
```

For live data, source code is not available from the public Codeforces API. Live mode therefore indexes rating and submission metadata, while the fixture mode is the complete code-chunk demo.

```bash
docker compose exec rag-api python -m ai.ingest.cli <handle> --mode live --max-submissions 200
```

### 4. Open the Dashboard

Open http://localhost:8501 and enter a handle, or use `tourist` after loading the fixture data. If a handle has no bundled fixture, plan generation automatically falls back to the live Codeforces API.

### 5. Verify the Stack

```bash
curl http://localhost:8001/health
curl http://localhost:8080/health
curl http://localhost:8001/stats/tourist
```

## REST API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/retrieve` | Hybrid retrieval with optional filters |
| POST | `/generate-plan` | Generate a schema-validated, cited plan |
| POST | `/analyze-rating` | Analyze rating trajectory |
| GET | `/analyze-rating/{handle}` | Convenience GET variant |
| POST | `/ingest/{handle}` | Run ingestion for a handle |
| GET | `/stats/{handle}` | Collection statistics for a handle |
| GET | `/health` | Service and model health |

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

The Docker stack can provide MongoDB and ChromaDB while the Python services run locally. Compose exposes MongoDB on host port `27018` to avoid collisions with a local MongoDB on `27017`, so keep `MONGODB_URI=mongodb://localhost:27018/codeforces` in `.env`.

```bash
docker compose up -d mongodb chromadb

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Offline fixture ingestion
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
| `retrieve_code_chunks` | Hybrid search over ingested code chunks |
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
          "chunkId": "tourist_123456792_method_Node_13",
          "contestId": 1890,
          "submissionId": 123456792,
          "problemIndex": "D",
          "problemName": "Segment Tree Beats",
          "problemRating": 2400,
          "verdict": "WRONG_ANSWER",
          "quote": "method: Node | in Node | [cpp] | tags: data structures, segment tree | rating: 2400 | verdict: WRONG_ANSWER\nNode(): max1(0), max2(-1), cnt_max(0), sum(0), lazy(0) {}"
        }
      ]
    }
  ],
  "citations": [
    {
      "chunkId": "tourist_123456792_method_Node_13",
      "contestId": 1890,
      "submissionId": 123456792,
      "problemIndex": "D",
      "problemName": "Segment Tree Beats",
      "problemRating": 2400,
      "verdict": "WRONG_ANSWER",
      "quote": "method: Node | in Node | [cpp] | tags: data structures, segment tree | rating: 2400 | verdict: WRONG_ANSWER"
    }
  ],
  "generatedAt": "2026-12-04T00:00:00Z",
  "modelVersion": "rag-v1-data",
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
| Recall@5 | 0.500 |
| nDCG@10 | 0.517 |
| MRR | 0.433 |
| Citation accuracy | 1.00 |
| Schema validity | true |
| Rating MAE | 3.9 |
| Baseline MAE | 3.7 |
| Predictions within +/-50 | 100% |

These are fixture smoke-test numbers, not benchmark results. Run the evaluation after live ingestion to measure a real collection.

## Deployment

### Docker Compose on a VM

Docker Compose is the tested deployment path. Start the stack on a Linux host with:

```bash
docker compose up --build -d
docker compose exec rag-api python -m ai.ingest.cli tourist --mode fixture
```

Persistent Docker volumes hold MongoDB and ChromaDB data. The BM25 index is written to the bind-mounted `bm25_index` directory so it is shared by the RAG API and dashboard containers.

### Render, Railway, and Similar Platforms

Render and Railway are application platforms. They run individual containers, not a complete `docker-compose.yml`. Deploy the services separately:

- MCP server: `Dockerfile`, port `8080`
- RAG API: `Dockerfile.rag`, port `8001`
- Dashboard: `Dockerfile.dashboard`, port `8501`
- ChromaDB: use the official `chromadb/chroma` image with a persistent volume
- MongoDB: use MongoDB Atlas or another managed instance

Set the same environment variables described below. Point `CHROMA_HOST` and `MONGODB_URI` at the managed services, and set `RAG_API_URL` to the internal RAG API URL for both the MCP server and dashboard. Attach a persistent disk to the RAG API for `/app/bm25_index` and model cache storage. The first startup downloads CodeBERT and the reranker, so choose an instance with enough memory and disk.

### Key Environment Variables

See `.env.example` for the complete list.

```bash
MONGODB_URI=mongodb://localhost:27018/codeforces
CHROMA_HOST=localhost
CHROMA_PORT=8000
RAG_API_URL=http://localhost:8001

EMBEDDING_MODEL=microsoft/codebert-base
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
EMBEDDING_DEVICE=cpu
HF_HOME=/models

INGEST_MODE=fixture
LLM_PROVIDER=mock
BM25_INDEX_DIR=./bm25_index
```

For a real LLM, set `LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama` and provide the matching credentials or host. The default `mock` provider is data-driven and requires no external LLM API key.

### Production Checklist

- Replace the default CORS wildcard in `ai/rag/api.py` with trusted origins.
- Use authentication for public MCP and REST endpoints.
- Set `LLM_PROVIDER` and provider credentials if real generation is required.
- Use managed MongoDB and a persistent ChromaDB volume.
- Back up `bm25_index` or rebuild it from ingestion data after deployment.

## Project Structure

```
codeforces-mcp-server/
├── docker-compose.yml            # Five-service local stack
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
│   │   ├── chunker.py            # tree-sitter chunking
│   │   ├── patterns.py           # Failure pattern detection
│   │   ├── embed.py              # CodeBERT embeddings
│   │   ├── index.py              # ChromaDB and BM25 indexing
│   │   └── cli.py                # Ingestion CLI
│   ├── rag/
│   │   ├── retrieve.py           # Hybrid search and filters
│   │   ├── rerank.py             # Cross-encoder reranking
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
| Vector database | ChromaDB 1.5.9 |
| Lexical search | rank-bm25 |
| Embeddings | SentenceTransformers with `microsoft/codebert-base` |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Code parsing | tree-sitter |
| Schema validation | Pydantic v2 and Zod |
| Web framework | FastAPI and Express |
| Dashboard | Streamlit and Plotly |
| Rating prediction | TensorFlow/Keras when installed, linear fallback otherwise |
| Containerization | Docker and Docker Compose |
