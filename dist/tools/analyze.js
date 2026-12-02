// src/tools/analyze.ts
// MCP Tool: analyze_rating_trajectory
import axios from "axios";
import { AnalyzeRatingTrajectoryInputSchema, AnalyzeRatingTrajectoryOutputSchema, } from "../validation/schemas.js";
export async function analyzeRatingTrajectory(deps, input) {
    // Validate input
    const validatedInput = AnalyzeRatingTrajectoryInputSchema.parse(input);
    try {
        const response = await deps.httpClient.post(`${deps.ragApiUrl}/analyze-rating`, validatedInput, { timeout: 30000 });
        // Validate output
        return AnalyzeRatingTrajectoryOutputSchema.parse(response.data);
    }
    catch (error) {
        if (axios.isAxiosError(error)) {
            throw new Error(`RAG API request failed: ${error.message}`);
        }
        throw error;
    }
}
export const analyzeRatingTrajectoryTool = {
    name: "analyze_rating_trajectory",
    description: "Get structured rating trajectory analysis including trend, volatility, major drops/gains, weak tags, and TensorFlow rating prediction",
    inputSchema: {
        type: "object",
        properties: {
            handle: {
                type: "string",
                description: "Codeforces user handle",
            },
            includePrediction: {
                type: "boolean",
                description: "Include TensorFlow neural network rating prediction",
                default: true,
            },
        },
        required: ["handle"],
    },
};
//# sourceMappingURL=analyze.js.map