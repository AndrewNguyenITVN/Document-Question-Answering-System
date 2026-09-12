package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatMessage;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, Long> {
    List<ChatMessage> findByChatSessionIdOrderByCreatedAtAsc(Long chatSessionId);
    boolean existsByChatSessionId(Long chatSessionId);
    void deleteByChatSessionId(Long chatSessionId);
}
