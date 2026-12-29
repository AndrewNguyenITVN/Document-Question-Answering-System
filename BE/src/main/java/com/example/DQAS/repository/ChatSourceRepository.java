package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatSource;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface ChatSourceRepository extends JpaRepository<ChatSource, Long> {
    @Query("select s from ChatSource s left join fetch s.document left join fetch s.chunk c left join fetch c.document where s.message.id = :messageId")
    List<ChatSource> findByMessageId(@Param("messageId") Long messageId);

    @Modifying
    @Query("delete from ChatSource s where s.message.chatSession.id = :chatSessionId")
    void deleteByChatSessionId(@Param("chatSessionId") Long chatSessionId);

    @Modifying
    @Query("delete from ChatSource s where s.document.id = :documentId or s.chunk.document.id = :documentId")
    void deleteByDocumentId(@Param("documentId") Long documentId);
}
