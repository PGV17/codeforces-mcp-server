import { z } from "zod";
export declare const HandleSchema: z.ZodString;
export declare const ContestIdSchema: z.ZodNumber;
export declare const SubmissionIdSchema: z.ZodNumber;
export declare const RatingSchema: z.ZodNumber;
export declare const TagSchema: z.ZodString;
export declare const VerdictSchema: z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>;
export declare const PrioritySchema: z.ZodEnum<["high", "medium", "low"]>;
export declare const TrendSchema: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
export declare const ConfidenceSchema: z.ZodEnum<["high", "medium", "low"]>;
export declare const RetrieveCodeChunksInputSchema: z.ZodObject<{
    handle: z.ZodString;
    query: z.ZodString;
    topK: z.ZodDefault<z.ZodNumber>;
    filters: z.ZodOptional<z.ZodObject<{
        tags: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        minRating: z.ZodOptional<z.ZodNumber>;
        maxRating: z.ZodOptional<z.ZodNumber>;
        verdict: z.ZodOptional<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>;
        chunkType: z.ZodOptional<z.ZodString>;
        dateFrom: z.ZodOptional<z.ZodNumber>;
        dateTo: z.ZodOptional<z.ZodNumber>;
    }, "strip", z.ZodTypeAny, {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
        chunkType?: string | undefined;
        dateFrom?: number | undefined;
        dateTo?: number | undefined;
    }, {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
        chunkType?: string | undefined;
        dateFrom?: number | undefined;
        dateTo?: number | undefined;
    }>>;
}, "strip", z.ZodTypeAny, {
    handle: string;
    query: string;
    topK: number;
    filters?: {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
        chunkType?: string | undefined;
        dateFrom?: number | undefined;
        dateTo?: number | undefined;
    } | undefined;
}, {
    handle: string;
    query: string;
    topK?: number | undefined;
    filters?: {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
        chunkType?: string | undefined;
        dateFrom?: number | undefined;
        dateTo?: number | undefined;
    } | undefined;
}>;
export declare const GenerateImprovementPlanInputSchema: z.ZodObject<{
    handle: z.ZodString;
    focus: z.ZodOptional<z.ZodString>;
    topK: z.ZodDefault<z.ZodNumber>;
    filters: z.ZodOptional<z.ZodObject<{
        tags: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
        minRating: z.ZodOptional<z.ZodNumber>;
        maxRating: z.ZodOptional<z.ZodNumber>;
        verdict: z.ZodOptional<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>;
    }, "strip", z.ZodTypeAny, {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
    }, {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
    }>>;
}, "strip", z.ZodTypeAny, {
    handle: string;
    topK: number;
    filters?: {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
    } | undefined;
    focus?: string | undefined;
}, {
    handle: string;
    topK?: number | undefined;
    filters?: {
        tags?: string[] | undefined;
        minRating?: number | undefined;
        maxRating?: number | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | undefined;
    } | undefined;
    focus?: string | undefined;
}>;
export declare const AnalyzeRatingTrajectoryInputSchema: z.ZodObject<{
    handle: z.ZodString;
    includePrediction: z.ZodDefault<z.ZodBoolean>;
}, "strip", z.ZodTypeAny, {
    handle: string;
    includePrediction: boolean;
}, {
    handle: string;
    includePrediction?: boolean | undefined;
}>;
export declare const CitationSchema: z.ZodObject<{
    chunkId: z.ZodString;
    contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
    quote: z.ZodString;
}, "strip", z.ZodTypeAny, {
    chunkId: string;
    quote: string;
    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
    contestId?: number | null | undefined;
    submissionId?: number | null | undefined;
    problemIndex?: string | null | undefined;
    problemName?: string | null | undefined;
    problemRating?: number | null | undefined;
}, {
    chunkId: string;
    quote: string;
    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
    contestId?: number | null | undefined;
    submissionId?: number | null | undefined;
    problemIndex?: string | null | undefined;
    problemName?: string | null | undefined;
    problemRating?: number | null | undefined;
}>;
export declare const RetrievedChunkSchema: z.ZodObject<{
    id: z.ZodString;
    score: z.ZodNumber;
    content: z.ZodString;
    metadata: z.ZodRecord<z.ZodString, z.ZodUnknown>;
    contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
    chunkType: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    name: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    failurePatterns: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    id: string;
    tags: string[];
    score: number;
    content: string;
    metadata: Record<string, unknown>;
    failurePatterns: string[];
    name?: string | null | undefined;
    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
    chunkType?: string | null | undefined;
    contestId?: number | null | undefined;
    submissionId?: number | null | undefined;
    problemIndex?: string | null | undefined;
    problemName?: string | null | undefined;
    problemRating?: number | null | undefined;
}, {
    id: string;
    score: number;
    content: string;
    metadata: Record<string, unknown>;
    name?: string | null | undefined;
    tags?: string[] | undefined;
    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
    chunkType?: string | null | undefined;
    contestId?: number | null | undefined;
    submissionId?: number | null | undefined;
    problemIndex?: string | null | undefined;
    problemName?: string | null | undefined;
    problemRating?: number | null | undefined;
    failurePatterns?: string[] | undefined;
}>;
export declare const RetrieveCodeChunksOutputSchema: z.ZodObject<{
    chunks: z.ZodArray<z.ZodObject<{
        id: z.ZodString;
        score: z.ZodNumber;
        content: z.ZodString;
        metadata: z.ZodRecord<z.ZodString, z.ZodUnknown>;
        contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
        verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
        chunkType: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        name: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        failurePatterns: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    }, "strip", z.ZodTypeAny, {
        id: string;
        tags: string[];
        score: number;
        content: string;
        metadata: Record<string, unknown>;
        failurePatterns: string[];
        name?: string | null | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        chunkType?: string | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }, {
        id: string;
        score: number;
        content: string;
        metadata: Record<string, unknown>;
        name?: string | null | undefined;
        tags?: string[] | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        chunkType?: string | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
        failurePatterns?: string[] | undefined;
    }>, "many">;
    totalFound: z.ZodNumber;
    queryTimeMs: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    chunks: {
        id: string;
        tags: string[];
        score: number;
        content: string;
        metadata: Record<string, unknown>;
        failurePatterns: string[];
        name?: string | null | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        chunkType?: string | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[];
    totalFound: number;
    queryTimeMs: number;
}, {
    chunks: {
        id: string;
        score: number;
        content: string;
        metadata: Record<string, unknown>;
        name?: string | null | undefined;
        tags?: string[] | undefined;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        chunkType?: string | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
        failurePatterns?: string[] | undefined;
    }[];
    totalFound: number;
    queryTimeMs: number;
}>;
export declare const PracticeProblemSchema: z.ZodObject<{
    contestId: z.ZodNumber;
    index: z.ZodString;
    name: z.ZodString;
    rating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    reason: z.ZodString;
    url: z.ZodOptional<z.ZodNullable<z.ZodString>>;
}, "strip", z.ZodTypeAny, {
    index: string;
    name: string;
    tags: string[];
    contestId: number;
    reason: string;
    rating?: number | null | undefined;
    url?: string | null | undefined;
}, {
    index: string;
    name: string;
    contestId: number;
    reason: string;
    tags?: string[] | undefined;
    rating?: number | null | undefined;
    url?: string | null | undefined;
}>;
export declare const RefactoredPatternSchema: z.ZodObject<{
    originalPattern: z.ZodString;
    fixedPattern: z.ZodString;
    explanation: z.ZodString;
    language: z.ZodDefault<z.ZodString>;
    citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
        chunkId: z.ZodString;
        contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
        quote: z.ZodString;
    }, "strip", z.ZodTypeAny, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }>, "many">>;
}, "strip", z.ZodTypeAny, {
    originalPattern: string;
    fixedPattern: string;
    explanation: string;
    language: string;
    citations: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[];
}, {
    originalPattern: string;
    fixedPattern: string;
    explanation: string;
    language?: string | undefined;
    citations?: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[] | undefined;
}>;
export declare const RecommendationSchema: z.ZodObject<{
    priority: z.ZodEnum<["high", "medium", "low"]>;
    tag: z.ZodString;
    issueSummary: z.ZodString;
    practiceProblems: z.ZodDefault<z.ZodArray<z.ZodObject<{
        contestId: z.ZodNumber;
        index: z.ZodString;
        name: z.ZodString;
        rating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
        reason: z.ZodString;
        url: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    }, "strip", z.ZodTypeAny, {
        index: string;
        name: string;
        tags: string[];
        contestId: number;
        reason: string;
        rating?: number | null | undefined;
        url?: string | null | undefined;
    }, {
        index: string;
        name: string;
        contestId: number;
        reason: string;
        tags?: string[] | undefined;
        rating?: number | null | undefined;
        url?: string | null | undefined;
    }>, "many">>;
    refactoredPatterns: z.ZodDefault<z.ZodArray<z.ZodObject<{
        originalPattern: z.ZodString;
        fixedPattern: z.ZodString;
        explanation: z.ZodString;
        language: z.ZodDefault<z.ZodString>;
        citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
            chunkId: z.ZodString;
            contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
            quote: z.ZodString;
        }, "strip", z.ZodTypeAny, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }>, "many">>;
    }, "strip", z.ZodTypeAny, {
        originalPattern: string;
        fixedPattern: string;
        explanation: string;
        language: string;
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
    }, {
        originalPattern: string;
        fixedPattern: string;
        explanation: string;
        language?: string | undefined;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
    }>, "many">>;
    citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
        chunkId: z.ZodString;
        contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
        quote: z.ZodString;
    }, "strip", z.ZodTypeAny, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }>, "many">>;
}, "strip", z.ZodTypeAny, {
    citations: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[];
    priority: "high" | "medium" | "low";
    tag: string;
    issueSummary: string;
    practiceProblems: {
        index: string;
        name: string;
        tags: string[];
        contestId: number;
        reason: string;
        rating?: number | null | undefined;
        url?: string | null | undefined;
    }[];
    refactoredPatterns: {
        originalPattern: string;
        fixedPattern: string;
        explanation: string;
        language: string;
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
    }[];
}, {
    priority: "high" | "medium" | "low";
    tag: string;
    issueSummary: string;
    citations?: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[] | undefined;
    practiceProblems?: {
        index: string;
        name: string;
        contestId: number;
        reason: string;
        tags?: string[] | undefined;
        rating?: number | null | undefined;
        url?: string | null | undefined;
    }[] | undefined;
    refactoredPatterns?: {
        originalPattern: string;
        fixedPattern: string;
        explanation: string;
        language?: string | undefined;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
    }[] | undefined;
}>;
export declare const DiagnosisSchema: z.ZodObject<{
    ratingTrend: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
    volatility: z.ZodEnum<["low", "medium", "high"]>;
    currentRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    maxRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    totalContests: z.ZodNumber;
    majorDrops: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    majorGains: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    weakTags: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    failurePatterns: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
    verdictDistribution: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
}, "strip", z.ZodTypeAny, {
    failurePatterns: Record<string, number>;
    ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
    volatility: "high" | "medium" | "low";
    totalContests: number;
    majorDrops: Record<string, unknown>[];
    majorGains: Record<string, unknown>[];
    weakTags: Record<string, unknown>[];
    verdictDistribution: Record<string, number>;
    maxRating?: number | null | undefined;
    currentRating?: number | null | undefined;
}, {
    ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
    volatility: "high" | "medium" | "low";
    totalContests: number;
    maxRating?: number | null | undefined;
    failurePatterns?: Record<string, number> | undefined;
    currentRating?: number | null | undefined;
    majorDrops?: Record<string, unknown>[] | undefined;
    majorGains?: Record<string, unknown>[] | undefined;
    weakTags?: Record<string, unknown>[] | undefined;
    verdictDistribution?: Record<string, number> | undefined;
}>;
export declare const ImprovementPlanSchema: z.ZodObject<{
    handle: z.ZodString;
    diagnosis: z.ZodObject<{
        ratingTrend: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
        volatility: z.ZodEnum<["low", "medium", "high"]>;
        currentRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        maxRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        totalContests: z.ZodNumber;
        majorDrops: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        majorGains: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        weakTags: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        failurePatterns: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
        verdictDistribution: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
    }, "strip", z.ZodTypeAny, {
        failurePatterns: Record<string, number>;
        ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatility: "high" | "medium" | "low";
        totalContests: number;
        majorDrops: Record<string, unknown>[];
        majorGains: Record<string, unknown>[];
        weakTags: Record<string, unknown>[];
        verdictDistribution: Record<string, number>;
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
    }, {
        ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatility: "high" | "medium" | "low";
        totalContests: number;
        maxRating?: number | null | undefined;
        failurePatterns?: Record<string, number> | undefined;
        currentRating?: number | null | undefined;
        majorDrops?: Record<string, unknown>[] | undefined;
        majorGains?: Record<string, unknown>[] | undefined;
        weakTags?: Record<string, unknown>[] | undefined;
        verdictDistribution?: Record<string, number> | undefined;
    }>;
    recommendations: z.ZodArray<z.ZodObject<{
        priority: z.ZodEnum<["high", "medium", "low"]>;
        tag: z.ZodString;
        issueSummary: z.ZodString;
        practiceProblems: z.ZodDefault<z.ZodArray<z.ZodObject<{
            contestId: z.ZodNumber;
            index: z.ZodString;
            name: z.ZodString;
            rating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
            reason: z.ZodString;
            url: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        }, "strip", z.ZodTypeAny, {
            index: string;
            name: string;
            tags: string[];
            contestId: number;
            reason: string;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }, {
            index: string;
            name: string;
            contestId: number;
            reason: string;
            tags?: string[] | undefined;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }>, "many">>;
        refactoredPatterns: z.ZodDefault<z.ZodArray<z.ZodObject<{
            originalPattern: z.ZodString;
            fixedPattern: z.ZodString;
            explanation: z.ZodString;
            language: z.ZodDefault<z.ZodString>;
            citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
                chunkId: z.ZodString;
                contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
                quote: z.ZodString;
            }, "strip", z.ZodTypeAny, {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }, {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }>, "many">>;
        }, "strip", z.ZodTypeAny, {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language: string;
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
        }, {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language?: string | undefined;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
        }>, "many">>;
        citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
            chunkId: z.ZodString;
            contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
            quote: z.ZodString;
        }, "strip", z.ZodTypeAny, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }>, "many">>;
    }, "strip", z.ZodTypeAny, {
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
        priority: "high" | "medium" | "low";
        tag: string;
        issueSummary: string;
        practiceProblems: {
            index: string;
            name: string;
            tags: string[];
            contestId: number;
            reason: string;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }[];
        refactoredPatterns: {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language: string;
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
        }[];
    }, {
        priority: "high" | "medium" | "low";
        tag: string;
        issueSummary: string;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
        practiceProblems?: {
            index: string;
            name: string;
            contestId: number;
            reason: string;
            tags?: string[] | undefined;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }[] | undefined;
        refactoredPatterns?: {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language?: string | undefined;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
        }[] | undefined;
    }>, "many">;
    citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
        chunkId: z.ZodString;
        contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
        problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
        quote: z.ZodString;
    }, "strip", z.ZodTypeAny, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }, {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }>, "many">>;
    generatedAt: z.ZodString;
    modelVersion: z.ZodString;
    totalChunksAnalyzed: z.ZodNumber;
    retrievalStats: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
}, "strip", z.ZodTypeAny, {
    handle: string;
    citations: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[];
    diagnosis: {
        failurePatterns: Record<string, number>;
        ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatility: "high" | "medium" | "low";
        totalContests: number;
        majorDrops: Record<string, unknown>[];
        majorGains: Record<string, unknown>[];
        weakTags: Record<string, unknown>[];
        verdictDistribution: Record<string, number>;
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
    };
    recommendations: {
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
        priority: "high" | "medium" | "low";
        tag: string;
        issueSummary: string;
        practiceProblems: {
            index: string;
            name: string;
            tags: string[];
            contestId: number;
            reason: string;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }[];
        refactoredPatterns: {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language: string;
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
        }[];
    }[];
    generatedAt: string;
    modelVersion: string;
    totalChunksAnalyzed: number;
    retrievalStats: Record<string, unknown>;
}, {
    handle: string;
    diagnosis: {
        ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatility: "high" | "medium" | "low";
        totalContests: number;
        maxRating?: number | null | undefined;
        failurePatterns?: Record<string, number> | undefined;
        currentRating?: number | null | undefined;
        majorDrops?: Record<string, unknown>[] | undefined;
        majorGains?: Record<string, unknown>[] | undefined;
        weakTags?: Record<string, unknown>[] | undefined;
        verdictDistribution?: Record<string, number> | undefined;
    };
    recommendations: {
        priority: "high" | "medium" | "low";
        tag: string;
        issueSummary: string;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
        practiceProblems?: {
            index: string;
            name: string;
            contestId: number;
            reason: string;
            tags?: string[] | undefined;
            rating?: number | null | undefined;
            url?: string | null | undefined;
        }[] | undefined;
        refactoredPatterns?: {
            originalPattern: string;
            fixedPattern: string;
            explanation: string;
            language?: string | undefined;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
        }[] | undefined;
    }[];
    generatedAt: string;
    modelVersion: string;
    totalChunksAnalyzed: number;
    citations?: {
        chunkId: string;
        quote: string;
        verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
        contestId?: number | null | undefined;
        submissionId?: number | null | undefined;
        problemIndex?: string | null | undefined;
        problemName?: string | null | undefined;
        problemRating?: number | null | undefined;
    }[] | undefined;
    retrievalStats?: Record<string, unknown> | undefined;
}>;
export declare const GenerateImprovementPlanOutputSchema: z.ZodObject<{
    plan: z.ZodObject<{
        handle: z.ZodString;
        diagnosis: z.ZodObject<{
            ratingTrend: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
            volatility: z.ZodEnum<["low", "medium", "high"]>;
            currentRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            maxRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            totalContests: z.ZodNumber;
            majorDrops: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
            majorGains: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
            weakTags: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
            failurePatterns: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
            verdictDistribution: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodNumber>>;
        }, "strip", z.ZodTypeAny, {
            failurePatterns: Record<string, number>;
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            majorDrops: Record<string, unknown>[];
            majorGains: Record<string, unknown>[];
            weakTags: Record<string, unknown>[];
            verdictDistribution: Record<string, number>;
            maxRating?: number | null | undefined;
            currentRating?: number | null | undefined;
        }, {
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            maxRating?: number | null | undefined;
            failurePatterns?: Record<string, number> | undefined;
            currentRating?: number | null | undefined;
            majorDrops?: Record<string, unknown>[] | undefined;
            majorGains?: Record<string, unknown>[] | undefined;
            weakTags?: Record<string, unknown>[] | undefined;
            verdictDistribution?: Record<string, number> | undefined;
        }>;
        recommendations: z.ZodArray<z.ZodObject<{
            priority: z.ZodEnum<["high", "medium", "low"]>;
            tag: z.ZodString;
            issueSummary: z.ZodString;
            practiceProblems: z.ZodDefault<z.ZodArray<z.ZodObject<{
                contestId: z.ZodNumber;
                index: z.ZodString;
                name: z.ZodString;
                rating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                tags: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
                reason: z.ZodString;
                url: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            }, "strip", z.ZodTypeAny, {
                index: string;
                name: string;
                tags: string[];
                contestId: number;
                reason: string;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }, {
                index: string;
                name: string;
                contestId: number;
                reason: string;
                tags?: string[] | undefined;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }>, "many">>;
            refactoredPatterns: z.ZodDefault<z.ZodArray<z.ZodObject<{
                originalPattern: z.ZodString;
                fixedPattern: z.ZodString;
                explanation: z.ZodString;
                language: z.ZodDefault<z.ZodString>;
                citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
                    chunkId: z.ZodString;
                    contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                    submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                    problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                    problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                    problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                    verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
                    quote: z.ZodString;
                }, "strip", z.ZodTypeAny, {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }, {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }>, "many">>;
            }, "strip", z.ZodTypeAny, {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language: string;
                citations: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[];
            }, {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language?: string | undefined;
                citations?: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[] | undefined;
            }>, "many">>;
            citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
                chunkId: z.ZodString;
                contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
                problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
                verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
                quote: z.ZodString;
            }, "strip", z.ZodTypeAny, {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }, {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }>, "many">>;
        }, "strip", z.ZodTypeAny, {
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            practiceProblems: {
                index: string;
                name: string;
                tags: string[];
                contestId: number;
                reason: string;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[];
            refactoredPatterns: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language: string;
                citations: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[];
            }[];
        }, {
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
            practiceProblems?: {
                index: string;
                name: string;
                contestId: number;
                reason: string;
                tags?: string[] | undefined;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[] | undefined;
            refactoredPatterns?: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language?: string | undefined;
                citations?: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[] | undefined;
            }[] | undefined;
        }>, "many">;
        citations: z.ZodDefault<z.ZodArray<z.ZodObject<{
            chunkId: z.ZodString;
            contestId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            submissionId: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            problemIndex: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemName: z.ZodOptional<z.ZodNullable<z.ZodString>>;
            problemRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
            verdict: z.ZodOptional<z.ZodNullable<z.ZodEnum<["OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", "PRESENTATION_ERROR", "IDLENESS_LIMIT_EXCEEDED", "SECURITY_VIOLATION", "SKIPPED"]>>>;
            quote: z.ZodString;
        }, "strip", z.ZodTypeAny, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }, {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }>, "many">>;
        generatedAt: z.ZodString;
        modelVersion: z.ZodString;
        totalChunksAnalyzed: z.ZodNumber;
        retrievalStats: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        handle: string;
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
        diagnosis: {
            failurePatterns: Record<string, number>;
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            majorDrops: Record<string, unknown>[];
            majorGains: Record<string, unknown>[];
            weakTags: Record<string, unknown>[];
            verdictDistribution: Record<string, number>;
            maxRating?: number | null | undefined;
            currentRating?: number | null | undefined;
        };
        recommendations: {
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            practiceProblems: {
                index: string;
                name: string;
                tags: string[];
                contestId: number;
                reason: string;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[];
            refactoredPatterns: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language: string;
                citations: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[];
            }[];
        }[];
        generatedAt: string;
        modelVersion: string;
        totalChunksAnalyzed: number;
        retrievalStats: Record<string, unknown>;
    }, {
        handle: string;
        diagnosis: {
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            maxRating?: number | null | undefined;
            failurePatterns?: Record<string, number> | undefined;
            currentRating?: number | null | undefined;
            majorDrops?: Record<string, unknown>[] | undefined;
            majorGains?: Record<string, unknown>[] | undefined;
            weakTags?: Record<string, unknown>[] | undefined;
            verdictDistribution?: Record<string, number> | undefined;
        };
        recommendations: {
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
            practiceProblems?: {
                index: string;
                name: string;
                contestId: number;
                reason: string;
                tags?: string[] | undefined;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[] | undefined;
            refactoredPatterns?: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language?: string | undefined;
                citations?: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[] | undefined;
            }[] | undefined;
        }[];
        generatedAt: string;
        modelVersion: string;
        totalChunksAnalyzed: number;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
        retrievalStats?: Record<string, unknown> | undefined;
    }>;
    generationTimeMs: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    plan: {
        handle: string;
        citations: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[];
        diagnosis: {
            failurePatterns: Record<string, number>;
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            majorDrops: Record<string, unknown>[];
            majorGains: Record<string, unknown>[];
            weakTags: Record<string, unknown>[];
            verdictDistribution: Record<string, number>;
            maxRating?: number | null | undefined;
            currentRating?: number | null | undefined;
        };
        recommendations: {
            citations: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[];
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            practiceProblems: {
                index: string;
                name: string;
                tags: string[];
                contestId: number;
                reason: string;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[];
            refactoredPatterns: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language: string;
                citations: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[];
            }[];
        }[];
        generatedAt: string;
        modelVersion: string;
        totalChunksAnalyzed: number;
        retrievalStats: Record<string, unknown>;
    };
    generationTimeMs: number;
}, {
    plan: {
        handle: string;
        diagnosis: {
            ratingTrend: "improving" | "declining" | "stable" | "volatile" | "unknown";
            volatility: "high" | "medium" | "low";
            totalContests: number;
            maxRating?: number | null | undefined;
            failurePatterns?: Record<string, number> | undefined;
            currentRating?: number | null | undefined;
            majorDrops?: Record<string, unknown>[] | undefined;
            majorGains?: Record<string, unknown>[] | undefined;
            weakTags?: Record<string, unknown>[] | undefined;
            verdictDistribution?: Record<string, number> | undefined;
        };
        recommendations: {
            priority: "high" | "medium" | "low";
            tag: string;
            issueSummary: string;
            citations?: {
                chunkId: string;
                quote: string;
                verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                contestId?: number | null | undefined;
                submissionId?: number | null | undefined;
                problemIndex?: string | null | undefined;
                problemName?: string | null | undefined;
                problemRating?: number | null | undefined;
            }[] | undefined;
            practiceProblems?: {
                index: string;
                name: string;
                contestId: number;
                reason: string;
                tags?: string[] | undefined;
                rating?: number | null | undefined;
                url?: string | null | undefined;
            }[] | undefined;
            refactoredPatterns?: {
                originalPattern: string;
                fixedPattern: string;
                explanation: string;
                language?: string | undefined;
                citations?: {
                    chunkId: string;
                    quote: string;
                    verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
                    contestId?: number | null | undefined;
                    submissionId?: number | null | undefined;
                    problemIndex?: string | null | undefined;
                    problemName?: string | null | undefined;
                    problemRating?: number | null | undefined;
                }[] | undefined;
            }[] | undefined;
        }[];
        generatedAt: string;
        modelVersion: string;
        totalChunksAnalyzed: number;
        citations?: {
            chunkId: string;
            quote: string;
            verdict?: "OK" | "WRONG_ANSWER" | "TIME_LIMIT_EXCEEDED" | "MEMORY_LIMIT_EXCEEDED" | "RUNTIME_ERROR" | "COMPILATION_ERROR" | "PRESENTATION_ERROR" | "IDLENESS_LIMIT_EXCEEDED" | "SECURITY_VIOLATION" | "SKIPPED" | null | undefined;
            contestId?: number | null | undefined;
            submissionId?: number | null | undefined;
            problemIndex?: string | null | undefined;
            problemName?: string | null | undefined;
            problemRating?: number | null | undefined;
        }[] | undefined;
        retrievalStats?: Record<string, unknown> | undefined;
    };
    generationTimeMs: number;
}>;
export declare const RatingAnalysisSchema: z.ZodObject<{
    handle: z.ZodString;
    currentRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    maxRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
    trend: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
    volatility: z.ZodEnum<["low", "medium", "high"]>;
    volatilityScore: z.ZodNumber;
    totalContests: z.ZodNumber;
    ratingHistory: z.ZodArray<z.ZodNumber, "many">;
    contestDetails: z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">;
    majorDrops: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    majorGains: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    weakTags: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
    predictions: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
}, "strip", z.ZodTypeAny, {
    handle: string;
    volatility: "high" | "medium" | "low";
    totalContests: number;
    majorDrops: Record<string, unknown>[];
    majorGains: Record<string, unknown>[];
    weakTags: Record<string, unknown>[];
    trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
    volatilityScore: number;
    ratingHistory: number[];
    contestDetails: Record<string, unknown>[];
    predictions: Record<string, unknown>;
    maxRating?: number | null | undefined;
    currentRating?: number | null | undefined;
}, {
    handle: string;
    volatility: "high" | "medium" | "low";
    totalContests: number;
    trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
    volatilityScore: number;
    ratingHistory: number[];
    contestDetails: Record<string, unknown>[];
    maxRating?: number | null | undefined;
    currentRating?: number | null | undefined;
    majorDrops?: Record<string, unknown>[] | undefined;
    majorGains?: Record<string, unknown>[] | undefined;
    weakTags?: Record<string, unknown>[] | undefined;
    predictions?: Record<string, unknown> | undefined;
}>;
export declare const AnalyzeRatingTrajectoryOutputSchema: z.ZodObject<{
    analysis: z.ZodObject<{
        handle: z.ZodString;
        currentRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        maxRating: z.ZodOptional<z.ZodNullable<z.ZodNumber>>;
        trend: z.ZodEnum<["improving", "declining", "stable", "volatile", "unknown"]>;
        volatility: z.ZodEnum<["low", "medium", "high"]>;
        volatilityScore: z.ZodNumber;
        totalContests: z.ZodNumber;
        ratingHistory: z.ZodArray<z.ZodNumber, "many">;
        contestDetails: z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">;
        majorDrops: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        majorGains: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        weakTags: z.ZodDefault<z.ZodArray<z.ZodRecord<z.ZodString, z.ZodUnknown>, "many">>;
        predictions: z.ZodDefault<z.ZodRecord<z.ZodString, z.ZodUnknown>>;
    }, "strip", z.ZodTypeAny, {
        handle: string;
        volatility: "high" | "medium" | "low";
        totalContests: number;
        majorDrops: Record<string, unknown>[];
        majorGains: Record<string, unknown>[];
        weakTags: Record<string, unknown>[];
        trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatilityScore: number;
        ratingHistory: number[];
        contestDetails: Record<string, unknown>[];
        predictions: Record<string, unknown>;
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
    }, {
        handle: string;
        volatility: "high" | "medium" | "low";
        totalContests: number;
        trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatilityScore: number;
        ratingHistory: number[];
        contestDetails: Record<string, unknown>[];
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
        majorDrops?: Record<string, unknown>[] | undefined;
        majorGains?: Record<string, unknown>[] | undefined;
        weakTags?: Record<string, unknown>[] | undefined;
        predictions?: Record<string, unknown> | undefined;
    }>;
    analysisTimeMs: z.ZodNumber;
}, "strip", z.ZodTypeAny, {
    analysis: {
        handle: string;
        volatility: "high" | "medium" | "low";
        totalContests: number;
        majorDrops: Record<string, unknown>[];
        majorGains: Record<string, unknown>[];
        weakTags: Record<string, unknown>[];
        trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatilityScore: number;
        ratingHistory: number[];
        contestDetails: Record<string, unknown>[];
        predictions: Record<string, unknown>;
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
    };
    analysisTimeMs: number;
}, {
    analysis: {
        handle: string;
        volatility: "high" | "medium" | "low";
        totalContests: number;
        trend: "improving" | "declining" | "stable" | "volatile" | "unknown";
        volatilityScore: number;
        ratingHistory: number[];
        contestDetails: Record<string, unknown>[];
        maxRating?: number | null | undefined;
        currentRating?: number | null | undefined;
        majorDrops?: Record<string, unknown>[] | undefined;
        majorGains?: Record<string, unknown>[] | undefined;
        weakTags?: Record<string, unknown>[] | undefined;
        predictions?: Record<string, unknown> | undefined;
    };
    analysisTimeMs: number;
}>;
export type Handle = z.infer<typeof HandleSchema>;
export type RetrieveCodeChunksInput = z.infer<typeof RetrieveCodeChunksInputSchema>;
export type RetrieveCodeChunksOutput = z.infer<typeof RetrieveCodeChunksOutputSchema>;
export type GenerateImprovementPlanInput = z.infer<typeof GenerateImprovementPlanInputSchema>;
export type GenerateImprovementPlanOutput = z.infer<typeof GenerateImprovementPlanOutputSchema>;
export type AnalyzeRatingTrajectoryInput = z.infer<typeof AnalyzeRatingTrajectoryInputSchema>;
export type AnalyzeRatingTrajectoryOutput = z.infer<typeof AnalyzeRatingTrajectoryOutputSchema>;
export type RetrievedChunk = z.infer<typeof RetrievedChunkSchema>;
export type ImprovementPlan = z.infer<typeof ImprovementPlanSchema>;
export type RatingAnalysis = z.infer<typeof RatingAnalysisSchema>;
export type Citation = z.infer<typeof CitationSchema>;
