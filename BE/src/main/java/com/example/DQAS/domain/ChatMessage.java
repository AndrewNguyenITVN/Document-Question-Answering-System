package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "chat_messages")
public class ChatMessage {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public ChatSession chatSession;
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    public MessageRole role;
    @Column(columnDefinition = "text", nullable = false)
    public String content;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();

    /** Hibernate proxies do not populate fields accessed directly by callers. */
    public Long getId() { return id; }
}
