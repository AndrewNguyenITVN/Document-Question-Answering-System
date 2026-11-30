from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    embeddingModel: str
    llmProvider: str
    llmModel: str


class ProcessDocumentRequest(BaseModel):
    documentId: int
    userId: int | str | None = "default"
    filePath: str
    fileType: str | None = None
    filename: str | None = None
    contentType: str | None = None
    pageStart: int | None = None
    pageEnd: int | None = None
    chunkIndexOffset: int = 0
    sectionState: dict[str, Any] | None = None


class ChunkResponse(BaseModel):
    chunkIndex: int
    content: str
    textContent: str | None = None
    pageNumber: int | None = None
    imageDescription: str | None = None
    layoutType: str | None = None
    tokenCount: int | None = None
    bbox: str | None = None
    metadataJson: str | None = None


class ProcessDocumentResponse(BaseModel):
    documentId: int | None = None
    status: str
    totalPages: int | None = None
    processedPages: int | None = None
    chunks: list[ChunkResponse] = Field(default_factory=list)
    error: str | None = None


class ChatHistoryMessage(BaseModel):
    role: str
    content: str


class ImageAttachment(BaseModel):
    name: str | None = None
    contentType: str | None = None
    data: str


class RagAskRequest(BaseModel):
    userId: int | str | None = "default"
    question: str
    documentIds: list[int] = Field(default_factory=list)
    chatHistory: list[ChatHistoryMessage] = Field(default_factory=list)
    topK: int | None = None
    chatSessionId: int | None = None
    thinking: bool = False
    images: list[ImageAttachment] = Field(default_factory=list)

    model_config = {"extra": "ignore"}


class Citation(BaseModel):
    documentId: int
    chunkId: int | None = None
    documentName: str | None = None
    pageNumber: int | None = None
    chunkIndex: int
    excerpt: str
    similarityScore: float
    quote: str | None = None
    score: float | None = None
    # Exact evidence text supplied to the reader; None when the answer path does not record it.
    context: str | None = None


class RagAskResponse(BaseModel):
    answer: str
    sources: list[Citation] = Field(default_factory=list)


class DeleteIndexRequest(BaseModel):
    userId: int | str | None = "default"
    documentId: int | None = None
    documentIds: list[int] = Field(default_factory=list)
    cancelProcessing: bool = False


class DeleteIndexResponse(BaseModel):
    deleted: int
    remaining: int


class ChunkMetadata(BaseModel):
    userId: str
    documentId: int
    documentName: str | None = None
    pageNumber: int | None = None
    chunkIndex: int
    layoutType: str
    excerpt: str
    content: str | None = None
    filePath: str
    sectionNumber: str | None = None
    sectionTitle: str | None = None
    headingPath: list[str] = Field(default_factory=list)
    sectionKey: str | None = None
    sectionChunkIndex: int | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class RetrievalEvaluationQuestion(BaseModel):
    id: int
    chapter: str | None = None
    question: str
    answer: str | None = None
    expectedPages: list[int] = Field(default_factory=list)


class RetrievalEvaluationRequest(BaseModel):
    userId: int | str | None = "default"
    documentIds: list[int] = Field(default_factory=list)
    questions: list[RetrievalEvaluationQuestion]
    retrievalMode: str = "dense_rerank"
    topK: int = 15
    finalTopK: int | None = None
    scoreThreshold: float | None = None


class RetrievalEvaluationCandidate(BaseModel):
    rank: int
    documentId: int
    documentName: str | None = None
    pageNumber: int | None = None
    chunkIndex: int | None = None
    denseScore: float
    rerankScore: float | None = None
    citation: str
    excerpt: str
    answerOverlap: float | None = None


class RetrievalEvaluationResult(BaseModel):
    id: int
    chapter: str | None = None
    question: str
    expectedAnswer: str | None = None
    expectedPages: list[int] = Field(default_factory=list)
    retrievalMode: str
    topK: int
    hitPages: list[int] = Field(default_factory=list)
    hitAtK: bool | None = None
    recallAtK: float | None = None
    reciprocalRank: float | None = None
    answerCitation: str | None = None
    topDenseScore: float | None = None
    topRerankScore: float | None = None
    bestAnswerOverlap: float | None = None
    answerFoundInTopK: bool
    embedLatencyMs: int
    searchLatencyMs: int
    rerankLatencyMs: int
    totalLatencyMs: int
    candidates: list[RetrievalEvaluationCandidate] = Field(default_factory=list)


class RetrievalEvaluationSummary(BaseModel):
    totalQuestions: int
    answerHitCount: int
    answerHitRate: float
    pageGroundTruthCount: int
    pageHitCount: int
    pageHitRate: float
    meanRecallAtK: float
    meanReciprocalRank: float
    avgTotalLatencyMs: float
    avgEmbedLatencyMs: float
    avgSearchLatencyMs: float
    avgRerankLatencyMs: float


class RetrievalEvaluationResponse(BaseModel):
    retrievalMode: str
    documentIds: list[int]
    topK: int
    finalTopK: int
    scoreThreshold: float | None = None
    summary: RetrievalEvaluationSummary
    results: list[RetrievalEvaluationResult]
