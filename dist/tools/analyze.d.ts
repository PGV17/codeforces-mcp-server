import { AxiosInstance } from "axios";
import { type AnalyzeRatingTrajectoryInput, type AnalyzeRatingTrajectoryOutput } from "../validation/schemas.js";
export interface AnalyzeToolDeps {
    ragApiUrl: string;
    httpClient: AxiosInstance;
}
export declare function analyzeRatingTrajectory(deps: AnalyzeToolDeps, input: AnalyzeRatingTrajectoryInput): Promise<AnalyzeRatingTrajectoryOutput>;
export declare const analyzeRatingTrajectoryTool: {
    name: string;
    description: string;
    inputSchema: {
        type: string;
        properties: {
            handle: {
                type: string;
                description: string;
            };
            includePrediction: {
                type: string;
                description: string;
                default: boolean;
            };
        };
        required: string[];
    };
};
