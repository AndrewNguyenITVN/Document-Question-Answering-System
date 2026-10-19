package com.example.DQAS.repository;

import com.example.DQAS.domain.AiProcessingLog;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface AiProcessingLogRepository extends JpaRepository<AiProcessingLog, Long> {
    @Query("""
            select l from AiProcessingLog l
            left join fetch l.document
            left join fetch l.chatSession
            order by l.createdAt desc
            """)
    List<AiProcessingLog> findRecentWithLinks(Pageable pageable);

    @Modifying
    @Query("update AiProcessingLog l set l.document = null where l.document.id = :documentId")
    void clearDocument(@Param("documentId") Long documentId);

    @Modifying
    @Query("update AiProcessingLog l set l.chatSession = null where l.chatSession.id = :chatSessionId")
    void clearChatSession(@Param("chatSessionId") Long chatSessionId);
}
