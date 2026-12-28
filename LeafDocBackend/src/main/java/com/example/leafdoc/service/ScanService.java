package com.example.leafdoc.service;

import com.example.leafdoc.DTO.prediction.MlPredictResponse;
import com.example.leafdoc.DTO.prediction.PredictionItem;
import com.example.leafdoc.DTO.scan.DiagnosisCard;
import com.example.leafdoc.DTO.scan.ScanHistoryResponse;
import com.example.leafdoc.DTO.scan.ScanResponse;
import com.example.leafdoc.client.ImageStorageClient;
import com.example.leafdoc.client.MlServiceClient;
import com.example.leafdoc.entity.Disease;
import com.example.leafdoc.entity.Scan;
import com.example.leafdoc.entity.User;
import com.example.leafdoc.exceptions.ResourceNotFoundException;
import com.example.leafdoc.repository.DiseaseRepository;
import com.example.leafdoc.repository.PlantRepository;
import com.example.leafdoc.repository.ScanRepository;
import com.example.leafdoc.repository.UserRepository;
import com.example.leafdoc.util.ImageFile;
import com.example.leafdoc.util.ImageValidator;
import com.example.leafdoc.util.StoragePathGenarator;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.hibernate.Hibernate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.multipart.MultipartFile;

@Slf4j
@Service
@RequiredArgsConstructor
public class ScanService {

    private final UserRepository userRepo;
    private final PlantRepository plantRepo;
    private final ScanRepository scanRepo;
    private final DiseaseRepository diseaseRepo;
    private final MlServiceClient mlClient;
    private final DiagnosisCardService diagnosisCardService;
    private final ImageStorageClient imageStorageClient;
    private final ImageValidator imageValidator;
    private final TransactionTemplate transactionTemplate;

    public ScanResponse createScan(
            MultipartFile file,
            Long uId
    ) {

        User user = userRepo.findById(uId)
                .orElseThrow(() -> new UsernameNotFoundException(
                        "Authenticated user not found."
                ));

        ImageFile image = new ImageFile(file, imageValidator);  // validates eagerly

        String path = StoragePathGenarator.scanImage(user.getId(), image.getExtension());

        boolean uploaded = false;
        boolean persisted = false;
        try {
            // External calls happen outside a DB transaction to avoid holding connections.
            String publicUrl = imageStorageClient.upload(image, path);
            uploaded = true;

            MlPredictResponse resp = mlClient.predict(image);
            DiagnosisCard card = diagnosisCardService.fromPrediction(resp);
            PredictionItem prediction = card.details().rawPredictions().getFirst();

            Disease disease = diseaseRepo.findByMlClassLabel(prediction.mlClassLabel()).orElse(null);

            Scan scan = new Scan();
            scan.setUser(user);
            scan.setDisease(disease);
            scan.setPredictedClassLabel(prediction.mlClassLabel());
            scan.setConfidence(prediction.confidenceScore());
            scan.setImagePath(path);
            scan.setTitle(
                    disease != null
                            ? disease.getName()
                            : "Unknown diagnosis"
            );

            scan.setStatus(card.status());

            ScanResponse response = transactionTemplate.execute(status -> {
                Scan savedScan = scanRepo.saveAndFlush(scan);

                // Initialize lazy relations before the transaction closes.
                if (savedScan.getDisease() != null) {
                    Hibernate.initialize(savedScan.getDisease());
                    Hibernate.initialize(savedScan.getDisease().getCrop());
                }

                return ScanResponse.from(savedScan, publicUrl, card);
            });
            persisted = true;

            return response;

        } catch (RuntimeException ex) {
            // If DB persistence fails after upload, remove the orphaned object.
            if (uploaded && !persisted) {
                try {
                    imageStorageClient.delete(path);
                } catch (RuntimeException cleanupEx) {
                    log.error("Failed to clean up uploaded scan image: {}", path, cleanupEx);
                    ex.addSuppressed(cleanupEx);
                }
            }
            log.error("Scan processing failed. userId={}, path={}", uId, path, ex);
            throw ex;
        }
    }

    // get scan history
    @Transactional(readOnly = true)
    public Page<ScanHistoryResponse> getScanHistory(
            Long userId,
            Pageable pageable
    ) {
        return scanRepo
                .findScanHistory(userId, pageable)
                .map(ScanHistoryResponse::from);
    }

    // get scan details
    @Transactional(readOnly = true)
    public ScanResponse getScanDetails(
            Long scanId,
            Long userId
    ) {
        Scan scan = scanRepo.findScanDetails(scanId, userId)
                .orElseThrow(ResourceNotFoundException::new);

        if (scan.getDisease() != null) {      // initialize the lazy relations
            Hibernate.initialize( scan.getDisease() );
            Hibernate.initialize( scan.getDisease().getCrop() );
        }

        return ScanResponse.from(
                scan,
                imageStorageClient.getPublicImageUrl(scan.getImagePath()),
                diagnosisCardService.fromScan(scan)
        );

    }

    // scan delete
    @Transactional
    public void deleteScan(Long scanId, Long userId) {

        Scan scan = scanRepo.findScanDetails(scanId, userId)
                .orElseThrow(ResourceNotFoundException::new);

        String imagePath = scan.getImagePath();
        scanRepo.delete(scan);
        scanRepo.flush();

        // Delete storage object only after the DB transaction commits.
        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {
                    @Override
                    public void afterCommit() {
                        try {
                            imageStorageClient.delete(imagePath);
                        } catch (RuntimeException ex) {
                            log.error(
                                    "Failed to delete scan image from storage after commit: {}",
                                    imagePath,
                                    ex
                            );
                        }
                    }
                }
        );
    }
}
