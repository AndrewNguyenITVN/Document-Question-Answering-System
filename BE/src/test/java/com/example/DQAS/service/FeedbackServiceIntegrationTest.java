package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.FeedbackRequest;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

/**
 * Runs against real JPA so that associations are loaded as lazy Hibernate proxies,
 * which is where reading entity fields directly returns null.
 */
@SpringBootTest
@Transactional
class FeedbackServiceIntegrationTest {
    @Autowired private FeedbackService service;
    @Autowired private EntityManager em;

    @Test
    void feedbackCanBeCreatedUpdatedAndListedWhenEntitiesAreLazyProxies() {
        for (Role role : Role.values()) {
            User user = user("feedback-" + role.name().toLowerCase(), role);
            ChatSession session = new ChatSession();
            session.owner = user;
            session.title = "Feedback test";
            em.persist(session);
            ChatMessage question = message(session, MessageRole.USER, "Which table?");
            ChatMessage answer = message(session, MessageRole.ASSISTANT, "Table 3");
            em.flush();
            em.clear();

            var created = service.create(new FeedbackRequest(answer.id, FeedbackRating.DOWN, FeedbackReason.WRONG_SOURCE, "page 4"), user);
            em.flush();
            em.clear();
            var updated = service.create(new FeedbackRequest(answer.id, FeedbackRating.UP, null, null), user);
            em.flush();
            em.clear();

            assertEquals(created.id(), updated.id(), role.name() + ": resubmission must update the same feedback");
            assertEquals(answer.id, updated.messageId(), role.name());
            assertNotNull(updated.updatedAt(), role.name());
            var listed = service.list(user, session.id);
            assertEquals(1, listed.size(), role.name());
            assertEquals(answer.id, listed.get(0).messageId(), role.name());
            assertEquals(FeedbackRating.UP, listed.get(0).rating(), role.name());

            var admin = service.adminList(FeedbackRating.UP, null).stream()
                    .filter(item -> item.messageId().equals(answer.id)).findFirst().orElseThrow();
            assertEquals(session.id, admin.chatSessionId(), role.name());
            assertEquals(question.content, admin.question(), role.name());
            assertEquals(user.username, admin.username(), role.name());
        }
    }

    private User user(String username, Role role) {
        User user = new User();
        user.username = username;
        user.email = username + "@test.local";
        user.passwordHash = "x";
        user.role = role;
        em.persist(user);
        return user;
    }

    private ChatMessage message(ChatSession session, MessageRole role, String content) {
        ChatMessage message = new ChatMessage();
        message.chatSession = session;
        message.role = role;
        message.content = content;
        em.persist(message);
        return message;
    }
}
