package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "chat_sessions")
public class ChatSession {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public User owner;
    @Column(nullable = false)
    public String title;
    public Boolean autoTitlePending = false;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
    public Instant updatedAt = Instant.now();

    /** Hibernate proxies do not populate fields accessed directly by callers. */
    public Long getId() { return id; }

    @PreUpdate
    void preUpdate() { updatedAt = Instant.now(); }
}
