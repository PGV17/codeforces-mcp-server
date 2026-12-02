// src/tools/generate.ts
// MCP Tool: generate_improvement_plan
import axios from "axios";
import { GenerateImprovementPlanInputSchema, GenerateImprovementPlanOutputSchema, } from "../validation/schemas.js";
export async function generateImprovementPlan(deps, input) {
    // Validate input
    const validatedInput = GenerateImprovementPlanInputSchema.parse(input);
    try {
        const response = await deps.httpClient.post(`${deps.ragApiUrl}/generate-plan`, validatedInput, { timeout: 120000 } // 2 min timeout for generation
        );
        // Validate output
        return GenerateImprovementPlanOutputSchema.parse(response.data);
    }
    catch (error) {
        if (axios.isAxiosError(error)) {
            throw new Error(`RAG API request failed: ${error.message}`);
        }
        throw error;
    }
}
export const generateImprovementPlanTool = {
    name: "generate_improvement_plan",
    description: "Generate a complete, schema-validated improvement plan with source-cited recommendations for practice problems and refactored code patterns",
    inputSchema: {
        type: "object",
        properties: {
            handle: {
                type: "string",
                description: "Codeforces user handle",
            },
            focus: {
                type: "string",
                description: "Optional focus area (e.g., 'data structures', 'dp', 'graphs', 'segment tree')",
                maxLength: 200,
            },
            topK: {
                type: "number",
                description: "Number of code chunks to retrieve for context",
                default: 20,
                minimum: 5,
                maximum: 50,
            },
            filters: {
                type: "object",
                description: "Metadata filters for retrieval",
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
                },
            },
        },
        required: ["handle"],
    },
};
//# sourceMappingURL=generate.js.map