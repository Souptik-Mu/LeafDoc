package com.example.leafdoc.service;

import com.example.leafdoc.DTO.ImageResponse;
import com.example.leafdoc.DTO.plant.CreatePlantRequest;
import com.example.leafdoc.DTO.plant.PlantResponse;
import com.example.leafdoc.client.ImageStorageClient;
import com.example.leafdoc.entity.Crop;
import com.example.leafdoc.entity.Plant;
import com.example.leafdoc.entity.PlantImage;
import com.example.leafdoc.entity.User;
import com.example.leafdoc.exceptions.ResourceNotFoundException;
import com.example.leafdoc.repository.CropRepository;
import com.example.leafdoc.repository.PlantImageRepository;
import com.example.leafdoc.repository.PlantRepository;
import com.example.leafdoc.util.ImageFile;
import com.example.leafdoc.util.ImageValidator;
import com.example.leafdoc.util.StoragePathGenarator;
import jakarta.persistence.EntityManager;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class PlantService {

    private final EntityManager entityManager; // spring provides
    private final ImageStorageClient imageStorageClient;
    private final PlantRepository plantRepo;
    private final PlantImageRepository plantImageRepo;
    private final CropRepository cropRepo;
    private final ImageValidator imageValidator;

    @Transactional
    public PlantResponse createPlant(
            Long userId,
            CreatePlantRequest request
    ){
        /// assumes the reference is valid. doesn't load the full object.
        User user = entityManager.getReference(User.class, userId);
        Crop crop = cropRepo.findByName( request.cropName() )
                        .orElseThrow(() -> new IllegalArgumentException(
                            "Invalid crop: " + request.cropName()
                        ));


        Plant newPlant = new Plant();
        newPlant.setUser(user);
        newPlant.setNickname(request.nickname());
        newPlant.setCrop(crop);

        Plant savedPlant = plantRepo.save(newPlant);
        return PlantResponse.from(savedPlant);
    }

    @Transactional(readOnly = true)
    public List<String> getAvailableCrops() {
        return cropRepo.findAllByOrderByNameAsc()
                .stream()
                .map(Crop::getName)
                .toList();
    }


    @Transactional(readOnly = true)
    public Page<PlantResponse> getMyPlants(
            Long userId,
            Pageable pageable
    ){
        Page<Plant> plants = plantRepo.findAllByUserId(userId, pageable);

        List<Long> plantIds = plants.getContent()
                .stream()
                .map(Plant::getId)
                .toList();

        Map<Long, PlantImage> latestImages = plantIds.isEmpty()
                            ? Map.of()
                            : plantImageRepo.findLatestImagesByPlantIds(plantIds)
                                            .stream()
                                            .collect(Collectors.toMap(
                                                    image -> image.getPlant().getId(),
                                                    Function.identity()
                                            ));
        return plants.map(plant -> {
            PlantImage image = latestImages.get(plant.getId());

            ImageResponse latest =
                    image == null
                    ? null
                    : new ImageResponse(
                                image.getId(),
                                imageStorageClient.getPublicImageUrl(image.getObjectPath()),
                                image.getCreatedAt()
                        );

            return PlantResponse.from(plant, latest);
        });
    }

    @Transactional(readOnly = true)
    public PlantResponse getMyPlant(
            Long userId,
            Long plantId
    ){
        Plant plant = plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        ImageResponse latestImage = plantImageRepo
                .findLatestImageByPlantId(plantId)
                .map(image -> new ImageResponse(
                            image.getId(),
                            imageStorageClient.getPublicImageUrl(image.getObjectPath()),
                            image.getCreatedAt()
                ))
                .orElse(null);

       return  PlantResponse.from(plant, latestImage);
    }

    @Transactional
    public PlantResponse updateMyPlant(
            Long userId,
            Long plantId,
            String newNickname
    ){
        Plant plant = plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        plant.setNickname(newNickname);

        return PlantResponse.from(
                plantRepo.save(plant)
        );
    }

    @Transactional
    public void deleteMyPlant(
            Long userId,
            Long plantId
    ){
        Plant pl = plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        List<PlantImage> images = plantImageRepo.findAllByPlantId(plantId);
        List<String> objectPaths = images.stream()
                .map(PlantImage::getObjectPath)
                .toList();

        plantImageRepo.deleteAll(images);
        plantRepo.delete(pl);
        plantRepo.flush();

        // Delete storage objects only after the DB transaction commits.
        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {
                    @Override
                    public void afterCommit() {
                        for (String path : objectPaths) {
                            try {
                                imageStorageClient.delete(path);
                            } catch (RuntimeException ex) {
                                log.error(
                                        "Failed to delete plant image from storage after commit: {}",
                                        path,
                                        ex
                                );
                            }
                        }
                    }
                }
        );
    }

    /* * | Plant Image CRUD | * */

    @Transactional
    public ImageResponse uploadImage(
            Long userId,
            Long plantId,
            MultipartFile file
    ) {
        Plant plant = plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        ImageFile imageFile = new ImageFile(file, imageValidator);   /// auto validates

        String objectPath = StoragePathGenarator.plantImage(userId, plantId, imageFile.getExtension());
        String publicUrl  =  imageStorageClient.upload(imageFile, objectPath);

        // Compensate if the DB transaction rolls back
        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {
                    @Override
                    public void afterCompletion(int status) {

                        if (status == STATUS_ROLLED_BACK) {
                            try {
                                imageStorageClient.delete(objectPath);
                            } catch (RuntimeException ex) {
                                log.error(
                                        "Failed to clean up uploaded image: {}",
                                        objectPath,
                                        ex
                                );
                            }
                        }
                    }
                }
        );

        PlantImage plantImage = new PlantImage();
        plantImage.setObjectPath(objectPath);
        plantImage.setContentType(imageFile.getContentType());
        plantImage.setPlant(plant);

        PlantImage savedImage = plantImageRepo.saveAndFlush(plantImage);

        return new ImageResponse(
                savedImage.getId(),
                publicUrl,
                savedImage.getCreatedAt()
        );
    }

    @Transactional(readOnly = true)
    public Page<ImageResponse> getRecentPlantImages(Long userId, Long plantId, Pageable pageable){
        plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        return plantImageRepo.findRecentImagesByPlantId(plantId, pageable)
                .map(image -> new ImageResponse(
                                    image.getId(),
                                    imageStorageClient.getPublicImageUrl(image.getObjectPath()),
                                    image.getCreatedAt()
                ));
    }

    @Transactional
    public void deletePlantImage(Long userId, Long plantId, Long imageId){
        plantRepo.findByIdAndUserId(userId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        PlantImage image = plantImageRepo
                .findByImageIdAndPlantId(imageId, plantId)
                .orElseThrow(ResourceNotFoundException::new);

        plantImageRepo.delete(image);
        plantImageRepo.flush();
        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {
                    @Override
                    public void afterCommit() {
                        imageStorageClient.delete(image.getObjectPath());
                    }
                }
        );
    }
}
