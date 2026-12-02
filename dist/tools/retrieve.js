// src/tools/retrieve.ts
// MCP Tool: retrieve_code_chunks
import axios from "axios";
import { RetrieveCodeChunksInputSchema, RetrieveCodeChunksOutputSchema, } from "../validation/schemas.js";
export async function retrieveCodeChunks(deps, input) {
    // Validate input
    const validatedInput = RetrieveCodeChunksInputSchema.parse(input);
    try {
        const response = await deps.httpClient.post(`${deps.ragApiUrl}/retrieve`, validatedInput, { timeout: 30000 });
        // Validate output
        return RetrieveCodeChunksOutputSchema.parse(response.data);
    }
    catch (error) {
        if (axios.isAxiosError(error)) {
            throw new Error(`RAG API request failed: ${error.message}`);
        }
        throw error;
    }
}
export const retrieveCodeChunksTool = {
    name: "retrieve_code_chunks",
    description: "Hybrid search (BM25 + CodeBERT embeddings + cross-encoder rerank) over user's contest code with metadata filtering",
    inputSchema: {
        type: "object",
        properties: {
            handle: {
                type: "string",
                description: "Codeforces user handle",
            },
            query: {
                type: "string",
                description: "Search query (natural language or code snippet)",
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
                        description: "Filter by chunk type (function, class, block, etc.)",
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
//# sourceMappingURL=retrieve.js.map