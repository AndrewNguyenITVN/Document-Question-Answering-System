package com.example.DQAS.config;

import com.example.DQAS.domain.*;
import com.example.DQAS.repository.UserRepository;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.crypto.password.PasswordEncoder;

@Configuration
public class AdminBootstrap {
    @Bean
    CommandLineRunner seedAdmin(UserRepository users, PasswordEncoder encoder,
                                @Value("${app.admin.username:}") String username,
                                @Value("${app.admin.email:}") String email,
                                @Value("${app.admin.password:}") String password) {
        return args -> {
            if (username.isBlank() || email.isBlank() || password.isBlank()) {
                return;
            }
            Optional<User> existing = users.findByUsername(username);
            User admin = existing.orElseGet(User::new);
            admin.username = username;
            admin.email = email;
            admin.passwordHash = encoder.encode(password);
            admin.role = Role.ADMIN;
            admin.enabled = true;
            users.save(admin);
        };
    }
}
