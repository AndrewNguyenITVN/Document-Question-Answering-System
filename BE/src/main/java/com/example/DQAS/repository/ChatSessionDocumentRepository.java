package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatSessionDocument;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface ChatSessionDocumentRepository extends JpaRepository<ChatSessionDocument, Long> {
    List<ChatSessionDocument> findByChatSessionId(Long chatSessionId);
    @Query("select sd.document.id from ChatSessionDocument sd where sd.chatSession.id = :chatSessionId")
    List<Long> findDocumentIdsByChatSessionId(Long chatSessionId);
    boolean existsByChatSessionIdAndDocumentId(Long chatSessionId, Long documentId);
    void deleteByChatSessionId(Long chatSessionId);
    void deleteByDocumentId(Long documentId);
}
