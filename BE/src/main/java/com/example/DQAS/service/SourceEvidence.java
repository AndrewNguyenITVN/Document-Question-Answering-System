package com.example.DQAS.service;

import com.example.DQAS.domain.DocumentChunk;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

/**
 * Matches a source quote returned by the AI service to the stored text it was taken from.
 *
 * <p>The AI service numbers chunks independently of the stored document chunks, so its chunk index
 * can point at a neighbouring chunk. Its quote is the start of the parent passage supplied to the
 * reader, which makes it the reliable key for finding the evidence. For sources saved without the exact
 * reader text, the reader saw an unknown window of that parent, so the context approximates it with the
 * rest of the page, capped at the largest window the reader is configured to receive.
 */
final class SourceEvidence {
    static final int QUOTE_HEAD_LENGTH = 80;
    static final int CONTEXT_MAX_CHARS = 2500;
    private static final int MIN_OVERLAP = 20;
    private static final int MAX_OVERLAP = 600;

    private SourceEvidence() {}

    static String normalize(String text) {
        return text == null ? "" : text.replaceAll("\\s+", " ").strip();
    }

    /** Leading part of the quote used for matching, or null when there is nothing to match. */
    static String quoteHead(String quote) {
        String normalized = normalize(quote);
        if (normalized.isEmpty()) return null;
        return normalized.length() > QUOTE_HEAD_LENGTH ? normalized.substring(0, QUOTE_HEAD_LENGTH) : normalized;
    }

    static boolean contains(DocumentChunk chunk, String head) {
        return chunk != null && head != null && normalize(chunk.content).contains(head);
    }

    static Optional<DocumentChunk> firstContaining(List<DocumentChunk> candidates, String head) {
        if (head == null) return Optional.empty();
        return candidates.stream().filter(chunk -> contains(chunk, head)).findFirst();
    }

    /** Page text from the evidence chunk onward, with the overlap between consecutive chunks removed. */
    static String contextFrom(List<DocumentChunk> pageChunks, DocumentChunk evidence) {
        int start = -1;
        for (int i = 0; i < pageChunks.size(); i++) {
            if (Objects.equals(pageChunks.get(i).id, evidence.id)) {
                start = i;
                break;
            }
        }
        List<DocumentChunk> ordered = start < 0 ? List.of(evidence) : pageChunks.subList(start, pageChunks.size());
        StringBuilder text = new StringBuilder();
        for (DocumentChunk chunk : ordered) {
            String next = normalize(chunk.content);
            if (next.isEmpty()) continue;
            int overlap = overlap(text, next);
            if (text.length() > 0 && overlap == 0) text.append(' ');
            text.append(next, overlap, next.length());
            if (text.length() >= CONTEXT_MAX_CHARS) break;
        }
        return text.length() > CONTEXT_MAX_CHARS ? text.substring(0, CONTEXT_MAX_CHARS) : text.toString();
    }

    /** Length of the longest prefix of {@code next} that repeats the end of {@code text}. */
    static int overlap(CharSequence text, String next) {
        int max = Math.min(MAX_OVERLAP, Math.min(text.length(), next.length()));
        String tail = text.subSequence(text.length() - max, text.length()).toString();
        for (int length = max; length >= MIN_OVERLAP; length--) {
            if (tail.endsWith(next.substring(0, length))) return length;
        }
        return 0;
    }
}
