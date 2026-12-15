package com.example.leafdoc.service;

import com.example.leafdoc.enums.Role;
import com.example.leafdoc.DTO.auth.token.PasswordResetPayload;
import com.example.leafdoc.DTO.auth.token.PendingRegistrationPayload;
import com.example.leafdoc.entity.VerificationToken;
import com.example.leafdoc.entity.User;
import com.example.leafdoc.exceptions.ConflictException;
import com.example.leafdoc.exceptions.InvalidCredentialsException;
import com.example.leafdoc.exceptions.InvalidTokenException;
import com.example.leafdoc.repository.VerificationTokenRepository;
import com.example.leafdoc.repository.UserRepository;
import com.example.leafdoc.security.JwtService;
import com.example.leafdoc.DTO.auth.token.TokenData;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.util.UriComponentsBuilder;
import tools.jackson.databind.ObjectMapper;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Base64;
import java.util.HexFormat;

@Slf4j
@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepo;
    private final VerificationTokenRepository tokenRepo;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final UserSessionService sessionService;
    private final EmailService emailService;
    private final ObjectMapper objectMapper;

    @Value("${leafdoc.cors.allowed-origin}")  private String frontendUrl;
    @Value("${leafdoc.verification-token.expiration}")     private Duration tokenExpiry;

    private String generateRawToken() {
        byte[] bytes = new byte[32];
        new SecureRandom().nextBytes(bytes);
        return Base64.getUrlEncoder()
                .withoutPadding()
                .encodeToString(bytes);
    }

    private String hashToken(String rawToken) {
        try {
            MessageDigest digest =
                    MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(
                    rawToken.getBytes(StandardCharsets.UTF_8)
            );
            return HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    //register
    public void register(String name,
                         String email,
                         String password) {

        if (userRepo.existsByEmail(email))
            throw new ConflictException("Email is already registered");

        //* generate random token
        String rawToken = generateRawToken();

        Instant now = Instant.now();
        VerificationToken token = new VerificationToken();

        PendingRegistrationPayload payload = new PendingRegistrationPayload(
                name,
                email,
                passwordEncoder.encode(password),
                Role.USER
        );

        token.setVerificationTokenHash( hashToken(rawToken) );
        token.setCreatedAt(now);
        token.setExpiresAt(now.plus(tokenExpiry));
        token.setSerialisedData(
                objectMapper.writeValueAsString(payload)
        );

        try {
            tokenRepo.saveAndFlush(token);
        } catch (DataIntegrityViolationException ex) {
            // Another request may have created an identical token (extremely unlikely).
            throw new IllegalArgumentException("Registration failed!", ex);
        }

        String link = UriComponentsBuilder
                .fromUriString(frontendUrl)
                .path("/verify")
                .queryParam("token", rawToken)
                .build()
                .toUriString();

        log.debug("Email Verification Link: {}", link);

        emailService.sendVarificationEmail(email, name, link);
    }

    //verify
    @Transactional
    public String verifyToken(String token) {

        VerificationToken pending = tokenRepo.findByVerificationTokenHash(hashToken(token))
                .orElseThrow(() -> new InvalidTokenException("Verification link is invalid or has already been used"));

        if (!pending.getExpiresAt().isAfter(Instant.now())) {
            tokenRepo.delete(pending);
            throw new InvalidTokenException("Verification link has expired");
        }

        TokenData data = objectMapper.readValue(
                pending.getSerialisedData(),
                TokenData.class
        );

        if (!(data instanceof PendingRegistrationPayload(String name, String email, String passwordHash, Role role))) {
            throw new InvalidTokenException("Verification link is invalid");
        }

        User user = new User();

        user.setName(name);
        user.setEmail(email);
        user.setPasswordHash(passwordHash);
        user.setRole(role);

        User savedUser;
        try {
            savedUser = userRepo.saveAndFlush(user);
        } catch (DataIntegrityViolationException ex) {
            // Email may have been registered by a concurrent verification request.
            throw new ConflictException("Email is already registered", ex);
        }
        tokenRepo.delete(pending);

        String sessionId = sessionService.createSession(savedUser, "Web Browser");

        // need jwt here cause I'm doing auto log in. (return jwt for auto login)
        return jwtService.generateToken(savedUser, sessionId);
    }

    //login
    public String login( String email, String password) {
        // find user by email
        User user = userRepo
                .findByEmail(email)
                .orElseThrow(InvalidCredentialsException::new);

        // check password
        if( !passwordEncoder.matches( password, user.getPasswordHash() ) )
            throw new InvalidCredentialsException();

        String sessionId = sessionService.createSession(user, "Web Browser");

        // generate & send back the token
        return jwtService.generateToken(user,sessionId);
    }

    //forgotPass
    @Transactional
    public void forgetPassword(String email){
        User user = userRepo.findByEmail(email).orElse(null);
        if (user == null) {
            // Do not reveal whether the email exists.
            log.debug("Password reset requested for unknown email");
            return;
        }

        String rawToken = generateRawToken();
        Instant now = Instant.now();
        VerificationToken token = new VerificationToken();

        PasswordResetPayload payload = new PasswordResetPayload(
                user.getEmail()
        );

        token.setVerificationTokenHash( hashToken(rawToken) );
        token.setCreatedAt(now);
        token.setExpiresAt(now.plus(tokenExpiry));
        token.setSerialisedData(
                objectMapper.writeValueAsString(payload)
        );

        tokenRepo.save(token);

        //create link with raw token
        String link = UriComponentsBuilder
                .fromUriString(frontendUrl)
                .path("/reset-password")
                .queryParam("token", rawToken)
                .build()
                .toUriString();

        log.debug("Forget Password Link: {}", link);

        emailService.sendPasswordResetEmail(user.getEmail() , user.getName(), link);

    }
    //resetPass
    @Transactional
    public void resetPassword(String token, String newPassword) {
        VerificationToken t = tokenRepo
                .findByVerificationTokenHash(hashToken(token))
                .orElseThrow(() -> new InvalidTokenException("Password reset link is invalid or has already been used"));

        if (!t.getExpiresAt().isAfter(Instant.now())) {
            tokenRepo.delete(t);
            throw new InvalidTokenException("Password reset link has expired");
        }

        TokenData data = objectMapper.readValue(
                t.getSerialisedData(),
                TokenData.class
        );

        if (!(data instanceof PasswordResetPayload(String email))) {
            throw new InvalidTokenException("Password reset link is invalid");
        }

        User user = userRepo.findByEmail(email)
                .orElseThrow(() -> new InvalidTokenException("Password reset link is invalid"));

        int updated = userRepo.updatePasswordHash( email, passwordEncoder.encode(newPassword) );
        if (updated != 1)
            throw new InvalidTokenException("Password reset could not be completed");

        tokenRepo.delete(t);
        sessionService.revokeAllSessions(user.getId());
    }

    //logout
    public void logout(Long userId, String sessionId) {
        sessionService.revokeSession(userId, sessionId);
    }

    public void logoutAll(Long userId) {
        sessionService.revokeAllSessions(userId);
    }
}
