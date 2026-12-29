package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.example.DQAS.domain.Document;
import com.example.DQAS.domain.Role;
import com.example.DQAS.domain.User;
import com.example.DQAS.dto.ApiDtos.DocumentResponse;
import com.example.DQAS.repository.ChatSessionRepository;
import com.example.DQAS.repository.DocumentRepository;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;

class DocumentServiceListTest {
    private final DocumentRepository documents = mock(DocumentRepository.class);
    private final DocumentService service = new DocumentService(documents, null, null, null, null, null, null, null,
            new AccessService(documents, mock(ChatSessionRepository.class)), null, null, Path.of("."));

    @Test
    void administratorSeesEveryUsersDocumentsByDefault() {
        User admin = user(1L, Role.ADMIN);
        when(documents.findAll()).thenReturn(List.of(document(10L, admin), document(20L, user(2L, Role.USER))));

        assertEquals(List.of(10L, 20L), ids(service.list(admin)));
    }

    @Test
    void administratorAsksForOwnDocumentsForAChatSession() {
        User admin = user(1L, Role.ADMIN);
        when(documents.findByOwnerIdOrderByCreatedAtDesc(1L)).thenReturn(List.of(document(10L, admin)));

        assertEquals(List.of(10L), ids(service.list(admin, true)));
        verify(documents, never()).findAll();
    }

    @Test
    void regularUserAlwaysSeesOnlyOwnDocuments() {
        User owner = user(2L, Role.USER);
        when(documents.findByOwnerIdOrderByCreatedAtDesc(2L)).thenReturn(List.of(document(20L, owner)));

        assertEquals(List.of(20L), ids(service.list(owner, false)));
        assertEquals(List.of(20L), ids(service.list(owner, true)));
        verify(documents, never()).findAll();
    }

    private static User user(Long id, Role role) {
        User user = new User();
        user.id = id;
        user.role = role;
        return user;
    }

    private static Document document(Long id, User owner) {
        Document document = new Document();
        document.id = id;
        document.owner = owner;
        document.title = "doc " + id;
        return document;
    }

    private static List<Long> ids(List<DocumentResponse> responses) {
        return responses.stream().map(DocumentResponse::id).toList();
    }
}
