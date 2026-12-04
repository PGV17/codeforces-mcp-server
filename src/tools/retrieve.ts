// src/tools/retrieve.ts
// MCP Tool: retrieve_code_chunks

import { z } from "zod";
import axios, { AxiosInstance } from "axios";
import {
  RetrieveCodeChunksInputSchema,
  RetrieveCodeChunksOutputSchema,
  type RetrieveCodeChunksInput,
  type RetrieveCodeChunksOutput,
} from "../validation/schemas.js";

export interface RetrieveToolDeps {
  ragApiUrl: string;
  httpClient: AxiosInstance;
}

export async function retrieveCodeChunks(
  deps: RetrieveToolDeps,
  input: RetrieveCodeChunksInput
): Promise<RetrieveCodeChunksOutput> {
  // Validate input
  const validatedInput = RetrieveCodeChunksInputSchema.parse(input);
  
  try {
    const response = await deps.httpClient.post<RetrieveCodeChunksOutput>(
      `${deps.ragApiUrl}/retrieve`,
      validatedInput,
      { timeout: 30000 }
    );
    
    // Validate output
    return RetrieveCodeChunksOutputSchema.parse(response.data);
  } catch (error) {
    if (axios.isAxiosError(error)) {
      throw new Error(`RAG API request failed: ${error.message}`);
    }
    throw error;
  }
}

export const retrieveCodeChunksTool = {
  name: "retrieve_code_chunks",
  description: "Retrieve Codeforces telemetry evidence: recent attempts, weak-tag matches, rating-gap examples, and rating-bucket progression",
  inputSchema: {
    type: "object",
    properties: {
      handle: {
        type: "string",
        description: "Codeforces user handle",
      },
      query: {
        type: "string",
        description: "Search query (natural language)",
      },
      topK: {
        type: "number",
        description: "Number of results to return",
        default: 20,
        minimum: 1,
        maximum: 100,
      },
      filters: {
        type: "object",
        description: "Metadata filters",
        properties: {
          tags: {
            type: "array",
            items: { type: "string" },
            description: "Problem tags to filter by",
          },
          minRating: {
            type: "number",
            description: "Minimum problem rating",
            minimum: 800,
            maximum: 3500,
          },
          maxRating: {
            type: "number",
            description: "Maximum problem rating",
            minimum: 800,
            maximum: 3500,
          },
          verdict: {
            type: "string",
            enum: ["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR"],
            description: "Filter by verdict",
          },
          chunkType: {
            type: "string",
            description: "Filter by evidence type (recent_attempt, weak_tag, rating_gap, rating_progress)",
          },
          dateFrom: {
            type: "number",
            description: "Filter by date (Unix timestamp)",
          },
          dateTo: {
            type: "number",
            description: "Filter by date (Unix timestamp)",
          },
        },
      },
    },
    required: ["handle", "query"],
  },
};
