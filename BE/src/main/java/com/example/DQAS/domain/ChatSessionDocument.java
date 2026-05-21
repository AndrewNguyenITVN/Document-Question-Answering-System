package com.example.DQAS.domain;

import jakarta.persistence.*;

@Entity
@Table(name = "chat_session_documents", uniqueConstraints = @UniqueConstraint(columnNames = {"chat_session_id", "document_id"}))
public class ChatSessionDocument {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public ChatSession chatSession;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public Document document;
}
