package com.example.DQAS.domain;

import jakarta.persistence.*;

@Entity
@Table(name = "chat_sources")
public class ChatSource {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public ChatMessage message;
    @ManyToOne(fetch = FetchType.LAZY)
    public Document document;
    @ManyToOne(fetch = FetchType.LAZY)
    public DocumentChunk chunk;
    public Integer pageNumber;
    public Integer chunkIndex;
    public Double score;
    @Column(columnDefinition = "text")
    public String quote;
    /** Exact evidence text the AI service supplied to the reader; null for sources saved before it was recorded. */
    @Column(columnDefinition = "text")
    public String readerContext;
}
