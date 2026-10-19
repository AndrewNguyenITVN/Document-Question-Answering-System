package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.example.DQAS.domain.*;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

/** Reproduces sources whose stored chunk link points at a neighbouring chunk instead of the quoted text. */
@SpringBootTest
@Transactional
class ChatSourceEvidenceIntegrationTest {
    @Autowired private ChatService chatService;
    @Autowired private EntityManager em;

    @Test
    void sourcesResolveTheChunkThatContainsTheirQuote() {
        User owner = new User();
        owner.username = "evidence-owner";
        owner.email = "evidence-owner@test.local";
        owner.passwordHash = "x";
        em.persist(owner);
        Document document = new Document();
        document.owner = owner;
        document.title = "Survey";
        document.originalFilename = "survey.pdf";
        document.storedFilename = "survey.pdf";
        document.storagePath = "survey.pdf";
        em.persist(document);
        DocumentChunk table = chunk(document, 0, 3, "Dataset Task Input Modality FinQA TAT-QA");
        DocumentChunk related = chunk(document, 1, 3, "2 Related Work\nFinancial QA Benchmarks. Early   benchmarks such as FinQA shift to numerical QA.");
        DocumentChunk other = chunk(document, 2, 3, "Figure 2: Illustration of the construction steps.");
        ChatSession session = new ChatSession();
        session.owner = owner;
        session.title = "Evidence";
        em.persist(session);
        ChatMessage answer = new ChatMessage();
        answer.chatSession = session;
        answer.role = MessageRole.ASSISTANT;
        answer.content = "FinQA [survey.pdf, page 3]";
        em.persist(answer);

        ChatSource misLinked = source(answer, document, other, 3, "2 Related Work Financial QA Benchmarks. Early benchmarks such as FinQA");
        ChatSource correct = source(answer, document, table, 3, "Dataset Task Input Modality");
        ChatSource unmatched = source(answer, document, other, 3, "Text that is not on this page at all");
        ChatSource withoutQuote = source(answer, document, other, 3, null);
        ChatSource recorded = source(answer, document, other, 3, "2 Related Work Financial QA Benchmarks. Early benchmarks such as FinQA");
        recorded.readerContext = "Early benchmarks such as FinQA\nshift to numerical QA.";
        ChatSource recordedUnmatched = source(answer, document, other, 3, "Text that is not on this page at all");
        recordedUnmatched.readerContext = "Text that is not on this page at all";
        em.flush();
        em.clear();

        var sources = chatService.messages(session.id, owner).get(0).sources();

        var resolved = sources.stream().filter(s -> s.id().equals(misLinked.id)).findFirst().orElseThrow();
        assertEquals(related.id, resolved.chunkId());
        // The reader sees the parent passage, so the context continues with the rest of the page.
        assertEquals("2 Related Work Financial QA Benchmarks. Early benchmarks such as FinQA shift to numerical QA. "
                + "Figure 2: Illustration of the construction steps.", resolved.context());
        assertEquals(table.id, sources.stream().filter(s -> s.id().equals(correct.id)).findFirst().orElseThrow().chunkId());
        var missing = sources.stream().filter(s -> s.id().equals(unmatched.id)).findFirst().orElseThrow();
        assertNull(missing.chunkId());
        assertNull(missing.context());
        assertEquals("Survey", missing.documentTitle());
        assertEquals(other.id, sources.stream().filter(s -> s.id().equals(withoutQuote.id)).findFirst().orElseThrow().chunkId());
        assertFalse(resolved.exactContext());

        // Text recorded from the reader prompt replaces the page approximation, even when no chunk matches.
        var exact = sources.stream().filter(s -> s.id().equals(recorded.id)).findFirst().orElseThrow();
        assertEquals(related.id, exact.chunkId());
        assertEquals("Early benchmarks such as FinQA shift to numerical QA.", exact.context());
        assertTrue(exact.exactContext());
        var exactUnmatched = sources.stream().filter(s -> s.id().equals(recordedUnmatched.id)).findFirst().orElseThrow();
        assertNull(exactUnmatched.chunkId());
        assertEquals("Text that is not on this page at all", exactUnmatched.context());
        assertTrue(exactUnmatched.exactContext());
    }

    private DocumentChunk chunk(Document document, int index, int page, String content) {
        DocumentChunk chunk = new DocumentChunk();
        chunk.document = document;
        chunk.chunkIndex = index;
        chunk.pageNumber = page;
        chunk.content = content;
        em.persist(chunk);
        return chunk;
    }

    private ChatSource source(ChatMessage message, Document document, DocumentChunk chunk, int page, String quote) {
        ChatSource source = new ChatSource();
        source.message = message;
        source.document = document;
        source.chunk = chunk;
        source.pageNumber = page;
        source.quote = quote;
        em.persist(source);
        return source;
    }
}
