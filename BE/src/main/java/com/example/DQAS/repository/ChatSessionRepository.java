package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatSession;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatSessionRepository extends JpaRepository<ChatSession, Long> {
    List<ChatSession> findByOwnerIdOrderByUpdatedAtDesc(Long ownerId);
}
