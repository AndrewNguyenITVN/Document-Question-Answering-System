package com.example.DQAS.service;

import com.example.DQAS.client.AiClient;
import com.example.DQAS.domain.AiLogStatus;
import com.example.DQAS.domain.AiProcessingLog;
import com.example.DQAS.domain.Document;
import com.example.DQAS.domain.DocumentChunk;
import com.example.DQAS.domain.DocumentStatus;
import com.example.DQAS.dto.ApiDtos.AiChunk;
import com.example.DQAS.dto.ApiDtos.AiProcessRequest;
import com.example.DQAS.dto.ApiDtos.AiProcessResponse;
import com.example.DQAS.repository.AiProcessingLogRepository;
import com.example.DQAS.repository.DocumentChunkRepository;
import com.example.DQAS.repository.DocumentRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class DocumentProcessingService {
    private static final int MAX_ATTEMPTS = 3;

    private final DocumentRepository documents;
    private final DocumentChunkRepository chunks;
    private final AiProcessingLogRepository logs;
    private final AiClient aiClient;
    private final TransactionTemplate transactions;
    private final int pageBatchSize;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public DocumentProcessingService(
            DocumentRepository documents,
            DocumentChunkRepository chunks,
            AiProcessingLogRepository logs,
            AiClient aiClient,
            TransactionTemplate transactions,
            @Value("${app.document-processing.page-batch-size:10}") int pageBatchSize) {
        this.documents = documents;
        this.chunks = chunks;
        this.logs = logs;
        this.aiClient = aiClient;
        this.transactions = transactions;
        this.pageBatchSize = Math.max(1, pageBatchSize);
    }

    @Async("documentProcessingExecutor")
    public void processAsync(Long documentId) {
        long started = System.currentTimeMillis();
        try {
            if (!documents.existsById(documentId)) {
                return;
            }
            markAttemptStarted(documentId, 1);
            AiProcessResponse response = callAiService(documentId);
            if (!documents.existsById(documentId)) {
                return;
            }
            saveSuccessfulResult(documentId, response, started);
        } catch (ProcessingCancelledException exc) {
            return;
        } catch (Exception exc) {
            if (!documents.existsById(documentId)) {
                return;
            }
            saveFailedAttempt(documentId, 1, false, exc, started);
        }
    }

    private void markAttemptStarted(Long documentId, int attempt) {
        transactions.executeWithoutResult(status -> {
            Document doc = documents.findById(documentId).orElseThrow();
            doc.status = DocumentStatus.PROCESSING;
            doc.failureReason = null;
            doc.processingAttempt = attempt;
            doc.processingStep = attempt == 1 ? "QUEUED" : "RETRYING";
            doc.processingProgressPercent = 5;
            doc.processingStartedAt = doc.processingStartedAt == null ? Instant.now() : doc.processingStartedAt;
            doc.processingFinishedAt = null;
            documents.save(doc);
        });
    }

    private AiProcessResponse callAiService(Long documentId) {
        Document doc = updateStep(documentId, "OCR_AND_CHUNKING", 10);
        List<AiChunk> allChunks = new ArrayList<>();
        Integer totalPages = null;
        int pageStart = 1;
        int chunkIndexOffset = 0;
        Map<String, Object> sectionState = Map.of();

        while (true) {
            int pageEnd = pageStart + pageBatchSize - 1;
            int batchStartProgress = totalPages == null
                    ? 10
                    : Math.min(74, 10 + (int) Math.floor(((pageStart - 1) * 60.0) / totalPages));
            updateStep(
                    documentId,
                    "OCR_AND_CHUNKING " + pageStart + "-" + pageEnd + "/" + (totalPages == null ? "?" : totalPages),
                    batchStartProgress);
            AiProcessResponse response = processBatchWithRetry(doc, pageStart, pageEnd, chunkIndexOffset, sectionState);

            if (response.totalPages() != null) {
                totalPages = response.totalPages();
            }
            List<AiChunk> batchChunks = response.chunks() == null ? List.of() : response.chunks();
            allChunks.addAll(batchChunks);
            sectionState = extractSectionState(batchChunks, sectionState);
            chunkIndexOffset += batchChunks.size();

            int processedEnd = totalPages == null ? pageEnd : Math.min(pageEnd, totalPages);
            int progress = totalPages == null ? 10 : Math.min(74, 10 + (int) Math.ceil((processedEnd * 60.0) / totalPages));
            updateStep(documentId, "OCR_AND_CHUNKING " + processedEnd + "/" + (totalPages == null ? "?" : totalPages), progress);

            if (totalPages == null || processedEnd >= totalPages) {
                break;
            }
            pageStart = pageEnd + 1;
        }

        if (allChunks.isEmpty()) {
            throw new IllegalStateException("No text chunks extracted from document. OCR may have failed or the file is empty.");
        }
        updateStep(documentId, "EMBEDDING_INDEXING", 75);
        return new AiProcessResponse("READY", totalPages, totalPages, allChunks, null);
    }

    private AiProcessResponse processBatchWithRetry(
            Document doc,
            int pageStart,
            int pageEnd,
            int chunkIndexOffset,
            Map<String, Object> sectionState) {
        RuntimeException lastError = null;
        for (int batchAttempt = 1; batchAttempt <= MAX_ATTEMPTS; batchAttempt++) {
            try {
                AiProcessResponse response = aiClient.processDocument(new AiProcessRequest(
                        doc.id,
                        doc.owner.getId(),
                        doc.storagePath,
                        doc.originalFilename,
                        doc.contentType,
                        pageStart,
                        pageEnd,
                        chunkIndexOffset,
                        sectionState));
                if (response == null) {
                    throw new IllegalStateException("AI service returned an empty response");
                }
                if (response.error() != null && !response.error().isBlank()) {
                    throw new IllegalStateException(response.error());
                }
                if ("CANCELLED".equalsIgnoreCase(response.status())) {
                    throw new ProcessingCancelledException();
                }
                return response;
            } catch (ProcessingCancelledException exc) {
                throw exc;
            } catch (RuntimeException exc) {
                lastError = exc;
                if (batchAttempt >= MAX_ATTEMPTS) {
                    break;
                }
                updateStep(doc.id, "RETRYING pages " + pageStart + "-" + pageEnd + " (" + (batchAttempt + 1) + "/" + MAX_ATTEMPTS + ")", null);
            }
        }
        throw lastError == null ? new IllegalStateException("AI batch processing failed") : lastError;
    }

    private Map<String, Object> extractSectionState(List<AiChunk> batchChunks, Map<String, Object> fallback) {
        for (int index = batchChunks.size() - 1; index >= 0; index--) {
            String metadata = batchChunks.get(index).metadataJson();
            if (metadata == null || metadata.isBlank()) {
                continue;
            }
            try {
                JsonNode node = objectMapper.readTree(metadata);
                Map<String, Object> state = new LinkedHashMap<>();
                copyText(node, state, "sectionNumber");
                copyText(node, state, "sectionTitle");
                copyText(node, state, "sectionKey");
                if (node.hasNonNull("sectionChunkIndex")) {
                    state.put("sectionChunkIndex", node.get("sectionChunkIndex").asInt());
                }
                if (node.has("headingPath") && node.get("headingPath").isArray()) {
                    List<String> headings = new ArrayList<>();
                    node.get("headingPath").forEach(value -> headings.add(value.asText()));
                    state.put("headingPath", headings);
                }
                return state;
            } catch (Exception ignored) {
                // Optional metadata continuity must never make ingestion fail.
            }
        }
        return fallback;
    }

    private static void copyText(JsonNode node, Map<String, Object> target, String field) {
        if (node.hasNonNull(field) && !node.get(field).asText().isBlank()) {
            target.put(field, node.get(field).asText());
        }
    }

    private Document updateStep(Long documentId, String step, Integer progress) {
        return transactions.execute(status -> {
            Document doc = documents.findById(documentId).orElseThrow();
            doc.processingStep = step;
            if (progress != null) {
                doc.processingProgressPercent = progress;
            }
            if ("EMBEDDING_INDEXING".equals(step)) {
                doc.status = DocumentStatus.EMBEDDING_COMPLETED;
            } else {
                doc.status = DocumentStatus.PROCESSING;
            }
            return documents.save(doc);
        });
    }

    private void saveSuccessfulResult(Long documentId, AiProcessResponse response, long started) {
        transactions.executeWithoutResult(status -> {
            Document doc = documents.findById(documentId).orElseThrow();
            chunks.deleteByDocumentId(doc.id);
            if (response.chunks() != null) {
            for (AiChunk c : response.chunks()) {
                DocumentChunk chunk = new DocumentChunk();
                chunk.document = doc;
                chunk.chunkIndex = c.chunkIndex();
                chunk.content = sanitizeForPostgres(c.content() == null ? c.textContent() : c.content());
                chunk.pageNumber = c.pageNumber();
                chunk.layoutType = sanitizeForPostgres(c.layoutType());
                chunk.imageDescription = sanitizeForPostgres(c.imageDescription());
                chunk.tokenCount = c.tokenCount();
                chunk.bbox = sanitizeForPostgres(c.bbox());
                chunk.metadataJson = sanitizeForPostgres(c.metadataJson());
                chunks.save(chunk);
            }
            }

            doc.status = DocumentStatus.READY;
            doc.processingStep = "READY";
            doc.processingProgressPercent = 100;
            doc.processingFinishedAt = Instant.now();
            doc.failureReason = null;
            documents.save(doc);

            AiProcessingLog log = new AiProcessingLog();
            log.document = doc;
            log.operation = "DOCUMENT_PROCESS";
            log.status = AiLogStatus.SUCCESS;
            log.durationMs = System.currentTimeMillis() - started;
            log.responsePayload = response.status();
            logs.save(log);
        });
    }

    private void saveFailedAttempt(Long documentId, int attempt, boolean retry, Exception exc, long started) {
        transactions.executeWithoutResult(status -> {
            Document doc = documents.findById(documentId).orElseThrow();
            doc.processingAttempt = attempt;
            doc.failureReason = exc.getMessage();
            doc.processingStep = retry ? "RETRYING" : "FAILED";
            doc.processingProgressPercent = retry ? 10 : 100;
            if (!retry) {
                doc.status = DocumentStatus.FAILED;
                doc.processingFinishedAt = Instant.now();
            } else {
                doc.status = DocumentStatus.PROCESSING;
            }
            documents.save(doc);

            AiProcessingLog log = new AiProcessingLog();
            log.document = doc;
            log.operation = retry ? "DOCUMENT_PROCESS_RETRY" : "DOCUMENT_PROCESS";
            log.status = AiLogStatus.FAILED;
            log.durationMs = System.currentTimeMillis() - started;
            log.errorMessage = exc.getMessage();
            logs.save(log);
        });
    }

    private static class ProcessingCancelledException extends RuntimeException {
    }

    private static String sanitizeForPostgres(String value) {
        if (value == null) {
            return null;
        }
        return value.replace("\u0000", "");
    }
}
