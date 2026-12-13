package com.example.leafdoc.controllers;

import com.example.leafdoc.DTO.UserProfileDto;
import com.example.leafdoc.security.AuthenticatedUserPrincipal;
import com.example.leafdoc.service.UserService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/profile")
@RequiredArgsConstructor
public class UserProfileController {

    private final UserService userService;


    // Get complete profile
    @GetMapping()
    public ResponseEntity<UserProfileDto> getMyProfile(
            @AuthenticationPrincipal AuthenticatedUserPrincipal principal
    ) {
        return ResponseEntity.ok(
                userService.getMyProfile(principal.userId())
        );
    }

    @PatchMapping()
    public ResponseEntity<UserProfileDto> updateMyProfile(
            @AuthenticationPrincipal AuthenticatedUserPrincipal principal,
            @Valid @RequestBody UserProfileDto request
    ) {

        return ResponseEntity.ok(
                userService.updateMyProfile(
                        principal.userId(),
                        request
                )
        );
    }


    // Upload or replace profile image
    @PostMapping(
            value = "/image",
            consumes = MediaType.MULTIPART_FORM_DATA_VALUE
    )
    public ResponseEntity<UserProfileDto> uploadProfileImage(
            @AuthenticationPrincipal AuthenticatedUserPrincipal principal,
            @RequestParam("file") MultipartFile file
    ) {
        return ResponseEntity.status(HttpStatus.OK)
                .body(
                        userService.uploadProfileImage(
                                principal.userId(),
                                file
                        )
                );
    }

    @DeleteMapping("/image")
    public ResponseEntity<Void> removeProfileImage(
            @AuthenticationPrincipal AuthenticatedUserPrincipal principal
    ) {
        userService.removeProfileImage(principal.userId());
        return ResponseEntity.noContent().build();
    }
}
