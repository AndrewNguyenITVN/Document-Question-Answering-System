package com.example.DQAS.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.example.DQAS.client.AiClient;
import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

@Service
@Transactional(readOnly = true)
public class ChatService {
    static final int AUTO_TITLE_MAX_CODE_POINTS = 50;
    static final String UNTITLED_CHAT_TITLE = "New conversation";

    private final ChatSessionRepository sessions;
    private final ChatSessionDocumentRepository sessionDocuments;
    private final ChatMessageRepository messages;
    private final ChatSourceRepository sources;
    private final DocumentRepository documents;
    private final DocumentChunkRepository chunks;
    private final AiProcessingLogRepository logs;
    private final FeedbackRepository feedback;
    private final AccessService access;
    private final AiClient aiClient;
    private final ObjectMapper objectMapper;

    public ChatService(ChatSessionRepository sessions, ChatSessionDocumentRepository sessionDocuments,
                       ChatMessageRepository messages, ChatSourceRepository sources, DocumentRepository documents,
                       DocumentChunkRepository chunks, AiProcessingLogRepository logs, AccessService access,
                       FeedbackRepository feedback, AiClient aiClient, ObjectMapper objectMapper) {
        this.sessions = sessions;
        this.sessionDocuments = sessionDocuments;
        this.messages = messages;
        this.sources = sources;
        this.documents = documents;
        this.chunks = chunks;
        this.logs = logs;
        this.feedback = feedback;
        this.access = access;
        this.aiClient = aiClient;
        this.objectMapper = objectMapper;
    }

    public List<ChatSessionResponse> list(User user) {
        var list = access.admin(user) ? sessions.findAll() : sessions.findByOwnerIdOrderByUpdatedAtDesc(user.id);
        return list.stream().map(ChatSessionResponse::from).toList();
    }

    public ChatSession raw(Long sessionId, User user) {
        return access.session(sessionId, user);
    }

    @Transactional
    public ChatSessionResponse update(Long sessionId, UpdateChatSessionRequest request, User user) {
        ChatSession session = access.session(sessionId, user);
        session.title = request.title().trim();
        session.autoTitlePending = false;
        return ChatSessionResponse.from(session);
    }

    @Transactional
    public ChatSessionResponse create(CreateChatSessionRequest request, User user) {
        ChatSession s = new ChatSession();
        s.owner = user;
        String requestedTitle = request.title() == null ? "" : request.title().trim();
        s.autoTitlePending = requestedTitle.isEmpty();
        s.title = s.autoTitlePending ? UNTITLED_CHAT_TITLE : requestedTitle;
        sessions.save(s);
        if (request.documentIds() != null) {
            for (Long id : request.documentIds()) {
                Document doc = access.document(id, user);
                ChatSessionDocument link = new ChatSessionDocument();
                link.chatSession = s;
                link.document = doc;
                sessionDocuments.save(link);
            }
        }
        return ChatSessionResponse.from(s);
    }

    public List<ChatMessageResponse> messages(Long sessionId, User user) {
        access.session(sessionId, user);
        Map<String, List<DocumentChunk>> pageChunks = new HashMap<>();
        return messages.findByChatSessionIdOrderByCreatedAtAsc(sessionId).stream()
                .map(m -> ChatMessageResponse.from(m, sourceResponses(m.id, pageChunks)))
                .toList();
    }

    @Transactional
    public ChatMessageResponse ask(Long sessionId, AskRequest request, User user) {
        ChatSession session = access.session(sessionId, user);
        String question = normalizeQuestion(request.question());
        applyFirstQuestionTitle(session, question);
        ChatMessage userMessage = new ChatMessage();
        userMessage.chatSession = session;
        userMessage.role = MessageRole.USER;
        userMessage.content = question;
        messages.save(userMessage);

        List<Long> documentIds = sessionDocuments.findDocumentIdsByChatSessionId(sessionId);
        long start = System.currentTimeMillis();
        AiProcessingLog log = new AiProcessingLog();
        log.chatSession = session;
        log.operation = "RAG_ASK";
        try {
            List<Long> requestedDocumentIds = request.documentIds() == null || request.documentIds().isEmpty()
                    ? documentIds
                    : request.documentIds().stream().filter(documentIds::contains).toList();
            List<ChatMessage> recentMessages = messages.findByChatSessionIdOrderByCreatedAtAsc(sessionId);
            List<Object> history = recentMessages.stream()
                    .skip(Math.max(0, recentMessages.size() - 6))
                    .map(m -> java.util.Map.of("role", m.role.name().toLowerCase(), "content", m.content))
                    .map(Object.class::cast)
                    .toList();
            AiAskResponse response = aiClient.ask(new AiAskRequest(session.id, user.id, requestedDocumentIds, question,
                    history, request.topK(), Boolean.TRUE.equals(request.thinking()), request.images()));
            ChatMessage answer = new ChatMessage();
            answer.chatSession = session;
            answer.role = MessageRole.ASSISTANT;
            answer.content = response == null ? "" : response.answer();
            messages.save(answer);
            if (response != null && response.sources() != null) {
                for (AiSource s : response.sources()) {
                    ChatSource src = new ChatSource();
                    src.message = answer;
                    src.document = s.documentId() == null ? null : documents.findById(s.documentId()).orElse(null);
                    src.chunk = resolveChunk(s);
                    src.pageNumber = s.pageNumber();
                    src.chunkIndex = s.chunkIndex();
                    src.score = s.score() == null ? s.similarityScore() : s.score();
                    src.quote = s.quote() == null ? s.excerpt() : s.quote();
                    src.readerContext = s.context();
                    sources.save(src);
                }
            }
            session.updatedAt = java.time.Instant.now();
            log.status = AiLogStatus.SUCCESS;
            log.responsePayload = answer.content;
            return ChatMessageResponse.from(answer, sourceResponses(answer.id, new HashMap<>()));
        } catch (ApiException e) {
            log.status = AiLogStatus.FAILED;
            log.errorMessage = e.getMessage();
            throw e;
        } catch (Exception e) {
            log.status = AiLogStatus.FAILED;
            log.errorMessage = e.getMessage();
            throw new ApiException(HttpStatus.BAD_GATEWAY, "AI service failed: " + e.getMessage());
        } finally {
            log.durationMs = System.currentTimeMillis() - start;
            logs.save(log);
        }
    }

    @Transactional
    public StreamingResponseBody askStream(Long sessionId, AskRequest request, User user) {
        ChatSession session = access.session(sessionId, user);
        String question = normalizeQuestion(request.question());
        applyFirstQuestionTitle(session, question);
        ChatMessage userMessage = new ChatMessage();
        userMessage.chatSession = session;
        userMessage.role = MessageRole.USER;
        userMessage.content = question;
        messages.save(userMessage);

        List<Long> documentIds = sessionDocuments.findDocumentIdsByChatSessionId(sessionId);
        List<Long> requestedDocumentIds = request.documentIds() == null || request.documentIds().isEmpty()
                ? documentIds
                : request.documentIds().stream().filter(documentIds::contains).toList();
        List<ChatMessage> recentMessages = messages.findByChatSessionIdOrderByCreatedAtAsc(sessionId);
        List<Object> history = recentMessages.stream()
                .skip(Math.max(0, recentMessages.size() - 6))
                .map(m -> java.util.Map.of("role", m.role.name().toLowerCase(), "content", m.content))
                .map(Object.class::cast)
                .toList();

        AiAskRequest aiRequest = new AiAskRequest(
                session.id,
                user.id,
                requestedDocumentIds,
                question,
                history,
                request.topK(),
                Boolean.TRUE.equals(request.thinking()),
                request.images()
        );

        return output -> {
            long start = System.currentTimeMillis();
            AiProcessingLog log = new AiProcessingLog();
            log.chatSession = sessions.findById(sessionId).orElse(null);
            log.operation = "RAG_ASK_STREAM";
            StringBuilder answer = new StringBuilder();
            List<AiSource> aiSources = new ArrayList<>();
            StringBuilder pending = new StringBuilder();

            try {
                writeEvent(output, Map.of("type", "status", "status", "queued", "message", "Question received"));
                for (String chunk : aiClient.askStream(aiRequest).toIterable()) {
                    pending.append(chunk);
                    int newline;
                    while ((newline = pending.indexOf("\n")) >= 0) {
                        String line = pending.substring(0, newline).trim();
                        pending.delete(0, newline + 1);
                        if (!line.isEmpty()) {
                            handleAiStreamLine(line, output, answer, aiSources);
                        }
                    }
                    String candidate = pending.toString().trim();
                    if (candidate.startsWith("{") && candidate.endsWith("}")) {
                        try {
                            handleAiStreamLine(candidate, output, answer, aiSources);
                            pending.setLength(0);
                        } catch (Exception ignored) {
                            // Keep buffering if the transport split one JSON object across chunks.
                        }
                    }
                }
                String tail = pending.toString().trim();
                if (!tail.isEmpty()) {
                    handleAiStreamLine(tail, output, answer, aiSources);
                }

                ChatMessage saved = saveAssistantMessage(sessionId, answer.toString(), aiSources);
                ChatMessageResponse message = ChatMessageResponse.from(
                        saved,
                        sourceResponses(saved.id, new HashMap<>())
                );
                writeEvent(output, Map.of("type", "message", "message", message));
                writeEvent(output, Map.of("type", "done"));

                log.status = AiLogStatus.SUCCESS;
                log.responsePayload = answer.toString();
            } catch (Exception e) {
                log.status = AiLogStatus.FAILED;
                log.errorMessage = e.getMessage();
                writeEvent(output, Map.of("type", "error", "error", "AI service failed: " + e.getMessage()));
            } finally {
                log.durationMs = System.currentTimeMillis() - start;
                logs.save(log);
            }
        };
    }

    @Transactional
    public void delete(Long sessionId, User user) {
        ChatSession session = access.session(sessionId, user);
        feedback.deleteByMessageChatSessionId(sessionId);
        sources.deleteByChatSessionId(sessionId);
        messages.deleteByChatSessionId(sessionId);
        sessionDocuments.deleteByChatSessionId(sessionId);
        logs.clearChatSession(sessionId);
        sessions.delete(session);
    }

    private DocumentChunk resolveChunk(AiSource source) {
        if (source.chunkId() != null) {
            return chunks.findById(source.chunkId()).orElse(null);
        }
        // The AI service numbers chunks differently from the stored chunks, so match its quote on the cited page first.
        String head = SourceEvidence.quoteHead(source.quote() == null ? source.excerpt() : source.quote());
        if (head != null && source.documentId() != null && source.pageNumber() != null) {
            var match = SourceEvidence.firstContaining(
                    chunks.findByDocumentIdAndPageNumberOrderByChunkIndexAsc(source.documentId(), source.pageNumber()), head);
            if (match.isPresent()) {
                return match.get();
            }
        }
        if (source.documentId() != null && source.chunkIndex() != null) {
            return chunks.findByDocumentIdAndChunkIndex(source.documentId(), source.chunkIndex()).orElse(null);
        }
        return null;
    }

    private List<ChatSourceResponse> sourceResponses(Long messageId, Map<String, List<DocumentChunk>> pageChunks) {
        return sources.findByMessageId(messageId).stream().map(source -> toSourceResponse(source, pageChunks)).toList();
    }

    /**
     * Resolves the stored text behind a source from its quote. Sources saved before quote matching may link a
     * neighbouring chunk, so the link is verified and, if needed, re-resolved on the cited page without rewriting data.
     * The recorded reader text is preferred as context; older sources fall back to the page text after the evidence.
     */
    private ChatSourceResponse toSourceResponse(ChatSource source, Map<String, List<DocumentChunk>> pageChunks) {
        String readerContext = SourceEvidence.normalize(source.readerContext);
        boolean exact = !readerContext.isEmpty();
        String head = SourceEvidence.quoteHead(source.quote);
        Document document = source.document != null ? source.document : source.chunk == null ? null : source.chunk.document;
        if (head == null || document == null || source.pageNumber == null) {
            DocumentChunk linked = head == null || SourceEvidence.contains(source.chunk, head) ? source.chunk : null;
            return ChatSourceResponse.from(source, linked, exact ? readerContext : null, exact);
        }
        List<DocumentChunk> page = pageChunks.computeIfAbsent(document.getId() + ":" + source.pageNumber,
                key -> chunks.findByDocumentIdAndPageNumberOrderByChunkIndexAsc(document.getId(), source.pageNumber));
        DocumentChunk evidence = SourceEvidence.contains(source.chunk, head)
                ? source.chunk
                : SourceEvidence.firstContaining(page, head).orElse(null);
        if (exact) {
            return ChatSourceResponse.from(source, evidence, readerContext, true);
        }
        return ChatSourceResponse.from(source, evidence,
                evidence == null ? null : SourceEvidence.contextFrom(page, evidence), false);
    }

    private String normalizeQuestion(String question) {
        if (question == null || question.isBlank()) {
            return "Describe the attached image.";
        }
        return question.trim();
    }

    private void applyFirstQuestionTitle(ChatSession session, String question) {
        if (!Boolean.TRUE.equals(session.autoTitlePending) || messages.existsByChatSessionId(session.id)) {
            return;
        }
        session.title = titleFromQuestion(question);
        session.autoTitlePending = false;
        session.updatedAt = java.time.Instant.now();
        sessions.save(session);
    }

    static String titleFromQuestion(String question) {
        String normalized = question == null ? "" : question.trim().replaceAll("\\s+", " ");
        if (normalized.isEmpty()) {
            return "New conversation";
        }
        int codePointCount = normalized.codePointCount(0, normalized.length());
        if (codePointCount <= AUTO_TITLE_MAX_CODE_POINTS) {
            return normalized;
        }
        int endIndex = normalized.offsetByCodePoints(0, AUTO_TITLE_MAX_CODE_POINTS);
        return normalized.substring(0, endIndex).stripTrailing() + "…";
    }

    private void handleAiStreamLine(
            String line,
            java.io.OutputStream output,
            StringBuilder answer,
            List<AiSource> aiSources
    ) throws IOException {
        JsonNode node = objectMapper.readTree(line);
        String type = node.path("type").asText("");
        if ("token".equals(type)) {
            answer.append(node.path("text").asText(""));
            writeRawLine(output, line);
        } else if ("sources".equals(type)) {
            aiSources.clear();
            for (JsonNode item : node.path("sources")) {
                aiSources.add(objectMapper.treeToValue(item, AiSource.class));
            }
            writeRawLine(output, line);
        } else if ("done".equals(type)) {
            return;
        } else {
            writeRawLine(output, line);
        }
    }

    private ChatMessage saveAssistantMessage(Long sessionId, String content, List<AiSource> aiSources) {
        ChatSession session = sessions.findById(sessionId).orElseThrow();
        ChatMessage answer = new ChatMessage();
        answer.chatSession = session;
        answer.role = MessageRole.ASSISTANT;
        answer.content = content == null ? "" : content;
        messages.save(answer);
        for (AiSource s : aiSources) {
            ChatSource src = new ChatSource();
            src.message = answer;
            src.document = s.documentId() == null ? null : documents.findById(s.documentId()).orElse(null);
            src.chunk = resolveChunk(s);
            src.pageNumber = s.pageNumber();
            src.chunkIndex = s.chunkIndex();
            src.score = s.score() == null ? s.similarityScore() : s.score();
            src.quote = s.quote() == null ? s.excerpt() : s.quote();
            src.readerContext = s.context();
            sources.save(src);
        }
        session.updatedAt = java.time.Instant.now();
        sessions.save(session);
        return answer;
    }

    private void writeEvent(java.io.OutputStream output, Object value) throws IOException {
        writeRawLine(output, objectMapper.writeValueAsString(value));
    }

    private void writeRawLine(java.io.OutputStream output, String line) throws IOException {
        output.write((line + "\n").getBytes(StandardCharsets.UTF_8));
        output.flush();
    }
}
