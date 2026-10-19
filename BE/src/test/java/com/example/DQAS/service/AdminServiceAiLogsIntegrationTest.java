package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.example.DQAS.domain.*;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

/** AI log rows reference lazily loaded documents and chats; their ids must survive Hibernate proxies. */
@SpringBootTest
@Transactional
class AdminServiceAiLogsIntegrationTest {
    @Autowired private AdminService admin;
    @Autowired private EntityManager em;

    @Test
    void aiLogsReportLinkedDocumentAndChatIds() {
        User owner = new User();
        owner.username = "ai-log-owner";
        owner.email = "ai-log-owner@test.local";
        owner.passwordHash = "x";
        em.persist(owner);
        Document document = new Document();
        document.owner = owner;
        document.title = "Report";
        document.originalFilename = "report.pdf";
        document.storedFilename = "report.pdf";
        document.storagePath = "report.pdf";
        em.persist(document);
        ChatSession session = new ChatSession();
        session.owner = owner;
        session.title = "AI log test";
        em.persist(session);
        AiProcessingLog log = new AiProcessingLog();
        log.document = document;
        log.chatSession = session;
        log.operation = "QA_STREAM";
        log.status = AiLogStatus.SUCCESS;
        em.persist(log);
        em.flush();
        em.clear();
        // A proxy already held by the persistence context is reused by later queries.
        em.getReference(Document.class, document.id);
        em.getReference(ChatSession.class, session.id);

        var row = admin.aiLogs().stream().filter(item -> item.id().equals(log.id)).findFirst().orElseThrow();

        assertEquals(document.id, row.documentId());
        assertEquals(session.id, row.chatSessionId());
    }
}
