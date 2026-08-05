export type Role = "USER" | "ADMIN";
export type DocumentStatus = "UPLOADED" | "PROCESSING" | "OCR_COMPLETED" | "EMBEDDING_COMPLETED" | "READY" | "FAILED";
export type MessageRole = "USER" | "ASSISTANT";
export type FeedbackRating = "UP" | "DOWN";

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
  createdAt: string;
  updatedAt: string;
}

export interface ChatSource {
  id: number;
  documentId?: number;
  chunkId?: number;
  pageNumber?: number;
  chunkIndex?: number;
  score?: number;
  quote?: string;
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
  comment?: string;
  createdAt: string;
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
