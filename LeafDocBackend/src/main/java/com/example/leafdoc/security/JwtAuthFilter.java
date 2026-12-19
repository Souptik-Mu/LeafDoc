package com.example.leafdoc.security;

import com.example.leafdoc.entity.UserSession;
import com.example.leafdoc.enums.Role;
import com.example.leafdoc.repository.UserSessionRepository;
import io.jsonwebtoken.JwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.jspecify.annotations.NonNull;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

@Component
@RequiredArgsConstructor
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtService jwtService;
    private final UserSessionRepository sessionRepo;

    @Override
    protected void doFilterInternal(
            @NonNull HttpServletRequest request,
            @NonNull HttpServletResponse response,
            @NonNull FilterChain filterChain
    ) throws ServletException, IOException {

        String headerToken = extractTokenFromHeader(request);
        String cookieToken = extractTokenFromCookie(request);

        if (headerToken != null && cookieToken != null && !headerToken.equals(cookieToken)) {
            // Ignore conflicting/stale credentials and continue anonymously.
            // Public auth endpoints (e.g. login/reset-password) must still work when a stale cookie exists.
            SecurityContextHolder.clearContext();
            filterChain.doFilter(request, response);
            return;
        }

        String token = headerToken != null ? headerToken : cookieToken;

        /// No credentials: allow anonymous access
        if (token == null) {
            filterChain.doFilter(request, response);
            return;
        }

        try{
            JwtService.TokenData tokenData = jwtService.parseAndValidate(token);

            Optional<UserSession> session = sessionRepo.findActiveSession(
                    tokenData.sessionId(),
                    tokenData.userId(),
                    Instant.now()
            );

            if( session.isEmpty() ){
                // Session was revoked/expired (e.g. after password reset). Treat as anonymous.
                SecurityContextHolder.clearContext();
                filterChain.doFilter(request, response);
                return;
            }

            UsernamePasswordAuthenticationToken authentication =
                    getUsernamePasswordAuthenticationToken(
                            tokenData.userId(),
                            tokenData.role(),
                            tokenData.sessionId()
                    );

            SecurityContext context = SecurityContextHolder.createEmptyContext();
            context.setAuthentication(authentication);
            SecurityContextHolder.setContext(context);

        }catch (JwtException | IllegalArgumentException e){
            // Invalid/expired token: treat as anonymous so public endpoints remain usable.
            SecurityContextHolder.clearContext();
        }
        filterChain.doFilter(request, response);
    }

    private static @NonNull UsernamePasswordAuthenticationToken getUsernamePasswordAuthenticationToken(Long userId, Role role, String sessionId) {
        AuthenticatedUserPrincipal principal =
                new AuthenticatedUserPrincipal(userId, role, sessionId);

        SimpleGrantedAuthority authority =
                new SimpleGrantedAuthority(
                        "ROLE_" + role.name()
                );

        return new UsernamePasswordAuthenticationToken(
                principal,
                null,
                List.of(authority)
        );
    }

    private String extractTokenFromCookie(HttpServletRequest request) {

        Cookie[] cookies = request.getCookies();

        if(cookies == null)
            return null;

        for (Cookie cookie : cookies)
            if ("accessToken".equals(cookie.getName())){
                String token = cookie.getValue();
                return (token == null || token.isBlank()) ? null : token;
            }

        return null;
    }

    private String extractTokenFromHeader(HttpServletRequest request) {

        String header = request.getHeader("Authorization");
        if (
                header != null &&
                header.regionMatches(true, 0,"Bearer ", 0, 7)
        ) {
            return header.substring(7);
        }
        return null;
    }

    private void rejectRequest(
            HttpServletResponse response,
            String message
    ) throws IOException {

        SecurityContextHolder.clearContext();

        response.sendError(
                HttpServletResponse.SC_UNAUTHORIZED,
                message
        );
    }
}
