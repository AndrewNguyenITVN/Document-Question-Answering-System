package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "tags")
public class Tag {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @Column(nullable = false, unique = true)
    public String name;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
}
