export type Role = "USER" | "ADMIN";
export type DocumentStatus = "UPLOADED" | "PROCESSING" | "OCR_COMPLETED" | "EMBEDDING_COMPLETED" | "READY" | "FAILED";
export type MessageRole = "USER" | "ASSISTANT";
export type FeedbackRating = "UP" | "DOWN";
export type FeedbackReason = "INCORRECT" | "INCOMPLETE" | "NOT_SUPPORTED_BY_DOCUMENT" | "WRONG_SOURCE" | "UNCLEAR" | "OTHER";

export interface User {
  id: number;
  username: string;
  email: string;
  role: Role;
  enabled: boolean;
  createdAt: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

export interface CreateUserPayload {
  username: string;
  email: string;
  password: string;
  role: Role;
  enabled: boolean;
}

export interface UpdateUserPayload {
  username?: string;
  email?: string;
  password?: string;
  role?: Role;
  enabled?: boolean;
}

export interface Category {
  id: number;
  name: string;
  description?: string;
}

export interface Tag {
  id: number;
  name: string;
}

export interface DocumentItem {
  id: number;
  title: string;
  originalFilename: string;
  categoryId?: number;
  status: DocumentStatus;
  contentType?: string;
  failureReason?: string;
  sizeBytes?: number;
  createdAt: string;
  processingStep?: string;
  processingProgressPercent?: number;
  processingAttempt?: number;
  processingStartedAt?: string;
  processingFinishedAt?: string;
}

export interface Chunk {
  id: number;
  chunkIndex: number;
  content: string;
  pageNumber?: number;
  layoutType?: string;
  imageDescription?: string;
  tokenCount?: number;
  bbox?: string;
  metadataJson?: string;
}

export interface ChatSession {
  id: number;
  title: string;
  autoTitlePending?: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface ChatSource {
  id: number;
  documentId?: number;
  documentTitle?: string;
  originalFilename?: string;
  chunkId?: number;
  pageNumber?: number;
  chunkIndex?: number;
  score?: number;
  quote?: string;
  /** Exact text supplied to the reader when exactContext is true, otherwise page text from the evidence chunk onward. */
  context?: string | null;
  exactContext?: boolean;
}

export interface ChatMessage {
  id: number;
  role: MessageRole;
  content: string;
  createdAt: string;
  sources: ChatSource[];
}

export interface ChatImageAttachment {
  name: string;
  contentType: string;
  data: string;
}

export type ChatStreamEvent =
  | { type: "status"; status: string; message?: string }
  | { type: "token"; text: string }
  | { type: "warning"; code: "output_length" | string; message: string }
  | { type: "sources"; sources: ChatSource[] }
  | { type: "message"; message: ChatMessage }
  | { type: "done" }
  | { type: "error"; error: string };

export interface Feedback {
  id: number;
  messageId: number;
  rating: FeedbackRating;
  reason?: FeedbackReason | null;
  comment?: string | null;
  createdAt: string;
  updatedAt?: string | null;
}

export interface AdminFeedback {
  id: number;
  rating: FeedbackRating;
  reason?: FeedbackReason | null;
  comment?: string | null;
  createdAt: string;
  updatedAt?: string | null;
  userId: number;
  username: string;
  chatSessionId: number;
  chatTitle: string;
  messageId: number;
  question?: string | null;
  answer: string;
}

export interface Dashboard {
  users: number;
  documents: number;
  chatSessions: number;
  messages: number;
  feedback: number;
}

export interface AiLog {
 id: number;
 documentId?: number;
 chatSessionId?: number;
 operation: string;
 status: "SUCCESS" | "FAILED";
 durationMs?: number;
 errorMessage?: string;
 createdAt: string;
}

export interface RetrievalEvaluationQuestion {
 id: number;
 chapter?: string;
 question: string;
 answer?: string;
 expectedPages?: number[];
}

export interface RetrievalEvaluationCandidate {
 rank: number;
 documentId: number;
 documentName?: string;
 pageNumber?: number;
 chunkIndex?: number;
 denseScore: number;
 rerankScore?: number;
 citation: string;
 excerpt: string;
 answerOverlap?: number;
}

export interface RetrievalEvaluationResult {
 id: number;
 chapter?: string;
 question: string;
 expectedAnswer?: string;
 expectedPages: number[];
 retrievalMode: string;
 topK: number;
 hitPages: number[];
 hitAtK?: boolean;
 recallAtK?: number;
 reciprocalRank?: number;
 answerCitation?: string;
 topDenseScore?: number;
 topRerankScore?: number;
 bestAnswerOverlap?: number;
 answerFoundInTopK: boolean;
 embedLatencyMs: number;
 searchLatencyMs: number;
 rerankLatencyMs: number;
 totalLatencyMs: number;
 candidates: RetrievalEvaluationCandidate[];
}

export interface RetrievalEvaluationSummary {
 totalQuestions: number;
 answerHitCount: number;
 answerHitRate: number;
 pageGroundTruthCount: number;
 pageHitCount: number;
 pageHitRate: number;
 meanRecallAtK: number;
 meanReciprocalRank: number;
 avgTotalLatencyMs: number;
 avgEmbedLatencyMs: number;
 avgSearchLatencyMs: number;
 avgRerankLatencyMs: number;
}

export interface RetrievalEvaluationRequest {
 userId?: string | number;
 documentIds: number[];
 questions: RetrievalEvaluationQuestion[];
 retrievalMode: "dense" | "dense_rerank";
 topK: number;
 finalTopK?: number;
 scoreThreshold?: number;
}

export interface RetrievalEvaluationResponse {
 retrievalMode: string;
 documentIds: number[];
 topK: number;
 finalTopK: number;
 scoreThreshold?: number;
 summary: RetrievalEvaluationSummary;
 results: RetrievalEvaluationResult[];
}

export interface BenchmarkJob {
 id: string;
 kind: "download" | "index" | "run";
 status: "running" | "completed" | "failed" | "cancelled";
 phase: string;
 completed: number;
 total: number;
 message: string;
 stage?: "retrieval" | "generation" | string;
 questionCompleted?: number;
 questionTotal?: number;
 startedAt: string;
 finishedAt?: string;
 error?: string;
 terminal?: boolean;
}

export interface MMLongBenchStatus {
 benchmarkId?: BenchmarkSuite;
 benchmark: string;
 datasetRepo: string;
 datasetLicense: string;
 datasetDirectory: string;
 primaryMetric?: string;
 indexRequired?: boolean;
 methodology?: string;
 runtime: { embeddingModel: string; rerankerModel: string; ragRerankerEnabled: boolean; llmProvider?: string; llmModel: string | null; thinkingEnabled?: boolean; outputTokenPolicy?: Record<string, number> };
 dataset: {
   ready: boolean;
   questions: number;
   documents: number;
   expectedDocuments?: number;
   missingDocuments?: number;
   missingDocumentNames?: string[];
   validatedDocuments?: number;
   totalPages?: number;
   answerableQuestions?: number;
   unanswerableQuestions?: number;
   revision?: string;
   samplesRevision?: string;
   downloadedAt?: string;
   message?: string;
   trackCounts?: Record<string, number>;
 };
 index: { indexedDocuments: number; failedDocuments: number; manifestDocuments: number; vectors?: number; collection?: string };
 activeJob?: BenchmarkJob | null;
 runs: BenchmarkRunListItem[];
 indexVersion?: string;
 baselineSuite?: BenchmarkSuite;
 structureAudit?: {
   chunks?: number;
   sectionChunks?: number;
   parents?: number;
   documents?: number;
   sectionCoverage?: number;
   headingContinuity?: string;
 };
 cohortDocuments?: number;
}

export interface BenchmarkRunConfig {
  retrievalMode: "dense" | "dense_rerank" | "hybrid_rrf" | "hybrid_rerank" | "controlled_context";
  contextMode: "retrieved" | "gold_evidence";
  contextStrategy: "page";
  topK: number;
 finalTopK: number;
 corpusMode: "single_document" | "open_corpus";
 evidenceSource: "all" | "text" | "table" | "visual" | "answerable" | "unanswerable";
 maxQuestions: number;
 samplingMode: "ordered" | "random";
 sampleSeed: number;
  generateAnswers: boolean;
  adaptiveRouting?: boolean;
  questionScope?: "all" | "cross_page" | "single_page";
  fixedCohort?: boolean;
  answerProtocol?: string;
  answerExtractionMode?: string;
  citationProtocol?: string;
 rgbTrack?: "all" | "noise" | "rejection" | "integration" | "counterfactual";
 passageCount?: number;
 noiseRate?: number;
 correctRate?: number;
}

export type BenchmarkSuite = "qasper" | "qasper-v2" | "scifact" | "rgb" | "mmlongbench";

export interface BenchmarkGroupSummary {
 name: string;
 questions: number;
 answerAccuracy: number | null;
 pageHitRate: number | null;
}

export interface BenchmarkSummary {
 questions: number;
 answeredQuestions?: number;
 answerAccuracy: number | null;
 officialF1: number | null;
 answerableAccuracy: number | null;
 unanswerableAccuracy: number | null;
 pageHitRate: number;
 documentHitRate?: number;
 meanPageRecall: number;
 meanReciprocalRank: number;
 meanCitationPrecision: number | null;
 meanCitationRecall: number | null;
 avgLatencyMs: number;
 avgGenerationTokens?: number | null;
 generationTruncationRate?: number | null;
 primaryMetric?: string;
 primaryScore?: number | null;
 qasperTokenF1?: number | null;
 meanEvidenceTokenRecall?: number | null;
 meanPromptEvidenceTokenRecall?: number | null;
 evidenceParagraphHitRate?: number | null;
 meanTruncationLoss?: number | null;
 ndcgAt10?: number | null;
 mapAt10?: number | null;
 recallAt10?: number | null;
 recallAt100?: number | null;
 precisionAt10?: number | null;
 mrrAt10?: number | null;
 rgbTracks?: Array<{ name: string; questions: number; accuracy: number; rejectionRate?: number; errorDetectionRate?: number; correctRateWhenDetected?: number }>;
 conclusionQuestions?: number;
 conclusionAnswerScore?: number | null;
 conclusionPageHitRate?: number | null;
 byEvidenceSource?: BenchmarkGroupSummary[];
 byDocumentType?: BenchmarkGroupSummary[];
 byAnswerFormat?: BenchmarkGroupSummary[];
 byPromptAnswerFormat?: BenchmarkGroupSummary[];
 byQueryComplexity?: BenchmarkGroupSummary[];
 byPageScope?: BenchmarkGroupSummary[];
 avgEffectiveTopK?: number | null;
 avgEffectiveFinalTopK?: number | null;
}

export interface BenchmarkCandidate {
 rank: number;
 documentName?: string;
 isGoldDocument?: boolean;
 pageNumber?: number;
 denseScore: number;
 rerankScore?: number;
 excerpt: string;
}

export interface BenchmarkResult {
 id: number;
 docId: string;
 docType: string;
 question: string;
 expectedAnswer: string;
 prediction?: string;
 generatedAnswer?: string;
 answerScore?: number;
 answerFormat: string;
 promptAnswerFormat?: string;
 evidencePages: number[];
 evidenceSources: string[];
 retrievedDocuments?: string[];
 documentHitAtK?: boolean;
 retrievedPages: number[];
 hitAtK?: boolean;
 recallAtK?: number;
 reciprocalRank?: number;
 evidenceTokenRecall?: number | null;
 promptEvidenceTokenRecall?: number | null;
 evidenceParagraphHit?: number | null;
  evidenceTruncationLoss?: number | null;
  citationPages: number[];
  citationSources?: Array<{ evidenceChunkId: string; documentId: number; documentName?: string; pageNumber?: number; chunkIndex: number }>;
  citationSource?: "retrieved_metadata" | string;
  modelOutputCitationPages?: number[];
  evidenceChunkIds?: string[];
  benchmarkOutput?: { answer: string; evidenceChunkIds: string[] };
  citationPrecision?: number;
 citationRecall?: number;
 latencyMs: { embedding: number; search: number; rerank: number; generation: number; extraction?: number; total: number };
 candidates: BenchmarkCandidate[];
 queryId?: string;
 sampleId?: string | number;
 track?: string;
 expectedDocuments?: string[];
 ndcgAt10?: number;
 mapAt10?: number;
 recallAt10?: number;
 recallAt100?: number;
 precisionAt10?: number;
 mrrAt10?: number;
 correct?: number;
 rejected?: boolean;
 factErrorDetected?: boolean;
 documentCount?: number;
}

export interface BenchmarkRunListItem {
 id: string;
 status: string;
 createdAt: string;
 finishedAt?: string;
 config: BenchmarkRunConfig;
 environment?: { datasetRevision?: string; embeddingModel: string | null; rerankerModel: string | null; llmProvider?: string | null; llmModel: string | null; qdrantCollection: string | null };
 summary: BenchmarkSummary;
}

export interface BenchmarkRun extends BenchmarkRunListItem {
 results: BenchmarkResult[];
}
