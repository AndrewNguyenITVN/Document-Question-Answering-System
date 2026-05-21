package com.example.DQAS.repository;

import com.example.DQAS.domain.AiProcessingLog;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiProcessingLogRepository extends JpaRepository<AiProcessingLog, Long> {
    List<AiProcessingLog> findTop100ByOrderByCreatedAtDesc();
}
