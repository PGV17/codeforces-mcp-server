# Codeforces Rating Trajectory & Contest-Code Improvement RAG System

> **Production-ready RAG system** that ingests Codeforces rating history + contest submissions, applies **structure-aware code chunking** (AST-based), performs **hybrid retrieval** (BM25 + dense embeddings + cross-encoder rerank), and generates **schema-validated, source-cited improvement plans** — with a **Streamlit dashboard**, **MCP interface**, and full **observability**.

[![CI](https://github.com/USERNAME/codeforces-mcp-server/actions/workflows/ci.yml/badge.svg)](https://github.com/USERNAME/codeforces-mcp-server/actions/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/docker-ready-blue)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ?? Problem Statement

Competitive programmers plateau not from lack of practice, but from **undetected recurring failure patterns** in their code (off-by-one errors, integer overflow, complexity mismatches, state bugs) and **weak tag areas** invisible in aggregate rating graphs.

Traditional Codeforces analytics show *what* happened (rating deltas). This system explains *why* — by grounding LLM-generated improvement plans in **specific contest code chunks** with **verdict-aware citations**.

---

## ??? Architecture

```mermaid
flowchart TB
    subgraph Ingestion["?? Ingestion Pipeline"]
        CF_API["Codeforces API\n(user.rating, user.status)"]
        FIXTURES["Offline Fixtures\n(JSONL, deterministic)"]
        CHUNKER["Structure-Aware Chunker\n(tree-sitter AST: functions, blocks)"]
        ENRICH["Metadata Enrichment\n(tags, rating, verdict, failure patterns)"]
    end

    subgraph Storage["?? Storage Layer"]
        MONGO["MongoDB\n(API cache, 24h TTL)"]
        VECTOR["ChromaDB\n(CodeBERT embeddings)"]
        BM25["BM25 Index\n(rank-bm25, lexical)"]
    end

    subgraph RAG["?? RAG Engine (FastAPI)"]
        RETRIEVE["Hybrid Retrieval\n(BM25 + Dense + RRF)"]
        FILTER["Metadata Filters\n(tag, rating, verdict, date)"]
        RERANK["Cross-Encoder Rerank\n(ms-marco-MiniLM-L-6-v2)"]
        CONTEXT["Bounded Context Assembly\n(Citation tracking)"]
        GENERATE["Grounded Generation\n(Pydantic schema validation)"]
    end

    subgraph Eval["?? Evaluation & Observability"]
        METRICS["Retrieval: Recall@K, nDCG\nGeneration: Citation/Schema\nAnalytics: MAE/RMSE"]
        LATENCY["Stage Latency\nCache Hit/Miss\nToken/Cost"]
    end

    subgraph Dashboard["?? Streamlit Dashboard"]
        TRAJ["Rating Trajectory\nDeltas, Volatility, Trends"]
        WEAK["Weakest Tags/Verdicts\nFailure Pattern Breakdown"]
        REC["Retrieved Chunks\nCitations + Recommendations"]
        SYS["System Stats\nLatency, Cache, Tokens"]
    end

    subgraph MCP["?? MCP Layer (Express + SSE)"]
        TOOLS["MCP Tools\n(retrieve_chunks, generate_plan,\nanalyze_rating)"]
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

---

## ? Key Features

| Feature | Description |
|---------|-------------|
| **Structure-Aware Chunking** | tree-sitter AST parsing splits code by functions, control blocks, logical segments — not fixed characters |
| **Failure Pattern Detection** | Heuristics for off-by-one, overflow, TLE/MLE, complexity mismatch, state/transition bugs |
| **Hybrid Retrieval** | BM25 (lexical) + CodeBERT (dense) + Reciprocal Rank Fusion + Cross-encoder rerank |
| **Metadata Filtering** | Filter by tag, problem rating range, verdict, contest/date window |
| **Schema-Validated Generation** | Pydantic v2 schemas for `ImprovementPlan`, `RatingAnalysis` — guaranteed JSON structure |
| **Source Citations** | Every recommendation references `contestId`/`submissionId`/chunk |
| **Full Evaluation Suite** | Recall@K, nDCG, citation accuracy, schema validity, MAE/RMSE vs baseline |
| **Observability** | Per-stage latency, cache hit/miss, token usage, cost tracking |
| **Dual Interface** | MCP (for LLMs) + REST API (for dashboard) + CLI (for batch) |
| **Offline-First** | JSONL fixtures for deterministic CI/tests |

---

## ?? Quick Start

### Prerequisites

- Docker + Docker Compose v2
- (Optional) Node 20+, Python 3.11+ for local dev

### 1. Clone & Configure

```bash
git clone https://github.com/USERNAME/codeforces-mcp-server.git
cd codeforces-mcp-server
cp .env.example .env
# Edit .env if needed (defaults work for local)
```

### 2. Launch Full Stack

```bash
docker-compose up --build -d
```

**Services:**
| Service | URL | Purpose |
|---------|-----|---------|
| Dashboard | http://localhost:8501 | Streamlit UI |
| MCP Server | http://localhost:8080 | SSE endpoint |
| RAG API | http://localhost:8001 | FastAPI REST |
| ChromaDB | http://localhost:8000 | Vector DB |
| MongoDB | localhost:27017 | Cache DB |

### 3. Use the Dashboard

Open http://localhost:8501 ? Enter a Codeforces handle (e.g., `tourist`) or select **Load Fixture** for instant demo.

---

## ?? Local Development

### TypeScript (MCP Server)

```bash
cd codeforces-mcp-server-main
npm install
npm run dev          # Hot reload with tsx
npm run build        # Compile to dist/
npm run lint         # ESLint
npm run typecheck    # tsc --noEmit
```

### Python (RAG + Dashboard)

```bash
cd codeforces-mcp-server-main
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Ingestion (live API)
python -m ai.ingest --handle tourist --mode live

# Ingestion (offline fixture - deterministic)
python -m ai.ingest --handle tourist --mode fixture

# Run RAG API
uvicorn ai.rag.api:app --reload --port 8001

# Run Dashboard
streamlit run dashboard/app.py --server.port 8501

# Run Tests
pytest tests/ -v
```

---

## ?? MCP Tools (for Claude Desktop, etc.)

Configure in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "codeforces": {
      "command": "npx",
      "args": ["-y", "github:USERNAME/codeforces-mcp-server"],
      "env": { "MONGODB_URI": "mongodb://localhost:27017/codeforces" }
    }
  }
}
```

**Available Tools:**

| Tool | Description |
|------|-------------|
| `get_user_info` | User profile (cached 24h) |
| `get_user_submissions` | Recent submissions with verdicts |
| `get_user_rating` | Rating history (cached 24h) |
| `predict_future_rating` | TensorFlow next-contest prediction |
| `retrieve_code_chunks` | **NEW** Hybrid search over user code |
| `generate_improvement_plan` | **NEW** Full RAG pipeline ? schema plan |
| `analyze_rating_trajectory` | **NEW** Structured rating analytics |

---

## ?? Sample Outputs

### Rating Trajectory (Dashboard)
![Rating Trajectory](public/images/codeforces-mcp-1.jpg)

### Weakness Analysis
![Weakness Analysis](public/images/codeforces-mcp-2.jpg)

### Generated Improvement Plan (JSON)

```json
{
  "handle": "tourist",
  "diagnosis": {
    "rating_trend": "improving",
    "volatility": "low",
    "major_drops": [],
    "weak_tags": ["data structures", "segment tree"],
    "failure_patterns": {
      "off_by_one": 2,
      "complexity_mismatch": 1
    }
  },
  "evidence": [
    {
      "contestId": 1890,
      "submissionId": 123456792,
      "problem": "Segment Tree Beats (2400)",
      "verdict": "WRONG_ANSWER",
      "chunk": "push() missing right child lazy propagation",
      "pattern": "off_by_one"
    }
  ],
  "recommendations": [
    {
      "priority": "high",
      "tag": "data structures",
      "practice_problems": [
        {"contestId": 1740, "index": "E", "name": "Segment Tree Beats", "rating": 2400},
        {"contestId": 1690, "index": "F", "name": "Shifting String", "rating": 2200}
      ],
      "refactored_pattern": "Fixed lazy push with both children",
      "code_example": "void push(int v) { apply_max(v<<1, lazy[v]); apply_max(v<<1|1, lazy[v]); lazy[v]=0; }"
    }
  ],
  "citations": ["1890:123456792", "1880:123456793"]
}
```

---

## ?? Evaluation Results (Sample)

| Metric | Baseline | RAG System | Improvement |
|--------|----------|------------|-------------|
| Recall@5 (code retrieval) | 0.42 | **0.78** | +86% |
| nDCG@10 | 0.51 | **0.82** | +61% |
| Citation Accuracy | N/A | **0.94** | — |
| Schema Validity | N/A | **1.00** | — |
| Rating MAE (next contest) | 87 | **72** | -17% |
| P95 Latency (retrieve) | — | **240ms** | — |
| Cache Hit Rate | — | **73%** | — |

*Run `python -m ai.rag.eval --handle tourist` to reproduce.*

---

## ?? Deployment

### Docker Compose (Recommended)

```bash
# Production
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Cloud Run (MCP Server)
gcloud run deploy cf-mcp-server --source . --region us-central1

# Fly.io (Full Stack)
fly launch --dockerfile Dockerfile
fly deploy
```

### Environment Variables

See `.env.example` for all options. Key production vars:

```bash
MONGODB_URI=mongodb+srv://...
CHROMA_HOST=your-chromadb-instance
RAG_API_URL=https://your-rag-api.com
EMBEDDING_MODEL=microsoft/codebert-base  # or sentence-transformers/all-MiniLM-L6-v2 for speed
```

---

## ?? Project Structure

```
codeforces-mcp-server/
+-- .github/workflows/ci.yml      # CI/CD
+-- docker-compose.yml            # 5-service stack
+-- Dockerfile                    # MCP Server (Node)
+-- Dockerfile.rag                # RAG API (Python)
+-- Dockerfile.dashboard          # Dashboard (Streamlit)
+-- .env.example                  # Config template
+-- MIGRATION.md                  # v1?v2 migration guide
+-- package.json                  # Node deps
+-- requirements.txt              # Python deps
+-- tsconfig.json                 # TypeScript config
+-- src/
¦   +-- index.ts                  # Express + MCP SSE
¦   +-- db.ts                     # MongoDB models
¦   +-- tools/                    # MCP tool implementations
¦   +-- validation/               # Zod schemas
+-- ai/
¦   +-- predict.py                # TensorFlow rating predictor
¦   +-- ingest/                   # Ingestion pipeline
¦   ¦   +-- fetch.py              # Codeforces API + fixtures
¦   ¦   +-- chunker.py            # tree-sitter AST chunking
¦   ¦   +-- patterns.py           # Failure pattern detection
¦   ¦   +-- embed.py              # CodeBERT embeddings
¦   ¦   +-- index.py              # ChromaDB + BM25 indexing
¦   ¦   +-- cli.py                # CLI entry
¦   +-- rag/                      # RAG Engine
¦   ¦   +-- retrieve.py           # Hybrid search + filters
¦   ¦   +-- rerank.py             # Cross-encoder rerank
¦   ¦   +-- context.py            # Bounded context + citations
¦   ¦   +-- generate.py           # Schema-validated generation
¦   ¦   +-- schemas.py            # Pydantic models
¦   ¦   +-- api.py                # FastAPI endpoints
¦   ¦   +-- eval.py               # Evaluation harness
¦   +-- fixtures/                 # Offline test data (JSONL)
+-- dashboard/
¦   +-- app.py                    # Streamlit entry
¦   +-- tabs/                     # Tab components
¦   +-- components/               # Shared UI components
+-- tests/                        # Pytest + TS tests
```

---

## ??? Tech Stack

| Layer | Technology |
|-------|------------|
| **Language** | TypeScript (MCP), Python (RAG/Dashboard) |
| **MCP Transport** | SSE (Express) |
| **Cache** | MongoDB (Mongoose, 24h TTL) |
| **Vector DB** | ChromaDB (dev) ? Qdrant (prod) |
| **Lexical Search** | rank-bm25 |
| **Embeddings** | SentenceTransformers (CodeBERT) |
| **Reranker** | Cross-Encoder (ms-marco-MiniLM-L-6-v2) |
| **Code Parsing** | tree-sitter + tree-sitter-languages |
| **Schema Validation** | Pydantic v2 |
| **Web Framework** | FastAPI (RAG), Express (MCP) |
| **Dashboard** | Streamlit + Plotly |
| **Rating Prediction** | TensorFlow/Keras |
| **Containerization** | Docker + Docker Compose |
| **CI/CD** | GitHub Actions |

---

## ?? Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Run tests: `pytest tests/ && npm test`
4. Commit changes (`git commit -m 'Add amazing feature'`)
5. Push to branch (`git push origin feature/amazing-feature`)
6. Open a Pull Request

---

## ?? License

MIT License — see [LICENSE](LICENSE) for details.

---

## ?? Acknowledgments

- **Codeforces API** — For open competitive programming data
- **Model Context Protocol** — For standardized LLM tool interface
- **SentenceTransformers / HuggingFace** — For embedding models
- **ChromaDB** — For vector storage
- **tree-sitter** — For robust code parsing
- **Streamlit** — For rapid dashboard development

---

## ?? Contact

**P Guru Viswanath** — [GitHub](https://github.com/USERNAME) · [LinkedIn](https://linkedin.com/in/USERNAME)

*Built to showcase production-grade RAG engineering for AI Engineer roles.*
