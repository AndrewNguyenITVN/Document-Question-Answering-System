package com.example.DQAS.service;

import com.example.DQAS.domain.User;
import com.example.DQAS.domain.Role;
import com.example.DQAS.domain.DocumentStatus;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.util.List;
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

    public AdminService(UserRepository users, DocumentRepository documents, ChatSessionRepository sessions,
                        ChatMessageRepository messages, FeedbackRepository feedback, AiProcessingLogRepository logs,
                        PasswordEncoder encoder) {
        this.users = users;
        this.documents = documents;
        this.sessions = sessions;
        this.messages = messages;
        this.feedback = feedback;
        this.logs = logs;
        this.encoder = encoder;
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
        users.save(user);
        return UserResponse.from(user);
    }

    @Transactional
    public UserResponse updateUser(Long id, UpdateUserRequest request) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        if (request.username() != null && !request.username().isBlank()) {
            String username = request.username().trim();
            if (users.existsByUsernameAndIdNot(username, id)) throw new ApiException(HttpStatus.CONFLICT, "Username already exists");
            u.username = username;
        }
        if (request.email() != null && !request.email().isBlank()) {
            String email = request.email().trim();
            if (users.existsByEmailAndIdNot(email, id)) throw new ApiException(HttpStatus.CONFLICT, "Email already exists");
            u.email = email;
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
    public void deleteUser(Long id) {
        if (!users.existsById(id)) throw new ApiException(HttpStatus.NOT_FOUND, "User not found");
        users.deleteById(id);
    }

    @Transactional
    public UserResponse setEnabled(Long id, boolean enabled) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        u.enabled = enabled;
        return UserResponse.from(u);
    }

    @Transactional
    public UserResponse setRole(Long id, Role role) {
        User u = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        u.role = role;
        return UserResponse.from(u);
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
        return logs.findTop100ByOrderByCreatedAtDesc().stream().map(AiLogResponse::from).toList();
    }
}
