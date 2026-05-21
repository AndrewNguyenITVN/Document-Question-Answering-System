package com.example.DQAS.security;

import com.example.DQAS.domain.User;
import java.util.Collection;
import org.springframework.security.core.*;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

public class CurrentUser implements UserDetails {
    public final User user;

    public CurrentUser(User user) { this.user = user; }

    @Override public Collection<? extends GrantedAuthority> getAuthorities() {
        return java.util.List.of(new SimpleGrantedAuthority("ROLE_" + user.role.name()));
    }
    @Override public String getPassword() { return user.passwordHash; }
    @Override public String getUsername() { return user.username; }
    @Override public boolean isAccountNonExpired() { return true; }
    @Override public boolean isAccountNonLocked() { return true; }
    @Override public boolean isCredentialsNonExpired() { return true; }
    @Override public boolean isEnabled() { return user.enabled; }
}
