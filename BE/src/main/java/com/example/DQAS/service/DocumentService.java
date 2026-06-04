package com.example.DQAS.service;

import com.example.DQAS.client.AiClient;
import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.nio.file.*;
import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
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
    private final Path storageRoot;

    public DocumentService(DocumentRepository documents, CategoryRepository categories, TagRepository tags,
                           DocumentTagRepository documentTags, DocumentChunkRepository chunks,
                           AiProcessingLogRepository logs, ChatSourceRepository sources,
                           ChatSessionDocumentRepository sessionDocuments, AccessService access,
                           AiClient aiClient, Path storageRoot) {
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
        this.storageRoot = storageRoot;
    }

    public List<DocumentResponse> list(User user) {
        var list = access.admin(user) ? documents.findAll() : documents.findByOwnerIdOrderByCreatedAtDesc(user.id);
        return list.stream().map(DocumentResponse::from).toList();
    }

    public DocumentResponse get(Long id, User user) { return DocumentResponse.from(access.document(id, user)); }

    public Document raw(Long id, User user) { return access.document(id, user); }

    public List<ChunkResponse> chunks(Long documentId, User user) {
        access.document(documentId, user);
        return chunks.findByDocumentIdOrderByChunkIndexAsc(documentId).stream().map(ChunkResponse::from).toList();
    }

    @Transactional
    public DocumentResponse upload(MultipartFile file, String title, Long categoryId, User user) {
        if (file.isEmpty()) throw new ApiException(HttpStatus.BAD_REQUEST, "File is empty");
        try {
            Category category = categoryId == null ? null : categories.findById(categoryId)
                    .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Category not found"));
            String stored = UUID.randomUUID() + "-" + Objects.requireNonNullElse(file.getOriginalFilename(), "document");
            Path target = storageRoot.resolve(stored).normalize();
            if (!target.startsWith(storageRoot)) throw new ApiException(HttpStatus.BAD_REQUEST, "Invalid file path");
            Files.copy(file.getInputStream(), target, StandardCopyOption.REPLACE_EXISTING);

            Document doc = new Document();
            doc.owner = user;
            doc.category = category;
            doc.title = title == null || title.isBlank() ? file.getOriginalFilename() : title;
            doc.originalFilename = Objects.requireNonNullElse(file.getOriginalFilename(), stored);
            doc.storedFilename = stored;
            doc.storagePath = target.toString();
            doc.contentType = file.getContentType();
            doc.sizeBytes = file.getSize();
            documents.save(doc);
            process(doc);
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
        if (title != null && !title.isBlank()) doc.title = title;
        if (categoryId != null) doc.category = categories.findById(categoryId)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Category not found"));
        return DocumentResponse.from(doc);
    }

    @Transactional
    public DocumentResponse reprocess(Long id, User user) {
        Document doc = access.document(id, user);
        doc.failureReason = null;
        process(doc);
        return DocumentResponse.from(doc);
    }

    @Transactional
    public void delete(Long id, User user) {
        Document doc = access.document(id, user);
        try {
            aiClient.deleteDocumentIndex(new AiDeleteIndexRequest(doc.owner.id, doc.id, List.of(doc.id)));
        } catch (Exception ignored) {}
        sources.deleteByDocumentId(id);
        sessionDocuments.deleteByDocumentId(id);
        documentTags.deleteByDocumentId(id);
        chunks.deleteByDocumentId(id);
        logs.clearDocument(id);
        try { Files.deleteIfExists(Path.of(doc.storagePath)); } catch (Exception ignored) {}
        documents.delete(doc);
    }

    @Transactional
    public List<TagResponse> setTags(Long documentId, SetDocumentTagsRequest request, User user) {
        Document doc = access.document(documentId, user);
        documentTags.findByDocumentId(documentId).forEach(documentTags::delete);
        if (request.tagIds() != null) {
            for (Long tagId : request.tagIds()) {
                Tag tag = tags.findById(tagId).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Tag not found"));
                DocumentTag dt = new DocumentTag();
                dt.document = doc;
                dt.tag = tag;
                documentTags.save(dt);
            }
        }
        return documentTags.findByDocumentId(documentId).stream().map(dt -> TagResponse.from(dt.tag)).toList();
    }

    @Transactional
    public void removeTag(Long documentId, Long tagId, User user) {
        access.document(documentId, user);
        documentTags.deleteByDocumentIdAndTagId(documentId, tagId);
    }

    private void process(Document doc) {
        long start = System.currentTimeMillis();
        AiProcessingLog log = new AiProcessingLog();
        log.document = doc;
        log.operation = "DOCUMENT_PROCESS";
        doc.status = DocumentStatus.PROCESSING;
        try {
            AiProcessResponse response = aiClient.processDocument(new AiProcessRequest(doc.id, doc.owner.id, doc.storagePath, doc.originalFilename, doc.contentType));
            chunks.deleteByDocumentId(doc.id);
            if (response != null && response.chunks() != null) {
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
            log.status = AiLogStatus.SUCCESS;
            log.responsePayload = response == null ? null : response.status();
        } catch (Exception e) {
            doc.status = DocumentStatus.FAILED;
            doc.failureReason = e.getMessage();
            log.status = AiLogStatus.FAILED;
            log.errorMessage = e.getMessage();
        } finally {
            log.durationMs = System.currentTimeMillis() - start;
            logs.save(log);
        }
    }
}
