package com.example.DQAS.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "users")
public class User {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;
    @Column(nullable = false, unique = true)
    public String username;
    @Column(nullable = false, unique = true)
    public String email;
    @Column(nullable = false)
    public String passwordHash;
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    public Role role = Role.USER;
    @Column(nullable = false)
    public boolean enabled = true;
    @Column(nullable = false, updatable = false)
    public Instant createdAt = Instant.now();
    public Instant updatedAt = Instant.now();

    /** Hibernate proxies do not populate fields accessed directly by callers. */
    public Long getId() { return id; }

    @PreUpdate
    void preUpdate() { updatedAt = Instant.now(); }
}
