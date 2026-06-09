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

    public AuthResponse login(LoginRequest request) {
        User user = users.findByUsername(request.usernameOrEmail())
                .or(() -> users.findByEmail(request.usernameOrEmail()))
                .orElseThrow(() -> new ApiException(HttpStatus.UNAUTHORIZED, "Invalid credentials"));
        if (!user.enabled) throw new ApiException(HttpStatus.UNAUTHORIZED, "Account is disabled");
        authenticationManager.authenticate(new UsernamePasswordAuthenticationToken(user.username, request.password()));
        CurrentUser current = new CurrentUser(user);
        return new AuthResponse(jwtService.createToken(current), UserResponse.from(user));
    }
}
