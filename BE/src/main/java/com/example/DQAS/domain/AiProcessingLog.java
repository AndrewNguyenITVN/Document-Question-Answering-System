package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "ai_processing_logs")
public class AiProcessingLog {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(fetch = FetchType.LAZY)
    public Document document;
    @ManyToOne(fetch = FetchType.LAZY)
    public ChatSession chatSession;
    @Column(nullable = false)
    public String operation;
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    public AiLogStatus status;
    public Long durationMs;
    @Column(columnDefinition = "text")
    public String requestPayload;
    @Column(columnDefinition = "text")
    public String responsePayload;
    @Column(columnDefinition = "text")
    public String errorMessage;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
}
