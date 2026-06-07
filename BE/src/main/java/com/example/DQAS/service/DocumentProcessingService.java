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
import java.time.Instant;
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

    public DocumentProcessingService(
            DocumentRepository documents,
            DocumentChunkRepository chunks,
            AiProcessingLogRepository logs,
            AiClient aiClient,
            TransactionTemplate transactions) {
        this.documents = documents;
        this.chunks = chunks;
        this.logs = logs;
        this.aiClient = aiClient;
        this.transactions = transactions;
    }

    @Async("documentProcessingExecutor")
    public void processAsync(Long documentId) {
        for (int attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
            long started = System.currentTimeMillis();
            try {
                if (!documents.existsById(documentId)) {
                    return;
                }
                markAttemptStarted(documentId, attempt);
                AiProcessResponse response = callAiService(documentId);
                if (!documents.existsById(documentId)) {
                    return;
                }
                saveSuccessfulResult(documentId, response, started);
                return;
            } catch (ProcessingCancelledException exc) {
                return;
            } catch (Exception exc) {
                if (!documents.existsById(documentId)) {
                    return;
                }
                boolean retry = attempt < MAX_ATTEMPTS;
                saveFailedAttempt(documentId, attempt, retry, exc, started);
                if (!retry) {
                    return;
                }
            }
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
        Document doc = updateStep(documentId, "OCR_AND_CHUNKING", 25);
        AiProcessResponse response = aiClient.processDocument(new AiProcessRequest(
                doc.id,
                doc.owner.id,
                doc.storagePath,
                doc.originalFilename,
                doc.contentType));
        if (response == null) {
            throw new IllegalStateException("AI service returned an empty response");
        }
        if (response.error() != null && !response.error().isBlank()) {
            throw new IllegalStateException(response.error());
        }
        if ("CANCELLED".equalsIgnoreCase(response.status())) {
            throw new ProcessingCancelledException();
        }
        updateStep(documentId, "EMBEDDING_INDEXING", 75);
        return response;
    }

    private Document updateStep(Long documentId, String step, int progress) {
        return transactions.execute(status -> {
            Document doc = documents.findById(documentId).orElseThrow();
            doc.processingStep = step;
            doc.processingProgressPercent = progress;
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
                    chunk.content = c.content() == null ? c.textContent() : c.content();
                    chunk.pageNumber = c.pageNumber();
                    chunk.layoutType = c.layoutType();
                    chunk.imageDescription = c.imageDescription();
                    chunk.tokenCount = c.tokenCount();
                    chunk.bbox = c.bbox();
                    chunk.metadataJson = c.metadataJson();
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
}
