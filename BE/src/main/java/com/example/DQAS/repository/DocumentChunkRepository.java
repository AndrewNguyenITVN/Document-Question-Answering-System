package com.example.DQAS.repository;

import com.example.DQAS.domain.DocumentChunk;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DocumentChunkRepository extends JpaRepository<DocumentChunk, Long> {
    List<DocumentChunk> findByDocumentIdOrderByChunkIndexAsc(Long documentId);
    java.util.Optional<DocumentChunk> findByDocumentIdAndChunkIndex(Long documentId, Integer chunkIndex);
    List<DocumentChunk> findByDocumentIdAndPageNumberOrderByChunkIndexAsc(Long documentId, Integer pageNumber);
    void deleteByDocumentId(Long documentId);
}
