package com.example.DQAS.repository;

import com.example.DQAS.domain.Feedback;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface FeedbackRepository extends JpaRepository<Feedback, Long> {
    List<Feedback> findByUserIdOrderByCreatedAtDesc(Long userId);
    void deleteByUserId(Long userId);
    void deleteByMessageChatSessionId(Long chatSessionId);
}
