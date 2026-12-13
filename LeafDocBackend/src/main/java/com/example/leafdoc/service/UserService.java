package com.example.leafdoc.service;

import com.example.leafdoc.DTO.UserProfileDto;
import com.example.leafdoc.client.ImageStorageClient;
import com.example.leafdoc.entity.User;
import com.example.leafdoc.exceptions.ResourceNotFoundException;
import com.example.leafdoc.repository.UserRepository;
import com.example.leafdoc.util.ImageFile;
import com.example.leafdoc.util.ImageValidator;
import com.example.leafdoc.util.StoragePathGenarator;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.multipart.MultipartFile;

@Slf4j
@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepo;
    private final ImageStorageClient imageStorageClient;
    private final ImageValidator imageValidator;


    // Get current user's profile
    @Transactional(readOnly = true)
    public UserProfileDto getMyProfile(Long userId) {

        User user = userRepo.findById(userId)
                .orElseThrow(ResourceNotFoundException::new);

        String imageUrl = user.getImagePath() == null
                ? null
                : imageStorageClient.getPublicImageUrl( user.getImagePath() );

        return UserProfileDto.from(user, imageUrl);
    }


    // Update name and bio
    @Transactional
    public UserProfileDto updateMyProfile(
            Long userId,
            UserProfileDto request
    ) {

        User user = userRepo.findById(userId)
                .orElseThrow(ResourceNotFoundException::new);

        if (request.name() != null) {
            user.setName(request.name().trim());
        }

        if (request.bio() != null) {
            String bio = request.bio().trim();
            user.setBio(bio.isEmpty() ? null : bio);
        }

        user = userRepo.save(user);

        String imageUrl = user.getImagePath() == null
                ? null
                : imageStorageClient.getPublicImageUrl( user.getImagePath() );

        return UserProfileDto.from(user, imageUrl);
    }


    // Upload or replace profile image
    @Transactional
    public UserProfileDto uploadProfileImage(
            Long userId,
            MultipartFile file
    ) {

        User user = userRepo.findById(userId)
                .orElseThrow(ResourceNotFoundException::new);

        ImageFile imageFile = new ImageFile(file, imageValidator);

        String newPath = StoragePathGenarator.profileImage(
                userId,
                imageFile.getExtension()
        );

        String oldPath = user.getImagePath();

        // Upload new image first
        imageStorageClient.upload(imageFile, newPath);

        try {

            user.setImagePath(newPath);
            user = userRepo.saveAndFlush(user);

            // Delete old image after successful database update
            if (oldPath != null && !oldPath.equals(newPath)) {
                TransactionSynchronizationManager.registerSynchronization(
                        new TransactionSynchronization() {
                            @Override
                            public void afterCommit() {
                                imageStorageClient.delete(oldPath);
                            }
                        }
                );
            }

            String imageUrl = user.getImagePath() == null
                    ? null
                    : imageStorageClient.getPublicImageUrl(
                    user.getImagePath()
            );

            return UserProfileDto.from(user, imageUrl);

        } catch (RuntimeException ex) {
            try {
                imageStorageClient.delete(newPath);
            } catch (RuntimeException cleanupEx) {
                ex.addSuppressed(cleanupEx);
            }
            throw ex;
        }
    }


    // Remove profile image
    @Transactional
    public void removeProfileImage(Long userId) {

        User user = userRepo.findById(userId)
                .orElseThrow(ResourceNotFoundException::new);

        String oldPath = user.getImagePath();

        if (oldPath == null) return;

        user.setImagePath(null);
        userRepo.saveAndFlush(user);

        // runs if db commited successfully
        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {
                    @Override
                    public void afterCommit() {
                        imageStorageClient.delete(oldPath);
                    }
                }
        );
    }

}