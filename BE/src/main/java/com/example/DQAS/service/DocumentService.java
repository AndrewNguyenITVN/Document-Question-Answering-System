package com.example.DQAS.service;

import com.example.DQAS.client.AiClient;
import com.example.DQAS.domain.Category;
import com.example.DQAS.domain.Document;
import com.example.DQAS.domain.DocumentStatus;
import com.example.DQAS.domain.DocumentTag;
import com.example.DQAS.domain.Tag;
import com.example.DQAS.domain.User;
import com.example.DQAS.dto.ApiDtos.AiDeleteIndexRequest;
import com.example.DQAS.dto.ApiDtos.ChunkResponse;
import com.example.DQAS.dto.ApiDtos.DocumentResponse;
import com.example.DQAS.dto.ApiDtos.SetDocumentTagsRequest;
import com.example.DQAS.dto.ApiDtos.TagResponse;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.AiProcessingLogRepository;
import com.example.DQAS.repository.CategoryRepository;
import com.example.DQAS.repository.ChatSessionDocumentRepository;
import com.example.DQAS.repository.ChatSourceRepository;
import com.example.DQAS.repository.DocumentChunkRepository;
import com.example.DQAS.repository.DocumentRepository;
import com.example.DQAS.repository.DocumentTagRepository;
import com.example.DQAS.repository.TagRepository;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
import java.util.List;
import java.util.Objects;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.multipart.MultipartFile;

@Service
@Transactional(readOnly = true)
public class DocumentService {
    private final DocumentRepository documents;
    private final CategoryRepository categories;
    private final TagRepository tags;
    private final DocumentTagRepository documentTags;
    private final DocumentChunkRepository chunks;
    private final AiProcessingLogRepository logs;
    private final ChatSourceRepository sources;
    private final ChatSessionDocumentRepository sessionDocuments;
    private final AccessService access;
    private final AiClient aiClient;
    private final DocumentProcessingService processingService;
    private final Path storageRoot;

    public DocumentService(
            DocumentRepository documents,
            CategoryRepository categories,
            TagRepository tags,
            DocumentTagRepository documentTags,
            DocumentChunkRepository chunks,
            AiProcessingLogRepository logs,
            ChatSourceRepository sources,
            ChatSessionDocumentRepository sessionDocuments,
            AccessService access,
            AiClient aiClient,
            DocumentProcessingService processingService,
            Path storageRoot) {
        this.documents = documents;
        this.categories = categories;
        this.tags = tags;
        this.documentTags = documentTags;
        this.chunks = chunks;
        this.logs = logs;
        this.sources = sources;
        this.sessionDocuments = sessionDocuments;
        this.access = access;
        this.aiClient = aiClient;
        this.processingService = processingService;
        this.storageRoot = storageRoot;
    }

    public List<DocumentResponse> list(User user) {
        return list(user, false);
    }

    /** With {@code ownOnly}, an administrator gets only their own documents, like any other user. */
    public List<DocumentResponse> list(User user, boolean ownOnly) {
        var list = access.admin(user) && !ownOnly ? documents.findAll() : documents.findByOwnerIdOrderByCreatedAtDesc(user.id);
        return list.stream().map(DocumentResponse::from).toList();
    }

    public DocumentResponse get(Long id, User user) {
        return DocumentResponse.from(access.document(id, user));
    }

    public Document raw(Long id, User user) {
        return access.document(id, user);
    }

    public List<ChunkResponse> chunks(Long documentId, User user) {
        access.document(documentId, user);
        return chunks.findByDocumentIdOrderByChunkIndexAsc(documentId).stream()
                .map(ChunkResponse::from)
                .toList();
    }

    @Transactional
    public DocumentResponse upload(MultipartFile file, String title, Long categoryId, User user) {
        if (file.isEmpty()) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "File is empty");
        }
        try {
            Category category = categoryId == null ? null : categories.findById(categoryId)
                    .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Category not found"));
            String original = Objects.requireNonNullElse(file.getOriginalFilename(), "document");
            String stored = UUID.randomUUID() + "-" + original;
            Path target = storageRoot.resolve(stored).normalize();
            if (!target.startsWith(storageRoot)) {
                throw new ApiException(HttpStatus.BAD_REQUEST, "Invalid file path");
            }
            Files.copy(file.getInputStream(), target, StandardCopyOption.REPLACE_EXISTING);

            Document doc = new Document();
            doc.owner = user;
            doc.category = category;
            doc.title = title == null || title.isBlank() ? original : title.trim();
            doc.originalFilename = original;
            doc.storedFilename = stored;
            doc.storagePath = target.toString();
            doc.contentType = file.getContentType();
            doc.sizeBytes = file.getSize();
            markQueued(doc);
            documents.save(doc);
            enqueueAfterCommit(doc.id);
            return DocumentResponse.from(doc);
        } catch (ApiException e) {
            throw e;
        } catch (Exception e) {
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Upload failed: " + e.getMessage());
        }
    }

    @Transactional
    public DocumentResponse update(Long id, String title, Long categoryId, User user) {
        Document doc = access.document(id, user);
        if (title != null && !title.isBlank()) {
            doc.title = title.trim();
        }
        if (categoryId != null) {
            doc.category = categories.findById(categoryId)
                    .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Category not found"));
        }
        return DocumentResponse.from(doc);
    }

    @Transactional
    public DocumentResponse reprocess(Long id, User user) {
        Document doc = access.document(id, user);
        try {
            aiClient.deleteDocumentIndex(new AiDeleteIndexRequest(doc.owner.getId(), doc.id, List.of(doc.id), false));
        } catch (Exception ignored) {
            // Reprocessing can still continue; the AI service replaces the index for the document.
        }
        sources.deleteByDocumentId(id);
        chunks.deleteByDocumentId(id);
        markQueued(doc);
        documents.save(doc);
        enqueueAfterCommit(doc.id);
        return DocumentResponse.from(doc);
    }

    @Transactional
    public void delete(Long id, User user) {
        Document doc = access.document(id, user);
        try {
            aiClient.deleteDocumentIndex(new AiDeleteIndexRequest(doc.owner.getId(), doc.id, List.of(doc.id), true));
        } catch (Exception ignored) {
            // Deleting local state should not be blocked by AI index cleanup.
        }
        sources.deleteByDocumentId(id);
        sessionDocuments.deleteByDocumentId(id);
        documentTags.deleteByDocumentId(id);
        chunks.deleteByDocumentId(id);
        logs.clearDocument(id);
        try {
            Files.deleteIfExists(Path.of(doc.storagePath));
        } catch (Exception ignored) {
            // Keep delete idempotent for missing files.
        }
        documents.delete(doc);
    }

    @Transactional
    public List<TagResponse> setTags(Long documentId, SetDocumentTagsRequest request, User user) {
        Document doc = access.document(documentId, user);
        documentTags.findByDocumentId(documentId).forEach(documentTags::delete);
        if (request.tagIds() != null) {
            for (Long tagId : request.tagIds()) {
                Tag tag = tags.findById(tagId)
                        .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Tag not found"));
                DocumentTag dt = new DocumentTag();
                dt.document = doc;
                dt.tag = tag;
                documentTags.save(dt);
            }
        }
        return documentTags.findByDocumentId(documentId).stream()
                .map(dt -> TagResponse.from(dt.tag))
                .toList();
    }

    @Transactional
    public void removeTag(Long documentId, Long tagId, User user) {
        access.document(documentId, user);
        documentTags.deleteByDocumentIdAndTagId(documentId, tagId);
    }

    private void markQueued(Document doc) {
        doc.status = DocumentStatus.PROCESSING;
        doc.failureReason = null;
        doc.processingStep = "QUEUED";
        doc.processingProgressPercent = 0;
        doc.processingAttempt = 0;
        doc.processingStartedAt = Instant.now();
        doc.processingFinishedAt = null;
    }

    private void enqueueAfterCommit(Long documentId) {
        if (!TransactionSynchronizationManager.isSynchronizationActive()) {
            processingService.processAsync(documentId);
            return;
        }
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override
            public void afterCommit() {
                processingService.processAsync(documentId);
            }
        });
    }
}
