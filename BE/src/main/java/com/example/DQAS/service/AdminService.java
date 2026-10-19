package com.example.DQAS.service;

import com.example.DQAS.domain.User;
import com.example.DQAS.domain.Role;
import com.example.DQAS.domain.DocumentStatus;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.util.List;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class AdminService {
    private final UserRepository users;
    private final DocumentRepository documents;
    private final ChatSessionRepository sessions;
    private final ChatMessageRepository messages;
    private final FeedbackRepository feedback;
    private final AiProcessingLogRepository logs;
    private final PasswordEncoder encoder;
    private final DocumentService documentService;
    private final ChatService chatService;

    public AdminService(UserRepository users, DocumentRepository documents, ChatSessionRepository sessions,
                        ChatMessageRepository messages, FeedbackRepository feedback, AiProcessingLogRepository logs,
                        PasswordEncoder encoder, DocumentService documentService, ChatService chatService) {
        this.users = users;
        this.documents = documents;
        this.sessions = sessions;
        this.messages = messages;
        this.feedback = feedback;
        this.logs = logs;
        this.encoder = encoder;
        this.documentService = documentService;
        this.chatService = chatService;
    }

    public List<UserResponse> users() { return users.findAll().stream().map(UserResponse::from).toList(); }

    public UserResponse user(Long id) {
        return UserResponse.from(users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found")));
    }

    @Transactional
    public UserResponse createUser(CreateUserRequest request) {
        String username = request.username().trim();
        String email = request.email().trim();
        if (users.existsByUsername(username)) throw new ApiException(HttpStatus.CONFLICT, "Username already exists");
        if (users.existsByEmail(email)) throw new ApiException(HttpStatus.CONFLICT, "Email already exists");

        User user = new User();
        user.username = username;
        user.email = email;
        user.passwordHash = encoder.encode(request.password());
        user.role = request.role() == null ? Role.USER : request.role();
        user.enabled = request.enabled() == null || request.enabled();
        return UserResponse.from(users.save(user));
    }

    @Transactional
    public UserResponse updateUser(Long id, UpdateUserRequest request, Long actorId) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        if (request.username() != null && !request.username().isBlank()) {
            String username = request.username().trim();
            if (!username.equals(u.username) && users.existsByUsernameAndIdNot(username, id)) {
                throw new ApiException(HttpStatus.CONFLICT, "Username already exists");
            }
            u.username = username;
        }
        if (request.email() != null && !request.email().isBlank()) {
            String email = request.email().trim();
            if (!email.equals(u.email) && users.existsByEmailAndIdNot(email, id)) {
                throw new ApiException(HttpStatus.CONFLICT, "Email already exists");
            }
            u.email = email;
        }
        if (request.role() == Role.USER || Boolean.FALSE.equals(request.enabled())) {
            preventSelfAdminLockout(u, actorId, false);
        }
        if (request.role() != null) u.role = request.role();
        if (request.enabled() != null) u.enabled = request.enabled();
        if (request.password() != null && !request.password().isBlank()) {
            if (request.password().length() < 6) throw new ApiException(HttpStatus.BAD_REQUEST, "Password must be at least 6 characters");
            u.passwordHash = encoder.encode(request.password());
        }
        return UserResponse.from(u);
    }

    @Transactional
    public void deleteUser(Long id, Long actorId) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        preventSelfAdminLockout(u, actorId, true);
        User actor = users.findById(actorId).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Current user not found"));
        feedback.deleteByUserId(id);
        List.copyOf(sessions.findByOwnerIdOrderByUpdatedAtDesc(id)).forEach(session -> chatService.delete(session.id, actor));
        List.copyOf(documents.findByOwnerIdOrderByCreatedAtDesc(id)).forEach(document -> documentService.delete(document.id, actor));
        users.delete(u);
    }

    @Transactional
    public UserResponse setEnabled(Long id, boolean enabled, Long actorId) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        if (!enabled) preventSelfAdminLockout(u, actorId, false);
        u.enabled = enabled;
        return UserResponse.from(u);
    }

    @Transactional
    public UserResponse setRole(Long id, Role role, Long actorId) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        if (role == Role.USER) preventSelfAdminLockout(u, actorId, false);
        u.role = role;
        return UserResponse.from(u);
    }

    private void preventSelfAdminLockout(User user, Long actorId, boolean deleting) {
        if (user.id != null && user.id.equals(actorId)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, deleting ? "Cannot delete your own account" : "Cannot remove your own admin access");
        }
        if (user.role == Role.ADMIN && user.enabled && users.countByRoleAndEnabledTrue(Role.ADMIN) <= 1) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "At least one enabled admin account is required");
        }
    }

    public List<DocumentResponse> documents() {
        return documents.findAll().stream().map(DocumentResponse::from).toList();
    }

    public DocumentResponse document(Long id) {
        return DocumentResponse.from(documents.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Document not found")));
    }

    public List<DocumentResponse> documentsByStatus(DocumentStatus status) {
        return documents.findAll().stream().filter(d -> d.status == status).map(DocumentResponse::from).toList();
    }

    public void deleteDocument(Long id) { documents.deleteById(id); }

    public DashboardResponse dashboard() {
        return new DashboardResponse(users.count(), documents.count(), sessions.count(), messages.count(), feedback.count());
    }

    public List<AiLogResponse> aiLogs() {
        return logs.findRecentWithLinks(PageRequest.of(0, 100)).stream().map(AiLogResponse::from).toList();
    }
}
