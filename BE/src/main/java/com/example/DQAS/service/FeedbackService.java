package com.example.DQAS.service;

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
        access.session(message.chatSession.id, user);
        Feedback f = new Feedback();
        f.user = user;
        f.message = message;
        f.rating = request.rating();
        f.comment = request.comment();
        return FeedbackResponse.from(feedback.save(f));
    }

    public List<FeedbackResponse> list(User user) {
        var list = access.admin(user) ? feedback.findAll() : feedback.findByUserIdOrderByCreatedAtDesc(user.id);
        return list.stream().map(FeedbackResponse::from).toList();
    }
}
