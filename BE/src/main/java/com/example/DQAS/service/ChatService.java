package com.example.DQAS.service;

import com.example.DQAS.client.AiClient;
import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class ChatService {
    private final ChatSessionRepository sessions;
    private final ChatSessionDocumentRepository sessionDocuments;
    private final ChatMessageRepository messages;
    private final ChatSourceRepository sources;
    private final DocumentRepository documents;
    private final DocumentChunkRepository chunks;
    private final AiProcessingLogRepository logs;
    private final AccessService access;
    private final AiClient aiClient;

    public ChatService(ChatSessionRepository sessions, ChatSessionDocumentRepository sessionDocuments,
                       ChatMessageRepository messages, ChatSourceRepository sources, DocumentRepository documents,
                       DocumentChunkRepository chunks, AiProcessingLogRepository logs, AccessService access, AiClient aiClient) {
        this.sessions = sessions;
        this.sessionDocuments = sessionDocuments;
        this.messages = messages;
        this.sources = sources;
        this.documents = documents;
        this.chunks = chunks;
        this.logs = logs;
        this.access = access;
        this.aiClient = aiClient;
    }

    public List<ChatSessionResponse> list(User user) {
        var list = access.admin(user) ? sessions.findAll() : sessions.findByOwnerIdOrderByUpdatedAtDesc(user.id);
        return list.stream().map(ChatSessionResponse::from).toList();
    }

    public ChatSession raw(Long sessionId, User user) {
        return access.session(sessionId, user);
    }

    @Transactional
    public ChatSessionResponse create(CreateChatSessionRequest request, User user) {
        ChatSession s = new ChatSession();
        s.owner = user;
        s.title = request.title();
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
        return messages.findByChatSessionIdOrderByCreatedAtAsc(sessionId).stream()
                .map(m -> ChatMessageResponse.from(m, sources.findByMessageId(m.id).stream().map(ChatSourceResponse::from).toList()))
                .toList();
    }

    @Transactional
    public ChatMessageResponse ask(Long sessionId, AskRequest request, User user) {
        ChatSession session = access.session(sessionId, user);
        ChatMessage userMessage = new ChatMessage();
        userMessage.chatSession = session;
        userMessage.role = MessageRole.USER;
        userMessage.content = request.question();
        messages.save(userMessage);

        List<Long> documentIds = sessionDocuments.findByChatSessionId(sessionId).stream().map(sd -> sd.document.id).toList();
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
            AiAskResponse response = aiClient.ask(new AiAskRequest(session.id, session.owner.id, requestedDocumentIds, request.question(),
                    history, request.topK() == null ? 5 : request.topK()));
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
                    sources.save(src);
                }
            }
            session.updatedAt = java.time.Instant.now();
            log.status = AiLogStatus.SUCCESS;
            log.responsePayload = answer.content;
            return ChatMessageResponse.from(answer, sources.findByMessageId(answer.id).stream().map(ChatSourceResponse::from).toList());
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
    public void delete(Long sessionId, User user) {
        sessions.delete(access.session(sessionId, user));
    }

    private DocumentChunk resolveChunk(AiSource source) {
        if (source.chunkId() != null) {
            return chunks.findById(source.chunkId()).orElse(null);
        }
        if (source.documentId() != null && source.chunkIndex() != null) {
            return chunks.findByDocumentIdAndChunkIndex(source.documentId(), source.chunkIndex()).orElse(null);
        }
        return null;
    }
}
