package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatMessage;
import com.example.DQAS.domain.MessageRole;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, Long> {
    List<ChatMessage> findByChatSessionIdOrderByCreatedAtAsc(Long chatSessionId);
    Optional<ChatMessage> findFirstByChatSessionIdAndRoleAndIdLessThanOrderByIdDesc(Long chatSessionId, MessageRole role, Long id);
    boolean existsByChatSessionId(Long chatSessionId);
    void deleteByChatSessionId(Long chatSessionId);
}
