package com.example.leafdoc.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.extern.slf4j.Slf4j;
import org.jspecify.annotations.NonNull;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Slf4j
@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 30)
public class RateLimitFilter extends OncePerRequestFilter {

    private static final String LOGIN_PATH = "/auth/login";
    private static final String REGISTER_PATH = "/auth/register";
    private static final String FORGOT_PASSWORD_PATH = "/auth/forgot-password";
    private static final String RESET_PASSWORD_PATH = "/auth/reset-password";
    private static final String VERIFY_EMAIL_PATH = "/auth/verify-email";
    private static final String SCAN_PATH = "/scan";
    private static final String ML_PREDICT_PATH = "/ml/predict";

    private final boolean trustForwardedHeader;
    private final Map<String, RateLimitPolicy> policies;
    private final ConcurrentHashMap<String, WindowCounter> counters = new ConcurrentHashMap<>();

    public RateLimitFilter(
            @Value("${leafdoc.ratelimit.trust-forwarded-header:false}") boolean trustForwardedHeader,
            @Value("${leafdoc.ratelimit.login.max:10}") int loginMax,
            @Value("${leafdoc.ratelimit.login.window:1m}") Duration loginWindow,
            @Value("${leafdoc.ratelimit.register.max:5}") int registerMax,
            @Value("${leafdoc.ratelimit.register.window:10m}") Duration registerWindow,
            @Value("${leafdoc.ratelimit.forgot-password.max:5}") int forgotMax,
            @Value("${leafdoc.ratelimit.forgot-password.window:10m}") Duration forgotWindow,
            @Value("${leafdoc.ratelimit.reset-password.max:10}") int resetMax,
            @Value("${leafdoc.ratelimit.reset-password.window:10m}") Duration resetWindow,
            @Value("${leafdoc.ratelimit.verify-email.max:10}") int verifyMax,
            @Value("${leafdoc.ratelimit.verify-email.window:10m}") Duration verifyWindow,
            @Value("${leafdoc.ratelimit.scan.max:20}") int scanMax,
            @Value("${leafdoc.ratelimit.scan.window:1m}") Duration scanWindow,
            @Value("${leafdoc.ratelimit.ml-predict.max:20}") int mlPredictMax,
            @Value("${leafdoc.ratelimit.ml-predict.window:1m}") Duration mlPredictWindow
    ) {
        this.trustForwardedHeader = trustForwardedHeader;
        this.policies = Map.of(
                LOGIN_PATH, new RateLimitPolicy(loginMax, loginWindow),
                REGISTER_PATH, new RateLimitPolicy(registerMax, registerWindow),
                FORGOT_PASSWORD_PATH, new RateLimitPolicy(forgotMax, forgotWindow),
                RESET_PASSWORD_PATH, new RateLimitPolicy(resetMax, resetWindow),
                VERIFY_EMAIL_PATH, new RateLimitPolicy(verifyMax, verifyWindow),
                SCAN_PATH, new RateLimitPolicy(scanMax, scanWindow),
                ML_PREDICT_PATH, new RateLimitPolicy(mlPredictMax, mlPredictWindow)
        );
    }

    @Override
    protected void doFilterInternal(
            @NonNull HttpServletRequest request,
            @NonNull HttpServletResponse response,
            @NonNull FilterChain filterChain
    ) throws ServletException, IOException {

        // Only rate-limit sensitive auth and ML-inference POST endpoints.
        if (!"POST".equalsIgnoreCase(request.getMethod())) {
            filterChain.doFilter(request, response);
            return;
        }

        String path = normalizePath(request);
        RateLimitPolicy policy = policies.get(path);
        if (policy == null) {
            filterChain.doFilter(request, response);
            return;
        }

        cleanupExpiredCounters();

        String clientIp = resolveClientIp(request);
        String key = clientIp + "|" + path;
        Instant now = Instant.now();

        WindowCounter updated = counters.compute(key, (k, existing) -> {
            WindowCounter counter = existing;
            // Start a new fixed window when there is no counter or the old window expired.
            if (counter == null || !counter.windowStart().plus(policy.window()).isAfter(now)) {
                counter = new WindowCounter(now, 0);
            }
            return counter.increment();
        });

        if (updated.count() > policy.maxRequests()) {
            long retryAfterSeconds = secondsUntilWindowEnds(updated, policy, now);
            log.warn("Rate limit exceeded for ip={} path={} count={}/{}", clientIp, path, updated.count(), policy.maxRequests());
            reject(response, retryAfterSeconds);
            return;
        }

        filterChain.doFilter(request, response);
    }

    private String normalizePath(HttpServletRequest request) {
        String uri = request.getRequestURI();
        String contextPath = request.getContextPath();
        if (contextPath != null && !contextPath.isBlank() && uri.startsWith(contextPath)) {
            return uri.substring(contextPath.length());
        }
        return uri;
    }

    private String resolveClientIp(HttpServletRequest request) {
        if (trustForwardedHeader) {
            String forwardedFor = request.getHeader("X-Forwarded-For");
            if (forwardedFor != null && !forwardedFor.isBlank()) {
                // X-Forwarded-For can contain: "client, proxy1, proxy2".
                // The left-most value is the original client when proxies are trusted.
                String firstIp = forwardedFor.split(",")[0].trim();
                if (!firstIp.isEmpty()) {
                    return firstIp;
                }
            }
        }
        String remoteAddr = request.getRemoteAddr();
        return (remoteAddr == null || remoteAddr.isBlank()) ? "unknown" : remoteAddr;
    }

    private void cleanupExpiredCounters() {
        // Opportunistic cleanup to prevent unbounded map growth.
        // This is NOT the same as DBCleanupScheduler (which cleans DB tokens/sessions).
        Instant now = Instant.now();
        counters.entrySet().removeIf(entry -> {
            WindowCounter counter = entry.getValue();
            RateLimitPolicy policy = policies.get(extractPathFromKey(entry.getKey()));
            Duration window = policy == null ? Duration.ofMinutes(10) : policy.window();
            return !counter.windowStart().plus(window).isAfter(now);
        });
    }

    private String extractPathFromKey(String key) {
        int separator = key.indexOf('|');
        return separator >= 0 ? key.substring(separator + 1) : key;
    }

    private long secondsUntilWindowEnds(WindowCounter counter, RateLimitPolicy policy, Instant now) {
        long remaining = Duration.between(now, counter.windowStart().plus(policy.window())).getSeconds();
        return Math.max(1, remaining);
    }

    private void reject(HttpServletResponse response, long retryAfterSeconds) throws IOException {
        response.setStatus(HttpStatus.TOO_MANY_REQUESTS.value());
        response.setHeader("Retry-After", String.valueOf(retryAfterSeconds));
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.getWriter().write(
                "{\"error\":\"RATE_LIMITED\",\"message\":\"Too many requests. Please try again later.\"}"
        );
    }

    private record RateLimitPolicy(int maxRequests, Duration window) {
    }

    private record WindowCounter(Instant windowStart, int count) {
        WindowCounter increment() {
            return new WindowCounter(windowStart, count + 1);
        }
    }
}
