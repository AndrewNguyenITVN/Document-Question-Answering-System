package com.example.DQAS.service;

import com.example.DQAS.domain.User;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.UserRepository;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class UserService {
    private final UserRepository users;
    private final PasswordEncoder encoder;

    public UserService(UserRepository users, PasswordEncoder encoder) {
        this.users = users;
        this.encoder = encoder;
    }

    @Transactional
    public UserResponse updateMe(Long id, UpdateUserRequest request) {
        User user = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        if (request.username() != null && !request.username().isBlank()) {
            String username = request.username().trim();
            if (users.existsByUsernameAndIdNot(username, id)) throw new ApiException(HttpStatus.CONFLICT, "Username already exists");
            user.username = username;
        }
        if (request.email() != null && !request.email().isBlank()) {
            String email = request.email().trim();
            if (users.existsByEmailAndIdNot(email, id)) throw new ApiException(HttpStatus.CONFLICT, "Email already exists");
            user.email = email;
        }
        return UserResponse.from(user);
    }

    @Transactional
    public void updatePassword(Long id, String password) {
        if (password == null || password.length() < 6) throw new ApiException(HttpStatus.BAD_REQUEST, "Password must be at least 6 characters");
        User user = users.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "User not found"));
        user.passwordHash = encoder.encode(password);
    }
}
