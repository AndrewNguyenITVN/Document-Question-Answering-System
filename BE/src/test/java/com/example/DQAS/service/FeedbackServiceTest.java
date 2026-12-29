package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.FeedbackRequest;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.ChatMessageRepository;
import com.example.DQAS.repository.FeedbackRepository;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class FeedbackServiceTest {
    private FeedbackRepository feedback;
    private ChatMessageRepository messages;
    private AccessService access;
    private FeedbackService service;
    private User user;
    private ChatMessage answer;

    @BeforeEach
    void setUp() {
        feedback = mock(FeedbackRepository.class);
        messages = mock(ChatMessageRepository.class);
        access = mock(AccessService.class);
        service = new FeedbackService(feedback, messages, access);
        when(feedback.save(any(Feedback.class))).thenAnswer(invocation -> invocation.getArgument(0));

        user = new User();
        user.id = 7L;
        ChatSession session = new ChatSession();
        session.id = 3L;
        answer = new ChatMessage();
        answer.id = 11L;
        answer.chatSession = session;
        answer.role = MessageRole.ASSISTANT;
        when(messages.findById(11L)).thenReturn(Optional.of(answer));
    }

    @Test
    void reasonIsKeptOnlyForNegativeRatings() {
        assertEquals(FeedbackReason.INCORRECT, FeedbackService.effectiveReason(FeedbackRating.DOWN, FeedbackReason.INCORRECT));
        assertNull(FeedbackService.effectiveReason(FeedbackRating.UP, FeedbackReason.INCORRECT));
    }

    @Test
    void blankCommentsAreStoredAsNull() {
        assertNull(FeedbackService.normalizeComment(null));
        assertNull(FeedbackService.normalizeComment("  \n "));
        assertEquals("Wrong table value", FeedbackService.normalizeComment("  Wrong table value \n"));
    }

    @Test
    void firstSubmissionCreatesFeedbackWithReason() {
        when(feedback.findFirstByUserIdAndMessageIdOrderByCreatedAtDesc(7L, 11L)).thenReturn(Optional.empty());

        var response = service.create(new FeedbackRequest(11L, FeedbackRating.DOWN, FeedbackReason.WRONG_SOURCE, " cites page 4 "), user);

        assertEquals(FeedbackRating.DOWN, response.rating());
        assertEquals(FeedbackReason.WRONG_SOURCE, response.reason());
        assertEquals("cites page 4", response.comment());
        assertNull(response.updatedAt());
        verify(access).session(3L, user);
    }

    @Test
    void resubmissionUpdatesTheExistingFeedback() {
        Feedback existing = new Feedback();
        existing.id = 5L;
        existing.user = user;
        existing.message = answer;
        existing.rating = FeedbackRating.DOWN;
        existing.reason = FeedbackReason.INCOMPLETE;
        existing.comment = "missing unit";
        when(feedback.findFirstByUserIdAndMessageIdOrderByCreatedAtDesc(7L, 11L)).thenReturn(Optional.of(existing));

        var response = service.create(new FeedbackRequest(11L, FeedbackRating.UP, FeedbackReason.INCOMPLETE, ""), user);

        assertEquals(5L, response.id());
        assertEquals(FeedbackRating.UP, existing.rating);
        assertNull(existing.reason);
        assertNull(existing.comment);
        assertNotNull(existing.updatedAt);
        assertSame(answer, existing.message);
    }

    @Test
    void feedbackOnUserMessagesIsRejected() {
        answer.role = MessageRole.USER;

        assertThrows(ApiException.class,
                () -> service.create(new FeedbackRequest(11L, FeedbackRating.UP, null, null), user));
        verify(feedback, never()).save(any(Feedback.class));
    }
}
