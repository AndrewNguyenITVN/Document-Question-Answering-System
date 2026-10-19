package com.example.DQAS.service;

import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.time.Instant;
import java.util.List;
import org.hibernate.Hibernate;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class FeedbackService {
    private final FeedbackRepository feedback;
    private final ChatMessageRepository messages;
    private final AccessService access;

    public FeedbackService(FeedbackRepository feedback, ChatMessageRepository messages, AccessService access) {
        this.feedback = feedback;
        this.messages = messages;
        this.access = access;
    }

    @Transactional
    public FeedbackResponse create(FeedbackRequest request, User user) {
        ChatMessage message = messages.findById(request.messageId())
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Message not found"));
        access.session(message.chatSession.getId(), user);
        if (message.role != MessageRole.ASSISTANT) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "Feedback can only be given on assistant answers");
        }
        // One rating per user and answer: a new submission replaces the previous one.
        Feedback f = feedback.findFirstByUserIdAndMessageIdOrderByCreatedAtDesc(user.id, message.id).orElse(null);
        if (f == null) {
            f = new Feedback();
            f.user = user;
            f.message = message;
        } else {
            f.updatedAt = Instant.now();
        }
        f.rating = request.rating();
        f.reason = effectiveReason(request.rating(), request.reason());
        f.comment = normalizeComment(request.comment());
        return FeedbackResponse.from(feedback.save(f));
    }

    public List<FeedbackResponse> list(User user, Long chatSessionId) {
        List<Feedback> list;
        if (chatSessionId != null) {
            access.session(chatSessionId, user);
            list = feedback.findByUserIdAndMessageChatSessionIdOrderByCreatedAtDesc(user.id, chatSessionId);
        } else {
            list = access.admin(user) ? feedback.findAll() : feedback.findByUserIdOrderByCreatedAtDesc(user.id);
        }
        return list.stream().map(FeedbackResponse::from).toList();
    }

    public List<AdminFeedbackResponse> adminList(FeedbackRating rating, FeedbackReason reason) {
        return feedback.findForAdmin(rating, reason).stream().map(f -> {
            // Associations may still be proxies already held by the persistence context; read fields from the real entities.
            ChatMessage answer = Hibernate.unproxy(f.message, ChatMessage.class);
            ChatSession session = Hibernate.unproxy(answer.chatSession, ChatSession.class);
            User author = Hibernate.unproxy(f.user, User.class);
            String question = messages
                    .findFirstByChatSessionIdAndRoleAndIdLessThanOrderByIdDesc(session.id, MessageRole.USER, answer.id)
                    .map(m -> m.content)
                    .orElse(null);
            return new AdminFeedbackResponse(f.id, f.rating, f.reason, f.comment, f.createdAt, f.updatedAt,
                    author.id, author.username, session.id, session.title, answer.id, question, answer.content);
        }).toList();
    }

    /** A reason only describes a negative rating; positive feedback never stores one. */
    static FeedbackReason effectiveReason(FeedbackRating rating, FeedbackReason reason) {
        return rating == FeedbackRating.DOWN ? reason : null;
    }

    static String normalizeComment(String comment) {
        if (comment == null) return null;
        String trimmed = comment.strip();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
