package com.example.DQAS.dto;

import com.example.DQAS.domain.*;
import jakarta.validation.constraints.*;
import java.time.Instant;
import java.util.List;

public final class ApiDtos {
    private ApiDtos() {}

    public record LoginRequest(@NotBlank String usernameOrEmail, @NotBlank String password) {}
    public record AuthResponse(String token, UserResponse user) {}
    public record UserResponse(Long id, String username, String email, Role role, boolean enabled, Instant createdAt) {
        public static UserResponse from(User u) { return new UserResponse(u.id, u.username, u.email, u.role, u.enabled, u.createdAt); }
    }
    public record CreateUserRequest(@NotBlank @Size(min = 3) String username, @Email @NotBlank String email,
                                    @NotBlank @Size(min = 6) String password, Role role, Boolean enabled) {}
    public record UpdateUserRequest(String username, String email, Role role, Boolean enabled, String password) {}
    public record ChangePasswordRequest(@NotBlank String currentPassword, @NotBlank @Size(min = 6) String newPassword) {}

    public record CategoryRequest(@NotBlank String name, String description) {}
    public record CategoryResponse(Long id, String name, String description) {
        public static CategoryResponse from(Category c) { return new CategoryResponse(c.id, c.name, c.description); }
    }
    public record TagRequest(@NotBlank String name) {}
    public record TagResponse(Long id, String name) {
        public static TagResponse from(Tag t) { return new TagResponse(t.id, t.name); }
    }

    public record DocumentResponse(Long id, String title, String originalFilename, Long categoryId, DocumentStatus status,
                                   String contentType,
                                   String failureReason, Long sizeBytes, Instant createdAt,
                                   String processingStep, Integer processingProgressPercent, Integer processingAttempt,
                                   Instant processingStartedAt, Instant processingFinishedAt) {
        public static DocumentResponse from(Document d) {
            return new DocumentResponse(d.id, d.title, d.originalFilename, d.category == null ? null : d.category.id,
                    d.status, d.contentType, d.failureReason, d.sizeBytes, d.createdAt, d.processingStep,
                    d.processingProgressPercent, d.processingAttempt, d.processingStartedAt, d.processingFinishedAt);
        }
    }
    public record ChunkResponse(Long id, Integer chunkIndex, String content, Integer pageNumber, String layoutType,
                                String imageDescription, Integer tokenCount, String bbox, String metadataJson) {
        public static ChunkResponse from(DocumentChunk c) {
            return new ChunkResponse(c.id, c.chunkIndex, c.content, c.pageNumber, c.layoutType,
                    c.imageDescription, c.tokenCount, c.bbox, c.metadataJson);
        }
    }
    public record SetDocumentTagsRequest(List<Long> tagIds) {}

    public record CreateChatSessionRequest(@Size(max = 255) String title, List<Long> documentIds) {}
    public record UpdateChatSessionRequest(@NotBlank String title) {}
    public record ChatSessionResponse(Long id, String title, Boolean autoTitlePending, Instant createdAt, Instant updatedAt) {
        public static ChatSessionResponse from(ChatSession s) {
            return new ChatSessionResponse(s.id, s.title, Boolean.TRUE.equals(s.autoTitlePending), s.createdAt, s.updatedAt);
        }
    }
    public record ChatImageRequest(String name, String contentType, String data) {}
    public record AskRequest(String question, List<Long> documentIds, Integer topK, Boolean thinking, List<ChatImageRequest> images) {}
    public record ChatMessageResponse(Long id, MessageRole role, String content, Instant createdAt, List<ChatSourceResponse> sources) {
        public static ChatMessageResponse from(ChatMessage m, List<ChatSourceResponse> sources) {
            return new ChatMessageResponse(m.id, m.role, m.content, m.createdAt, sources);
        }
    }
    /**
     * {@code chunkId} is the stored chunk containing the quote supplied to the reader. {@code context} is the exact text
     * the reader was given when {@code exactContext} is true, otherwise the page text from that chunk onward; it is null
     * when the evidence cannot be identified.
     */
    public record ChatSourceResponse(Long id, Long documentId, String documentTitle, String originalFilename,
                                     Long chunkId, Integer pageNumber, Integer chunkIndex, Double score, String quote,
                                     String context, boolean exactContext) {
        public static ChatSourceResponse from(ChatSource s, DocumentChunk evidence, String context, boolean exactContext) {
            Document document = s.document != null ? s.document : s.chunk == null ? null : s.chunk.document;
            return new ChatSourceResponse(s.id, document == null ? null : document.getId(),
                    document == null ? null : document.title,
                    document == null ? null : document.originalFilename,
                    evidence == null ? null : evidence.id, s.pageNumber, s.chunkIndex, s.score, s.quote, context,
                    exactContext);
        }
    }

    public record FeedbackRequest(@NotNull Long messageId, @NotNull FeedbackRating rating, FeedbackReason reason,
                                  @Size(max = 2000) String comment) {}
    public record FeedbackResponse(Long id, Long messageId, FeedbackRating rating, FeedbackReason reason, String comment,
                                   Instant createdAt, Instant updatedAt) {
        public static FeedbackResponse from(Feedback f) {
            return new FeedbackResponse(f.id, f.message.getId(), f.rating, f.reason, f.comment, f.createdAt, f.updatedAt);
        }
    }
    public record AdminFeedbackResponse(Long id, FeedbackRating rating, FeedbackReason reason, String comment,
                                        Instant createdAt, Instant updatedAt, Long userId, String username,
                                        Long chatSessionId, String chatTitle, Long messageId, String question, String answer) {}

    public record DashboardResponse(long users, long documents, long chatSessions, long messages, long feedback) {}
    public record AiLogResponse(Long id, Long documentId, Long chatSessionId, String operation, AiLogStatus status,
                                Long durationMs, String errorMessage, Instant createdAt) {
        public static AiLogResponse from(AiProcessingLog l) {
            return new AiLogResponse(l.id, l.document == null ? null : l.document.getId(), l.chatSession == null ? null : l.chatSession.getId(),
                    l.operation, l.status, l.durationMs, l.errorMessage, l.createdAt);
        }
    }

    public record PdfTranslationRequest(
            String langIn,
            String langOut,
            String service,
            String model,
            String apiKey,
            Integer thread,
            String outputFormat,
            Boolean skipSubsetFonts,
            String returnType
    ) {}

    public record MarkdownTranslationRequest(
            String langIn,
            String langOut,
            String service,
            String model,
            String apiKey,
            Integer thread,
            String returnType
    ) {}

    public record AiProcessRequest(Long documentId, Long userId, String filePath, String filename, String contentType,
                                   Integer pageStart, Integer pageEnd, Integer chunkIndexOffset,
                                   java.util.Map<String, Object> sectionState) {}
    public record AiChunk(Integer chunkIndex, String content, String textContent, Integer pageNumber, String layoutType,
                          String imageDescription, Integer tokenCount, String bbox, String metadataJson) {}
    public record AiProcessResponse(String status, Integer totalPages, Integer processedPages, List<AiChunk> chunks, String error) {}
    public record AiAskRequest(Long chatSessionId, Long userId, List<Long> documentIds, String question,
                               List<Object> chatHistory, Integer topK, Boolean thinking, List<ChatImageRequest> images) {}
    public record AiDeleteIndexRequest(Long userId, Long documentId, List<Long> documentIds, Boolean cancelProcessing) {}
    public record AiDeleteIndexResponse(Integer deleted, Integer remaining) {}
    public record AiSource(Long documentId, Long chunkId, Integer pageNumber, Integer chunkIndex,
                           Double score, Double similarityScore, String quote, String excerpt, String documentName,
                           String context) {}
    public record AiAskResponse(String answer, List<AiSource> sources) {}
}
