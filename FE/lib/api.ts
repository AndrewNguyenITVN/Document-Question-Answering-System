import axios from "axios";
import type {
  AiLog,
  AuthResponse,
  ChatImageAttachment,
  Category,
  ChatMessage,
  ChatSession,
  CreateUserPayload,
 Dashboard,
 BenchmarkRun,
 BenchmarkRunConfig,
 BenchmarkRunListItem,
 BenchmarkJob,
 BenchmarkSuite,
 MMLongBenchStatus,
 DocumentItem,
 AdminFeedback,
 Feedback,
 FeedbackRating,
 FeedbackReason,
 RetrievalEvaluationRequest,
 RetrievalEvaluationResponse,
 Tag,
  UpdateUserPayload,
  User
} from "@/types/api";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080";
export const AI_API_BASE_URL = process.env.NEXT_PUBLIC_AI_API_BASE_URL || "http://localhost:8000";

export function authHeaders(): HeadersInit {
  const headers: HeadersInit = { "Content-Type": "application/json" };
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("dqas_token");
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export const api = axios.create({
 baseURL: API_BASE_URL,
 headers: { "Content-Type": "application/json" }
});

const aiApi = axios.create({
 baseURL: AI_API_BASE_URL,
 headers: { "Content-Type": "application/json" }
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("dqas_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const endpoints = {
  login: (data: { usernameOrEmail: string; password: string }) => api.post<AuthResponse>("/api/auth/login", data),
  me: () => api.get<User>("/api/auth/me"),
  updateMe: (data: UpdateUserPayload) => api.put<User>("/api/users/me", data),
  changePassword: (data: { currentPassword: string; newPassword: string }) => api.put("/api/users/me/password", data),
  documents: () => api.get<DocumentItem[]>("/api/documents"),
  /** Only the signed-in user's documents, even for an administrator: chat answers search only the asker's own index. */
  myDocuments: () => api.get<DocumentItem[]>("/api/documents", { params: { mine: true } }),
  document: (id: number) => api.get<DocumentItem>(`/api/documents/${id}`),
  documentBlob: (id: number) => api.get<Blob>(`/api/documents/${id}/download`, { responseType: "blob" }),
  chunks: (id: number) => api.get(`/api/documents/${id}/chunks`),
  uploadDocument: (form: FormData) => api.post<DocumentItem>("/api/documents", form, { headers: { "Content-Type": "multipart/form-data" } }),
  renameDocument: (id: number, title: string) => api.put<DocumentItem>(`/api/documents/${id}/rename`, null, { params: { title } }),
  deleteDocument: (id: number) => api.delete(`/api/documents/${id}`),
  categories: () => api.get<Category[]>("/api/categories"),
  tags: () => api.get<Tag[]>("/api/tags"),
  chats: () => api.get<ChatSession[]>("/api/chats"),
  createChat: (data: { title: string; documentIds: number[] }) => api.post<ChatSession>("/api/chats", data),
  updateChat: (sessionId: number, title: string) => api.patch<ChatSession>(`/api/chats/${sessionId}`, { title }),
  deleteChat: (sessionId: number) => api.delete(`/api/chats/${sessionId}`),
  messages: (sessionId: number) => api.get<ChatMessage[]>(`/api/chats/${sessionId}/messages`),
  ask: (sessionId: number, question: string, thinking = false, images: ChatImageAttachment[] = []) => api.post<ChatMessage>(`/api/chats/${sessionId}/ask`, { question, thinking, images }),
  askStream: (sessionId: number, question: string, thinking = false, images: ChatImageAttachment[] = []) => fetch(`${API_BASE_URL}/api/chats/${sessionId}/ask-stream`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ question, thinking, images })
  }),
  feedback: (messageId: number, rating: FeedbackRating, reason?: FeedbackReason | null, comment?: string) =>
    api.post<Feedback>("/api/feedback", { messageId, rating, reason, comment }),
  sessionFeedback: (sessionId: number) => api.get<Feedback[]>("/api/feedback", { params: { sessionId } }),
  adminFeedback: (params: { rating?: FeedbackRating; reason?: FeedbackReason }) =>
    api.get<AdminFeedback[]>("/api/admin/feedback", { params }),
  adminDashboard: () => api.get<Dashboard>("/api/admin/dashboard"),
  adminUsers: () => api.get<User[]>("/api/admin/users"),
  createUser: (data: CreateUserPayload) => api.post<User>("/api/admin/users", data),
  updateUser: (id: number, data: UpdateUserPayload) => api.patch<User>(`/api/admin/users/${id}`, data),
  lockUser: (id: number) => api.put<User>(`/api/admin/users/${id}/lock`),
  unlockUser: (id: number) => api.put<User>(`/api/admin/users/${id}/unlock`),
  setUserRole: (id: number, role: "USER" | "ADMIN") => api.put<User>(`/api/admin/users/${id}/role`, null, { params: { role } }),
  deleteUser: (id: number) => api.delete(`/api/admin/users/${id}`),
  translationServices: () => api.get("/api/translations/services"),
    translationServiceModels: (service: string) => api.get(`/api/translations/services/${service}/models`),
    gpuTaskStatus: () => api.get("/api/translations/gpu-status"),
  translatePdf: (form: FormData) => api.post<Record<string, string>>("/api/translations/pdf", form, {
    headers: { "Content-Type": "multipart/form-data" },
  }),
  translateMarkdown: (form: FormData) => api.post<Record<string, string>>("/api/translations/markdown", form, {
    headers: { "Content-Type": "multipart/form-data" },
  }),
  adminAiLogs: () => api.get<AiLog[]>("/api/admin/ai-logs"),
  retrievalEvaluation: (data: RetrievalEvaluationRequest) =>
    aiApi.post<RetrievalEvaluationResponse>("/ai/evaluations/retrieval", data),
  benchmarkStatus: (suite: BenchmarkSuite) => api.get<MMLongBenchStatus>(`/api/admin/benchmarks/${suite}/status`),
  benchmarkDownload: (suite: BenchmarkSuite, force = false) => api.post<BenchmarkJob>(`/api/admin/benchmarks/${suite}/download`, { force }),
  benchmarkIndex: (suite: BenchmarkSuite, data: { maxDocuments: number; force: boolean; questionScope?: BenchmarkRunConfig["questionScope"]; maxQuestions?: number; samplingMode?: BenchmarkRunConfig["samplingMode"]; sampleSeed?: number }) => api.post<BenchmarkJob>(`/api/admin/benchmarks/${suite}/index`, data),
  benchmarkRun: (suite: BenchmarkSuite, data: BenchmarkRunConfig) => api.post<BenchmarkJob>(`/api/admin/benchmarks/${suite}/runs`, data),
  benchmarkResume: (suite: BenchmarkSuite, id: string) => api.post<BenchmarkJob>(`/api/admin/benchmarks/${suite}/runs/${id}/resume`),
  benchmarkCancel: (suite: BenchmarkSuite) => api.post<BenchmarkJob>(`/api/admin/benchmarks/${suite}/cancel`),
  benchmarkRuns: (suite: BenchmarkSuite) => api.get<BenchmarkRunListItem[]>(`/api/admin/benchmarks/${suite}/runs`),
  benchmarkRunDetail: (suite: BenchmarkSuite, id: string) => api.get<BenchmarkRun>(`/api/admin/benchmarks/${suite}/runs/${id}`),
  benchmarkExport: (suite: BenchmarkSuite, id: string, format: "json" | "csv") => api.get<Blob>(`/api/admin/benchmarks/${suite}/runs/${id}/export`, { params: { format }, responseType: "blob" })
};
