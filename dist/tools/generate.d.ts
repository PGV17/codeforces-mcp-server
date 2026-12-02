import { AxiosInstance } from "axios";
import { type GenerateImprovementPlanInput, type GenerateImprovementPlanOutput } from "../validation/schemas.js";
export interface GenerateToolDeps {
    ragApiUrl: string;
    httpClient: AxiosInstance;
}
export declare function generateImprovementPlan(deps: GenerateToolDeps, input: GenerateImprovementPlanInput): Promise<GenerateImprovementPlanOutput>;
export declare const generateImprovementPlanTool: {
    name: string;
    description: string;
    inputSchema: {
        type: string;
        properties: {
            handle: {
                type: string;
                description: string;
            };
            focus: {
                type: string;
                description: string;
                maxLength: number;
            };
            topK: {
                type: string;
                description: string;
                default: number;
                minimum: number;
                maximum: number;
            };
            filters: {
                type: string;
                description: string;
                properties: {
                    tags: {
                        type: string;
                        items: {
                            type: string;
                        };
                        description: string;
                    };
                    minRating: {
                        type: string;
                        description: string;
                        minimum: number;
                        maximum: number;
                    };
                    maxRating: {
                        type: string;
                        description: string;
                        minimum: number;
                        maximum: number;
                    };
                    verdict: {
                        type: string;
                        enum: string[];
                        description: string;
                    };
                };
            };
        };
        required: string[];
    };
};
