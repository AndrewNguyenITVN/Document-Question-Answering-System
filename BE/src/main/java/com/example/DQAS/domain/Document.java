package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "documents")
public class Document {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public User owner;
    @ManyToOne(fetch = FetchType.LAZY)
    public Category category;
    @Column(nullable = false)
    public String title;
    @Column(nullable = false)
    public String originalFilename;
    @Column(nullable = false)
    public String storedFilename;
    @Column(nullable = false)
    public String storagePath;
    public String contentType;
    public Long sizeBytes;
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    public DocumentStatus status = DocumentStatus.UPLOADED;
    @Column(columnDefinition = "text")
    public String failureReason;
    public String processingStep;
    public Integer processingProgressPercent = 0;
    public Integer processingAttempt = 0;
    public Instant processingStartedAt;
    public Instant processingFinishedAt;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
    public Instant updatedAt = Instant.now();

    /** Hibernate proxies do not populate fields accessed directly by callers. */
    public Long getId() { return id; }

    @PreUpdate
    void preUpdate() { updatedAt = Instant.now(); }
}
