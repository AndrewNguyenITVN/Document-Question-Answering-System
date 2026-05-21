package com.example.DQAS.service;

import com.example.DQAS.domain.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

@Service
public class AccessService {
    private final DocumentRepository documents;
    private final ChatSessionRepository sessions;

    public AccessService(DocumentRepository documents, ChatSessionRepository sessions) {
        this.documents = documents;
        this.sessions = sessions;
    }

    public boolean admin(User user) { return user.role == Role.ADMIN; }

    public Document document(Long id, User user) {
        Document doc = documents.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Document not found"));
        if (!admin(user) && !doc.owner.id.equals(user.id)) throw new ApiException(HttpStatus.FORBIDDEN, "Forbidden");
        return doc;
    }

    public ChatSession session(Long id, User user) {
        ChatSession session = sessions.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Chat session not found"));
        if (!admin(user) && !session.owner.id.equals(user.id)) throw new ApiException(HttpStatus.FORBIDDEN, "Forbidden");
        return session;
    }
}
