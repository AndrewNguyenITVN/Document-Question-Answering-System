package com.example.DQAS.security;

import com.example.DQAS.repository.UserRepository;
import org.springframework.security.core.userdetails.*;
import org.springframework.stereotype.Service;

@Service
public class CustomUserDetailsService implements UserDetailsService {
    private final UserRepository users;

    public CustomUserDetailsService(UserRepository users) { this.users = users; }

    @Override
    public UserDetails loadUserByUsername(String username) {
        return users.findByUsername(username).map(CurrentUser::new)
                .orElseThrow(() -> new UsernameNotFoundException("User not found"));
    }
}
