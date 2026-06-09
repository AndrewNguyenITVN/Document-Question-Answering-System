package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.security.CurrentUser;
import com.example.DQAS.service.UserService;
import jakarta.validation.Valid;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/users")
public class UserController {
    private final UserService users;

    public UserController(UserService users) {
        this.users = users;
    }

    @GetMapping("/me")
    public UserResponse me(@AuthenticationPrincipal CurrentUser current) {
        return UserResponse.from(current.user);
    }

    @PutMapping("/me")
    public UserResponse updateMe(@RequestBody UpdateUserRequest request, @AuthenticationPrincipal CurrentUser current) {
        return users.updateMe(current.user.id, request);
    }

    @PutMapping("/me/password")
    public void updatePassword(@Valid @RequestBody ChangePasswordRequest request, @AuthenticationPrincipal CurrentUser current) {
        users.updatePassword(current.user.id, request);
    }
}
