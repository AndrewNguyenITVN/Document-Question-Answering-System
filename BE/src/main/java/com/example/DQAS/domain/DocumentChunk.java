package com.example.DQAS.domain;

import jakarta.persistence.*;

@Entity
@Table(name = "document_chunks")
public class DocumentChunk {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public Document document;
    @Column(nullable = false)
    public Integer chunkIndex;
    @Column(columnDefinition = "text", nullable = false)
    public String content;
    @Column(columnDefinition = "text")
    public String imageDescription;
    public String layoutType;
    public Integer pageNumber;
    public Integer tokenCount;
    @Column(length = 2000)
    public String bbox;
    @Column(columnDefinition = "text")
    public String metadataJson;
}
