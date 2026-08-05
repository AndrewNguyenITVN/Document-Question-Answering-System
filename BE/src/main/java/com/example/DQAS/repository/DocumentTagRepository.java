package com.example.DQAS.repository;

import com.example.DQAS.domain.DocumentTag;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DocumentTagRepository extends JpaRepository<DocumentTag, Long> {
    List<DocumentTag> findByDocumentId(Long documentId);
    void deleteByDocumentId(Long documentId);
    void deleteByDocumentIdAndTagId(Long documentId, Long tagId);
}
