package com.example.DQAS.repository;

import com.example.DQAS.domain.Feedback;
import com.example.DQAS.domain.FeedbackRating;
import com.example.DQAS.domain.FeedbackReason;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface FeedbackRepository extends JpaRepository<Feedback, Long> {
    List<Feedback> findByUserIdOrderByCreatedAtDesc(Long userId);
    List<Feedback> findByUserIdAndMessageChatSessionIdOrderByCreatedAtDesc(Long userId, Long chatSessionId);
    Optional<Feedback> findFirstByUserIdAndMessageIdOrderByCreatedAtDesc(Long userId, Long messageId);
    void deleteByUserId(Long userId);
    void deleteByMessageChatSessionId(Long chatSessionId);

    @Query("""
            select f from Feedback f
            join fetch f.user
            join fetch f.message m
            join fetch m.chatSession
            where (:rating is null or f.rating = :rating)
              and (:reason is null or f.reason = :reason)
            order by f.createdAt desc
            """)
    List<Feedback> findForAdmin(@Param("rating") FeedbackRating rating, @Param("reason") FeedbackReason reason);
}
