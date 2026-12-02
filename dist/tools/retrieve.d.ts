import { AxiosInstance } from "axios";
import { type RetrieveCodeChunksInput, type RetrieveCodeChunksOutput } from "../validation/schemas.js";
export interface RetrieveToolDeps {
    ragApiUrl: string;
    httpClient: AxiosInstance;
}
export declare function retrieveCodeChunks(deps: RetrieveToolDeps, input: RetrieveCodeChunksInput): Promise<RetrieveCodeChunksOutput>;
export declare const retrieveCodeChunksTool: {
    name: string;
    description: string;
    inputSchema: {
        type: string;
        properties: {
            handle: {
                type: string;
                description: string;
            };
            query: {
                type: string;
                description: string;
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
                    chunkType: {
                        type: string;
                        description: string;
                    };
                    dateFrom: {
                        type: string;
                        description: string;
                    };
                    dateTo: {
                        type: string;
                        description: string;
                    };
                };
            };
        };
        required: string[];
    };
};
