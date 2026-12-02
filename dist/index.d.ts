#!/usr/bin/env node
/**
 * Codeforces AI Analytics Server � src/index.ts
 *
 * Architecture:
 *  � Express HTTP server (port 8080 for Google Cloud Run)
 *  � MCP protocol delivered via SSEServerTransport (/sse + /messages)
 *  � MongoDB caching via Mongoose (24-hour TTL)
 *  � TensorFlow rating prediction via Python child_process
 *  � RAG integration via FastAPI backend
 */
import "dotenv/config";
