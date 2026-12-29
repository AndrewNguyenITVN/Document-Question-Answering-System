package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import com.example.DQAS.domain.DocumentChunk;
import java.util.List;
import org.junit.jupiter.api.Test;

class SourceEvidenceTest {
    @Test
    void quoteHeadIsWhitespaceNormalizedAndBounded() {
        assertNull(SourceEvidence.quoteHead("  \n "));
        assertEquals("a b", SourceEvidence.quoteHead(" a \n  b "));
        assertEquals(SourceEvidence.QUOTE_HEAD_LENGTH, SourceEvidence.quoteHead("x".repeat(200)).length());
    }

    @Test
    void contextRemovesOverlapBetweenConsecutiveChunks() {
        DocumentChunk first = chunk(1L, "Intro text. We introduce FinLongDocAgent, an agent-\nbased RAG method, a");
        DocumentChunk second = chunk(2L, "We introduce FinLongDocAgent, an agent- based RAG method, and provide analysis.");
        DocumentChunk third = chunk(3L, "Unrelated next block.");

        assertEquals("Intro text. We introduce FinLongDocAgent, an agent- based RAG method, and provide analysis. Unrelated next block.",
                SourceEvidence.contextFrom(List.of(first, second, third), first));
        assertEquals("Unrelated next block.", SourceEvidence.contextFrom(List.of(first, second, third), third));
    }

    @Test
    void contextIsCappedAndFallsBackToTheEvidenceChunk() {
        DocumentChunk large = chunk(9L, "word ".repeat(2000));
        assertEquals(SourceEvidence.CONTEXT_MAX_CHARS, SourceEvidence.contextFrom(List.of(large), large).length());
        DocumentChunk elsewhere = chunk(5L, "Only this chunk.");
        assertEquals("Only this chunk.", SourceEvidence.contextFrom(List.of(large), elsewhere));
    }

    private static DocumentChunk chunk(Long id, String content) {
        DocumentChunk chunk = new DocumentChunk();
        chunk.id = id;
        chunk.content = content;
        return chunk;
    }
}
