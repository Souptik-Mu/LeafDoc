package com.example.leafdoc.config;

import com.example.leafdoc.security.JwtAuthFilter;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.security.web.csrf.CookieCsrfTokenRepository;
import org.springframework.security.web.csrf.CsrfTokenRequestAttributeHandler;
import org.springframework.security.web.csrf.InvalidCsrfTokenException;
import org.springframework.security.web.csrf.MissingCsrfTokenException;

import java.io.IOException;

@Configuration
@EnableWebSecurity
@EnableMethodSecurity // @PreAuthorize("hasRole('ADMIN')") -< can be dome in functions
public class SecurityConfig {

    private final JwtAuthFilter jwtAuthFilter;

    public SecurityConfig(JwtAuthFilter jwtAuthFilter) {
        this.jwtAuthFilter = jwtAuthFilter;
    }

    @Bean
    public PasswordEncoder passEncoder() {
        return new BCryptPasswordEncoder();
    }

    /**
     * Cookie-based CSRF for the SPA: JS-readable XSRF-TOKEN cookie, echoed as X-XSRF-TOKEN.
     * Stateless (no HttpSession), so it works with SessionCreationPolicy.STATELESS.
     */
    @Bean
    public CookieCsrfTokenRepository csrfTokenRepository(
            @Value("${leafdoc.cookie.secure:false}") boolean cookieSecure,
            @Value("${leafdoc.cookie.same-site:Lax}") String cookieSameSite
    ) {
        CookieCsrfTokenRepository repository =
                CookieCsrfTokenRepository.withHttpOnlyFalse();
        repository.setCookieCustomizer(cookie -> cookie
                .path("/")
                .secure(cookieSecure)
                .sameSite(cookieSameSite)
        );
        return repository;
    }

    @Bean
    public SecurityFilterChain securityFilterChain(
            HttpSecurity http,
            CookieCsrfTokenRepository csrfTokenRepository
    ) {
        http
                .csrf(csrf -> csrf
                        .csrfTokenRepository(csrfTokenRepository)
                        // Plain token handler: accepts the raw XSRF-TOKEN cookie value in X-XSRF-TOKEN.
                        .csrfTokenRequestHandler(new CsrfTokenRequestAttributeHandler())
                )
                .cors(cors -> {})
                .sessionManagement(session ->
                        session.sessionCreationPolicy(
                                SessionCreationPolicy.STATELESS
                        )
                )
                .authorizeHttpRequests(auth -> auth
                        .requestMatchers(
                                "/auth/csrf",
                                "/docs",
                                "/v3/api-docs/**",
                                "/swagger-ui/**",
                                "/swagger-ui.html",

                                "/auth/register",
                                "/auth/verify-email",
                                "/auth/login",
                                "/auth/forgot-password",
                                "/auth/reset-password",
                                "/plants/available",
                                "/ml/test"
                        ).permitAll().anyRequest().authenticated()
                )
                .addFilterBefore(
                        jwtAuthFilter,
                        UsernamePasswordAuthenticationFilter.class
                )
                .exceptionHandling(e -> e
                        .authenticationEntryPoint((request, response, ex) ->
                                writeSecurityError(response,
                                        HttpServletResponse.SC_UNAUTHORIZED,
                                        "UNAUTHORIZED",
                                        "Please sign in to continue."))
                        .accessDeniedHandler((request, response, ex) -> {
                            boolean csrfFailure = ex instanceof MissingCsrfTokenException
                                    || ex instanceof InvalidCsrfTokenException;
                            writeSecurityError(response,
                                    HttpServletResponse.SC_FORBIDDEN,
                                    csrfFailure ? "CSRF_INVALID" : "ACCESS_DENIED",
                                    csrfFailure
                                            ? "Security token is missing or expired. Please refresh the page and try again."
                                            : "You do not have permission to perform this action.");
                        })
                );
        return http.build();
    }

    private static void writeSecurityError(
            HttpServletResponse response,
            int status,
            String error,
            String message
    ) throws IOException {
        response.setStatus(status);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.getWriter().write(
                "{\"error\":\"%s\",\"message\":\"%s\"}".formatted(error, message)
        );
    }
}
