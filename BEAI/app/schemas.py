from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    embeddingModel: str
    llmProvider: str
    llmModel: str
    ollamaNumPredict: int | None = None
    ollamaNumCtx: int | None = None
    ollamaTimeoutSeconds: int | None = None
    defaultTopK: int | None = None
    retrievalTopK: int | None = None
    rerankTopK: int | None = None
    contextChunkMaxChars: int | None = None


class ProcessDocumentRequest(BaseModel):
    documentId: int
    userId: int | str | None = "default"
    filePath: str
    fileType: str | None = None
    filename: str | None = None
    contentType: str | None = None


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


class RagAskResponse(BaseModel):
    answer: str
    sources: list[Citation] = Field(default_factory=list)


class DeleteIndexRequest(BaseModel):
    userId: int | str | None = "default"
    documentId: int | None = None
    documentIds: list[int] = Field(default_factory=list)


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
    extra: dict[str, Any] = Field(default_factory=dict)
