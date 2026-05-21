package com.example.DQAS.repository;

import com.example.DQAS.domain.ChatSource;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ChatSourceRepository extends JpaRepository<ChatSource, Long> {
    List<ChatSource> findByMessageId(Long messageId);
}
