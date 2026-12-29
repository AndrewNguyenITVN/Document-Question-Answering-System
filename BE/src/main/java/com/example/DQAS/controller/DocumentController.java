package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.security.CurrentUser;
import com.example.DQAS.service.DocumentService;
import jakarta.validation.Valid;
import java.nio.file.Path;
import java.util.List;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/documents")
public class DocumentController {
    private final DocumentService documents;

    public DocumentController(DocumentService documents) { this.documents = documents; }

    /**
     * Lists documents. Administrators see every user's documents unless {@code mine=true},
     * which the chat-session picker uses because answers search only the asking user's index.
     */
    @GetMapping
    public List<DocumentResponse> list(@RequestParam(defaultValue = "false") boolean mine,
                                       @AuthenticationPrincipal CurrentUser current) {
        return documents.list(current.user, mine);
    }

    @GetMapping("/{id}")
    public DocumentResponse get(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return documents.get(id, current.user);
    }

    @PostMapping(consumes = "multipart/form-data")
    public DocumentResponse upload(@RequestPart MultipartFile file,
                                   @RequestParam(required = false) String title,
                                   @RequestParam(required = false) Long categoryId,
                                   @AuthenticationPrincipal CurrentUser current) {
        return documents.upload(file, title, categoryId, current.user);
    }

    @PostMapping(value = "/upload", consumes = "multipart/form-data")
    public DocumentResponse uploadAlias(@RequestPart MultipartFile file,
                                        @RequestParam(required = false) String title,
                                        @RequestParam(required = false) Long categoryId,
                                        @AuthenticationPrincipal CurrentUser current) {
        return upload(file, title, categoryId, current);
    }

    @PatchMapping("/{id}")
    public DocumentResponse update(@PathVariable Long id,
                                   @RequestParam(required = false) String title,
                                   @RequestParam(required = false) Long categoryId,
                                   @AuthenticationPrincipal CurrentUser current) {
        return documents.update(id, title, categoryId, current.user);
    }

    @PutMapping("/{id}/rename")
    public DocumentResponse rename(@PathVariable Long id, @RequestParam String title, @AuthenticationPrincipal CurrentUser current) {
        return documents.update(id, title, null, current.user);
    }

    @PutMapping("/{id}/category")
    public DocumentResponse setCategory(@PathVariable Long id, @RequestParam Long categoryId, @AuthenticationPrincipal CurrentUser current) {
        return documents.update(id, null, categoryId, current.user);
    }

    @DeleteMapping("/{id}")
    public void delete(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) { documents.delete(id, current.user); }

    @PostMapping("/{id}/reprocess")
    public DocumentResponse reprocess(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return documents.reprocess(id, current.user);
    }

    @GetMapping("/{id}/chunks")
    public List<ChunkResponse> chunks(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return documents.chunks(id, current.user);
    }

    @GetMapping("/{id}/download")
    public ResponseEntity<Resource> download(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        var doc = documents.raw(id, current.user);
        Resource resource = new FileSystemResource(Path.of(doc.storagePath));
        MediaType contentType = resolveContentType(doc.contentType, doc.originalFilename);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "inline; filename=\"" + doc.originalFilename + "\"")
                .contentType(contentType)
                .body(resource);
    }

    private MediaType resolveContentType(String contentType, String filename) {
        if (contentType != null && !contentType.isBlank()) {
            try {
                return MediaType.parseMediaType(contentType);
            } catch (Exception ignored) {}
        }
        String lower = filename == null ? "" : filename.toLowerCase();
        if (lower.endsWith(".pdf")) return MediaType.APPLICATION_PDF;
        if (lower.endsWith(".png")) return MediaType.IMAGE_PNG;
        if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return MediaType.IMAGE_JPEG;
        if (lower.endsWith(".gif")) return MediaType.IMAGE_GIF;
        return MediaType.APPLICATION_OCTET_STREAM;
    }

    @PutMapping("/{id}/tags")
    public List<TagResponse> setTags(@PathVariable Long id, @Valid @RequestBody SetDocumentTagsRequest request,
                                     @AuthenticationPrincipal CurrentUser current) {
        return documents.setTags(id, request, current.user);
    }

    @PostMapping("/{id}/tags")
    public List<TagResponse> addTags(@PathVariable Long id, @Valid @RequestBody SetDocumentTagsRequest request,
                                     @AuthenticationPrincipal CurrentUser current) {
        return documents.setTags(id, request, current.user);
    }

    @DeleteMapping("/{id}/tags/{tagId}")
    public void removeTag(@PathVariable Long id, @PathVariable Long tagId, @AuthenticationPrincipal CurrentUser current) {
        documents.removeTag(id, tagId, current.user);
    }
}
