package com.example.DQAS.service;

import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.UserRepository;
import com.example.DQAS.security.*;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.*;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {
    private final UserRepository users;
    private final PasswordEncoder encoder;
    private final AuthenticationManager authenticationManager;
    private final JwtService jwtService;

    public AuthService(UserRepository users, PasswordEncoder encoder, AuthenticationManager authenticationManager, JwtService jwtService) {
        this.users = users;
        this.encoder = encoder;
        this.authenticationManager = authenticationManager;
        this.jwtService = jwtService;
    }

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        if (users.existsByUsername(request.username())) throw new ApiException(HttpStatus.CONFLICT, "Username already exists");
        if (users.existsByEmail(request.email())) throw new ApiException(HttpStatus.CONFLICT, "Email already exists");
        User user = new User();
        user.username = request.username();
        user.email = request.email();
        user.passwordHash = encoder.encode(request.password());
        user.role = Role.USER;
        users.save(user);
        CurrentUser current = new CurrentUser(user);
        return new AuthResponse(jwtService.createToken(current), UserResponse.from(user));
    }

    public AuthResponse login(LoginRequest request) {
        User user = users.findByUsername(request.usernameOrEmail())
                .or(() -> users.findByEmail(request.usernameOrEmail()))
                .orElseThrow(() -> new ApiException(HttpStatus.UNAUTHORIZED, "Invalid credentials"));
        authenticationManager.authenticate(new UsernamePasswordAuthenticationToken(user.username, request.password()));
        CurrentUser current = new CurrentUser(user);
        return new AuthResponse(jwtService.createToken(current), UserResponse.from(user));
    }
}
