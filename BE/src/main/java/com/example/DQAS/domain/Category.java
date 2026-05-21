package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "categories")
public class Category {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @Column(nullable = false, unique = true)
    public String name;
    public String description;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
}
