package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatSessionDocument;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatSessionDocumentRepository extends JpaRepository<ChatSessionDocument, Long> {
    List<ChatSessionDocument> findByChatSessionId(Long chatSessionId);
    boolean existsByChatSessionIdAndDocumentId(Long chatSessionId, Long documentId);
}
