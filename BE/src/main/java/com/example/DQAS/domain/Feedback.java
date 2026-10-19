package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "feedback")
public class Feedback {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public User user;
    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    public ChatMessage message;
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    public FeedbackRating rating;
    @Enumerated(EnumType.STRING)
    @Column(length = 40)
    public FeedbackReason reason;
    @Column(length = 2000)
    public String comment;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
    public Instant updatedAt;
}
