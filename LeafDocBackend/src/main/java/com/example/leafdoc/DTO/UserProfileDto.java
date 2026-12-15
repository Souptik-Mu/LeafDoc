package com.example.leafdoc.DTO;

import com.example.leafdoc.entity.User;
import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.time.Instant;

public record UserProfileDto(

        @JsonProperty(access = JsonProperty.Access.READ_ONLY)
        Long id,

        @NotBlank(message = "Name cannot be blank")
        @Size(max = 100, message = "Name cannot exceed 100 characters")
        String name,

        @JsonProperty(access = JsonProperty.Access.READ_ONLY)
        String email,

        @Size(max = 1000, message = "Bio cannot exceed 1000 characters")
        String bio,

        @JsonProperty(access = JsonProperty.Access.READ_ONLY)
        String profileImageUrl,

        @JsonProperty(access = JsonProperty.Access.READ_ONLY)
        Instant joinedAt
) {
    public static UserProfileDto from(User user, String publicImageUrl) {
        return new UserProfileDto(
                user.getId(),
                user.getName(),
                user.getEmail(),
                user.getBio(),
                publicImageUrl,
                user.getCreatedAt()
        );
    }
}
