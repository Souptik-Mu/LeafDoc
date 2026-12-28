package com.example.leafdoc.controllers;

import com.example.leafdoc.DTO.auth.LoginRequest;
import com.example.leafdoc.DTO.auth.RegisterRequest;
import com.example.leafdoc.DTO.auth.ResetPassRequest;
import com.example.leafdoc.security.AuthenticatedUserPrincipal;
import com.example.leafdoc.service.AuthService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseCookie;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.*;

import java.time.Duration;
import java.util.Map;

@RestController
@RequestMapping("/auth")
@RequiredArgsConstructor
public class AuthController {
    private final AuthService authService;
    @Value("${leafdoc.jwt.expiration}") private Duration tokenExpiry;
    @Value("${leafdoc.cookie.secure:false}") private boolean cookieSecure;
    @Value("${leafdoc.cookie.same-site:Lax}") private String cookieSameSite;

    /**
     * Hands the SPA a CSRF token and sets the JS-readable XSRF-TOKEN cookie.
     * Send the token back on every POST/PUT/PATCH/DELETE as X-XSRF-TOKEN.
     */
    @GetMapping("/csrf")
    public ResponseEntity<Map<String, String>> csrf(CsrfToken csrfToken) {
        return ResponseEntity.ok()
                .cacheControl(CacheControl.noStore())
                .body(Map.of(
                        "headerName", csrfToken.getHeaderName(),
                        "parameterName", csrfToken.getParameterName(),
                        "token", csrfToken.getToken()
                ));
    }

    @PostMapping("/login")
    public ResponseEntity<Map<String, String>> login(@Valid @RequestBody LoginRequest req) {

        String jwt = authService.login(req.email(), req.password());

        return ResponseEntity.ok()
                .header(HttpHeaders.SET_COOKIE, authCookie(jwt, tokenExpiry).toString())
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + jwt
                )
                .body(Map.of("message", "Login successful"));
    }

    @PostMapping("/register")
    public ResponseEntity<Void> register(
            @Valid @RequestBody RegisterRequest request) {

        authService.register(request.name(), request.email(), request.password());
        return  ResponseEntity.status(HttpStatus.ACCEPTED).build();
    }

    @PostMapping("/verify-email")
    public ResponseEntity<Void> verify(@RequestParam String token ) {

        String jwt = authService.verifyToken(token);

        return  ResponseEntity.status(HttpStatus.CREATED)
                .header(HttpHeaders.SET_COOKIE, authCookie(jwt, tokenExpiry).toString())
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + jwt
                )
                .build();
    }

//    @PostMapping("/resend-verification")  //add it in security config (later)
//    public ResponseEntity<?> resend( @Valid @RequestBody RegisterRequest request) {
//        //* NICE TO HAVE FEATURE
//        // re-sends the current registration data.
//        // checked if the email is present in pendingUsers
//        // then new token generated, updated the time and token(hash) in db
//        // resend the email again with new token
//        return  ResponseEntity.status(HttpStatus.ACCEPTED).build();
//    }

    @PostMapping("/forgot-password")
    public ResponseEntity<Void> forgotPass(
            @RequestParam
            @Email(message = "Invalid email format")
            @NotBlank
            String email
    ) {
        authService.forgetPassword(email);
        return  ResponseEntity.status(HttpStatus.ACCEPTED).build();
    }

    @PostMapping("/reset-password")
    public ResponseEntity<Void> resetPass(
            @Valid @RequestBody ResetPassRequest request
    ) {
        authService.resetPassword(request.token(), request.newPassword());
        return  ResponseEntity.status(HttpStatus.OK).build();
    }


    @GetMapping("/me")
    public ResponseEntity<?> me(
            @AuthenticationPrincipal
            AuthenticatedUserPrincipal user
    ) {
        return ResponseEntity.ok()
                .body(user);
    }

    @PostMapping("/logout")
    public ResponseEntity<Void> logout(
            @AuthenticationPrincipal
            AuthenticatedUserPrincipal user
    ) {
        authService.logout(user.userId(), user.sessionId());

        return  ResponseEntity.noContent()
                .header(HttpHeaders.SET_COOKIE, clearAuthCookie().toString())
                .build();
    }

    @PostMapping("/logout-all")     ///logs out from all sessions including current
    public ResponseEntity<Void> logoutAll(
            @AuthenticationPrincipal AuthenticatedUserPrincipal user
    ) {
        authService.logoutAll(user.userId());

        return ResponseEntity.noContent()
                .header(HttpHeaders.SET_COOKIE, clearAuthCookie().toString())
                .build();
    }

    private ResponseCookie authCookie(String value, Duration maxAge) {
        return ResponseCookie.from("accessToken", value)
                .httpOnly(true)
                .secure(cookieSecure)
                .sameSite(cookieSameSite)
                .path("/")
                .maxAge(maxAge)
                .build();
    }

    private ResponseCookie clearAuthCookie() {
        return authCookie("", Duration.ZERO);
    }

//    @GetMapping("/sessions")
//    public ResponseEntity<Void> getSessions(
//            @AuthenticationPrincipal AuthenticatedUserPrincipal user
//    ) {
//
//    }
    //DELETE /auth/sessions/{sessionId} — revoke a selected device.
}
