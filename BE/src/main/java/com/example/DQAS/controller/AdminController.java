package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.domain.DocumentStatus;
import com.example.DQAS.domain.FeedbackRating;
import com.example.DQAS.domain.FeedbackReason;
import com.example.DQAS.domain.Role;
import com.example.DQAS.security.CurrentUser;
import com.example.DQAS.service.AdminService;
import com.example.DQAS.service.FeedbackService;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/admin")
public class AdminController {
    private final AdminService admin;
    private final FeedbackService feedback;

    public AdminController(AdminService admin, FeedbackService feedback) {
        this.admin = admin;
        this.feedback = feedback;
    }

    @GetMapping("/users")
    public List<UserResponse> users() { return admin.users(); }

    @GetMapping("/users/{id}")
    public UserResponse user(@PathVariable Long id) { return admin.user(id); }

    @PostMapping("/users")
    public UserResponse createUser(@Valid @RequestBody CreateUserRequest request) {
        return admin.createUser(request);
    }

    @PatchMapping("/users/{id}")
    public UserResponse updateUser(@PathVariable Long id, @RequestBody UpdateUserRequest request,
                                   @AuthenticationPrincipal CurrentUser current) {
        return admin.updateUser(id, request, current.user.id);
    }

    @DeleteMapping("/users/{id}")
    public void deleteUser(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        admin.deleteUser(id, current.user.id);
    }

    @PutMapping("/users/{id}/lock")
    public UserResponse lockUser(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return admin.setEnabled(id, false, current.user.id);
    }

    @PutMapping("/users/{id}/unlock")
    public UserResponse unlockUser(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return admin.setEnabled(id, true, current.user.id);
    }

    @PutMapping("/users/{id}/role")
    public UserResponse setRole(@PathVariable Long id, @RequestParam Role role, @AuthenticationPrincipal CurrentUser current) {
        return admin.setRole(id, role, current.user.id);
    }

    @GetMapping("/dashboard")
    public DashboardResponse dashboard() { return admin.dashboard(); }

    @GetMapping("/dashboard/summary")
    public DashboardResponse dashboardSummary() { return admin.dashboard(); }

    @GetMapping("/documents")
    public List<DocumentResponse> documents() { return admin.documents(); }

    @GetMapping("/documents/{id}")
    public DocumentResponse document(@PathVariable Long id) { return admin.document(id); }

    @GetMapping("/documents/status/{status}")
    public List<DocumentResponse> documentsByStatus(@PathVariable DocumentStatus status) { return admin.documentsByStatus(status); }

    @DeleteMapping("/documents/{id}")
    public void deleteDocument(@PathVariable Long id) { admin.deleteDocument(id); }

    @GetMapping("/ai-logs")
    public List<AiLogResponse> aiLogs() { return admin.aiLogs(); }

    @GetMapping("/feedback")
    public List<AdminFeedbackResponse> feedback(@RequestParam(required = false) FeedbackRating rating,
                                                @RequestParam(required = false) FeedbackReason reason) {
        return feedback.adminList(rating, reason);
    }
}
