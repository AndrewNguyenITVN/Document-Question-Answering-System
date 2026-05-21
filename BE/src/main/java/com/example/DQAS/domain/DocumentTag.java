package com.example.DQAS.domain;

import jakarta.persistence.*;

@Entity
@Table(name = "document_tags", uniqueConstraints = @UniqueConstraint(columnNames = {"document_id", "tag_id"}))
public class DocumentTag {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public Document document;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public Tag tag;
}
