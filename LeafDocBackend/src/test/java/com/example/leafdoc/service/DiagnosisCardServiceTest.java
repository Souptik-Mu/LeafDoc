package com.example.leafdoc.service;

import com.example.leafdoc.DTO.prediction.ModelInfo;
import com.example.leafdoc.DTO.prediction.MlPredictResponse;
import com.example.leafdoc.DTO.prediction.PhotoQuality;
import com.example.leafdoc.DTO.prediction.PredictionItem;
import com.example.leafdoc.DTO.scan.DiagnosisCard;
import com.example.leafdoc.entity.Disease;
import com.example.leafdoc.enums.ScanStatus;
import com.example.leafdoc.repository.DiseaseRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class DiagnosisCardServiceTest {

    private DiseaseRepository diseaseRepo;
    private DiagnosisCardService service;

    @BeforeEach
    void setUp() {
        diseaseRepo = mock(DiseaseRepository.class);
        service = new DiagnosisCardService(diseaseRepo, new BigDecimal("0.75"));
    }

    @Test
    void highConfidenceBuildsConciseCardFromCatalog() {
        Disease blight = disease("Tomato___Early_blight", "Tomato Early Blight",
                "A fungal disease that causes dark spots on leaves.",
                List.of("Remove affected leaves", "Water at the base", "Improve airflow", "Mulch around plants"),
                false);
        Disease healthy = disease("Tomato___healthy", "Healthy tomato leaf",
                "This leaf looks healthy.", List.of(), true);

        when(diseaseRepo.findByMlClassLabel("Tomato___Early_blight")).thenReturn(Optional.of(blight));
        when(diseaseRepo.findByMlClassLabel("Tomato___healthy")).thenReturn(Optional.of(healthy));

        MlPredictResponse resp = new MlPredictResponse(
                "SUCCESS",
                List.of(
                        new PredictionItem("Tomato___healthy", new BigDecimal("0.06")),
                        new PredictionItem("Tomato___Early_blight", new BigDecimal("0.92"))
                ),
                new ModelInfo("LeafDoc-MobileNetV2", "5.0.0-clean", 224),
                new PhotoQuality("GOOD", List.of())
        );

        DiagnosisCard card = service.fromPrediction(resp);

        assertThat(card.status()).isEqualTo(ScanStatus.DISEASE_DETECTED);
        assertThat(card.headline()).isEqualTo("Tomato Early Blight");
        assertThat(card.confidenceBand()).isEqualTo("HIGH");
        assertThat(card.confidencePercent()).isEqualTo(92);
        assertThat(card.summary()).isEqualTo(blight.getDescription());
        assertThat(card.nextSteps()).containsExactly("Remove affected leaves", "Water at the base", "Improve airflow");
        assertThat(card.alternatives()).containsExactly(new DiagnosisCard.Alternative("Healthy tomato leaf", 6));
        assertThat(card.details().rawPredictions()).hasSize(2);
    }

    @Test
    void lowConfidenceReturnsUncertainWithPhotoTips() {
        Disease blight = disease("Tomato___Early_blight", "Tomato Early Blight",
                "A fungal disease.", List.of("Remove affected leaves"), false);
        when(diseaseRepo.findByMlClassLabel("Tomato___Early_blight")).thenReturn(Optional.of(blight));

        MlPredictResponse resp = new MlPredictResponse(
                "SUCCESS",
                List.of(new PredictionItem("Tomato___Early_blight", new BigDecimal("0.60"))),
                new ModelInfo("LeafDoc-MobileNetV2", "5.0.0-clean", 224),
                new PhotoQuality("POOR", List.of("Hold the camera steady", "Use brighter light"))
        );

        DiagnosisCard card = service.fromPrediction(resp);

        assertThat(card.status()).isEqualTo(ScanStatus.UNCERTAIN);
        assertThat(card.headline()).isEqualTo("Not quite sure yet");
        assertThat(card.confidenceBand()).isEqualTo("LOW");
        assertThat(card.urgency()).isEqualTo("Try another photo");
        assertThat(card.photoQuality().tips()).hasSize(2);
    }

    @Test
    void unknownLabelStaysSupportedWithoutExposingRawClass() {
        when(diseaseRepo.findByMlClassLabel("Unknown___class")).thenReturn(Optional.empty());

        MlPredictResponse resp = new MlPredictResponse(
                "SUCCESS",
                List.of(new PredictionItem("Unknown___class", new BigDecimal("0.91"))),
                null,
                null
        );

        DiagnosisCard card = service.fromPrediction(resp);

        assertThat(card.status()).isEqualTo(ScanStatus.UNSUPPORTED);
        assertThat(card.headline()).isEqualTo("Not supported yet");
        assertThat(card.alternatives()).isEmpty();
    }

    private static Disease disease(
            String label, String name, String description, List<String> treatment, boolean healthy
    ) {
        Disease d = new Disease();
        d.setMlClassLabel(label);
        d.setName(name);
        d.setDescription(description);
        d.setTreatment(treatment);
        d.setCareTips(List.of());
        d.setPrevention(List.of());
        d.setHealthy(healthy);
        return d;
    }
}
