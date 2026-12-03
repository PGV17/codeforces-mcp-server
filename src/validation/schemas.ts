// src/validation/schemas.ts
// Zod schemas for MCP tool input/output validation

import { z } from "zod";

// --- Base Types ----------------------------------------------------------------

export const HandleSchema = z.string().min(1).max(50).regex(/^[a-zA-Z0-9_.-]+$/);

export const ContestIdSchema = z.number().int().positive();

export const SubmissionIdSchema = z.number().int().positive();

export const RatingSchema = z.number().int().min(0).max(4000);

export const TagSchema = z.string().min(1).max(50);

export const VerdictSchema = z.enum([
  "OK",
  "WRONG_ANSWER",
  "TIME_LIMIT_EXCEEDED",
  "MEMORY_LIMIT_EXCEEDED",
  "RUNTIME_ERROR",
  "COMPILATION_ERROR",
  "PRESENTATION_ERROR",
  "IDLENESS_LIMIT_EXCEEDED",
  "SECURITY_VIOLATION",
  "SKIPPED",
]);

export const PrioritySchema = z.enum(["high", "medium", "low"]);

export const TrendSchema = z.enum(["improving", "declining", "stable", "volatile", "unknown"]);

export const ConfidenceSchema = z.enum(["high", "medium", "low"]);

// --- Tool Input Schemas --------------------------------------------------------

export const RetrieveCodeChunksInputSchema = z.object({
  handle: HandleSchema,
  query: z.string().min(1).max(500),
  topK: z.number().int().min(1).max(100).default(20),
  filters: z.object({
    tags: z.array(TagSchema).optional(),
    minRating: z.number().int().min(800).max(3500).optional(),
    maxRating: z.number().int().min(800).max(3500).optional(),
    verdict: VerdictSchema.optional(),
    chunkType: z.string().optional(),
    dateFrom: z.number().int().optional(),
    dateTo: z.number().int().optional(),
  }).optional(),
});

export const GenerateImprovementPlanInputSchema = z.object({
  handle: HandleSchema,
  focus: z.string().max(200).optional(),
  topK: z.number().int().min(5).max(50).default(20),
  filters: z.object({
    tags: z.array(TagSchema).optional(),
    minRating: z.number().int().min(800).max(3500).optional(),
    maxRating: z.number().int().min(800).max(3500).optional(),
    verdict: VerdictSchema.optional(),
  }).optional(),
});

export const AnalyzeRatingTrajectoryInputSchema = z.object({
  handle: HandleSchema,
  includePrediction: z.boolean().default(true),
});

// --- Tool Output Schemas -------------------------------------------------------

// FastAPI serializes Optional fields as JSON null, so optional output
// fields must accept both undefined and null.
export const CitationSchema = z.object({
  chunkId: z.string(),
  contestId: z.number().int().nullish(),
  submissionId: z.number().int().nullish(),
  problemIndex: z.string().nullish(),
  problemName: z.string().nullish(),
  problemRating: z.number().int().nullish(),
  verdict: VerdictSchema.nullish(),
  quote: z.string(),
});

export const RetrievedChunkSchema = z.object({
  id: z.string(),
  score: z.number(),
  content: z.string(),
  metadata: z.record(z.unknown()),
  contestId: z.number().int().nullish(),
  submissionId: z.number().int().nullish(),
  problemIndex: z.string().nullish(),
  problemName: z.string().nullish(),
  problemRating: z.number().int().nullish(),
  tags: z.array(z.string()).default([]),
  verdict: VerdictSchema.nullish(),
  chunkType: z.string().nullish(),
  name: z.string().nullish(),
  failurePatterns: z.array(z.string()).default([]),
});

export const RetrieveCodeChunksOutputSchema = z.object({
  chunks: z.array(RetrievedChunkSchema),
  totalFound: z.number().int(),
  queryTimeMs: z.number(),
});

export const PracticeProblemSchema = z.object({
  contestId: z.number().int(),
  index: z.string(),
  name: z.string(),
  rating: z.number().int().nullish(),
  tags: z.array(z.string()).default([]),
  reason: z.string(),
  url: z.string().url().nullish(),
});

export const RefactoredPatternSchema = z.object({
  originalPattern: z.string(),
  fixedPattern: z.string(),
  explanation: z.string(),
  language: z.string().default("cpp"),
  citations: z.array(CitationSchema).default([]),
});

export const RecommendationSchema = z.object({
  priority: PrioritySchema,
  tag: z.string(),
  issueSummary: z.string(),
  practiceProblems: z.array(PracticeProblemSchema).default([]),
  refactoredPatterns: z.array(RefactoredPatternSchema).default([]),
  citations: z.array(CitationSchema).default([]),
});

export const DiagnosisSchema = z.object({
  ratingTrend: TrendSchema,
  volatility: z.enum(["low", "medium", "high"]),
  currentRating: z.number().int().nullish(),
  maxRating: z.number().int().nullish(),
  totalContests: z.number().int(),
  majorDrops: z.array(z.record(z.unknown())).default([]),
  majorGains: z.array(z.record(z.unknown())).default([]),
  weakTags: z.array(z.record(z.unknown())).default([]),
  failurePatterns: z.record(z.number().int()).default({}),
  verdictDistribution: z.record(z.number().int()).default({}),
});

export const ImprovementPlanSchema = z.object({
  handle: HandleSchema,
  diagnosis: DiagnosisSchema,
  recommendations: z.array(RecommendationSchema),
  citations: z.array(CitationSchema).default([]),
  generatedAt: z.string().datetime({ offset: true }),
  modelVersion: z.string(),
  totalChunksAnalyzed: z.number().int(),
  retrievalStats: z.record(z.unknown()).default({}),
});

export const GenerateImprovementPlanOutputSchema = z.object({
  plan: ImprovementPlanSchema,
  generationTimeMs: z.number(),
});

export const RatingAnalysisSchema = z.object({
  handle: HandleSchema,
  currentRating: z.number().int().nullish(),
  maxRating: z.number().int().nullish(),
  trend: TrendSchema,
  volatility: z.enum(["low", "medium", "high"]),
  volatilityScore: z.number(),
  totalContests: z.number().int(),
  ratingHistory: z.array(z.number().int()),
  contestDetails: z.array(z.record(z.unknown())),
  majorDrops: z.array(z.record(z.unknown())).default([]),
  majorGains: z.array(z.record(z.unknown())).default([]),
  weakTags: z.array(z.record(z.unknown())).default([]),
  predictions: z.record(z.unknown()).default({}),
});

export const AnalyzeRatingTrajectoryOutputSchema = z.object({
  analysis: RatingAnalysisSchema,
  analysisTimeMs: z.number(),
});

// --- Type Exports --------------------------------------------------------------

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
