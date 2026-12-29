package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.security.CurrentUser;
import com.example.DQAS.service.FeedbackService;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/feedback")
public class FeedbackController {
    private final FeedbackService feedback;

    public FeedbackController(FeedbackService feedback) { this.feedback = feedback; }

    @GetMapping
    public List<FeedbackResponse> list(@RequestParam(required = false) Long sessionId,
                                       @AuthenticationPrincipal CurrentUser current) {
        return feedback.list(current.user, sessionId);
    }

    @PostMapping
    public FeedbackResponse create(@Valid @RequestBody FeedbackRequest request, @AuthenticationPrincipal CurrentUser current) {
        return feedback.create(request, current.user);
    }
}
