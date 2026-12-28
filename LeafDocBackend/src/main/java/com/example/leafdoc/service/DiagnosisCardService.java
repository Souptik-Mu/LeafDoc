package com.example.leafdoc.service;

import com.example.leafdoc.DTO.prediction.ModelInfo;
import com.example.leafdoc.DTO.prediction.PhotoQuality;
import com.example.leafdoc.DTO.prediction.PredictionItem;
import com.example.leafdoc.DTO.prediction.MlPredictResponse;
import com.example.leafdoc.DTO.scan.DiagnosisCard;
import com.example.leafdoc.entity.Disease;
import com.example.leafdoc.entity.Scan;
import com.example.leafdoc.enums.ScanStatus;
import com.example.leafdoc.exceptions.MlServiceResponseException;
import com.example.leafdoc.repository.DiseaseRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

/**
 * Turns raw ML output into a short, interactive-friendly diagnosis card.
 * All user-facing condition text comes from the disease catalog.
 */
@Service
public class DiagnosisCardService {

    private static final BigDecimal HIGH_BAND = new BigDecimal("0.85");
    private static final BigDecimal CLOSE_CALL_MARGIN = new BigDecimal("0.15");
    private static final BigDecimal MIN_ALTERNATIVE = new BigDecimal("0.05");
    private static final int MAX_NEXT_STEPS = 3;
    private static final int MAX_ALTERNATIVES = 2;

    private final DiseaseRepository diseaseRepo;
    private final BigDecimal confidenceThreshold;

    public DiagnosisCardService(
            DiseaseRepository diseaseRepo,
            @Value("${leafdoc.scan.confidence-threshold:0.75}") BigDecimal confidenceThreshold
    ) {
        this.diseaseRepo = diseaseRepo;
        this.confidenceThreshold = confidenceThreshold;
    }

    public ScanStatus resolveStatus(Disease disease, BigDecimal confidence) {
        if (disease == null) return ScanStatus.UNSUPPORTED;
        if (confidence.compareTo(confidenceThreshold) < 0) return ScanStatus.UNCERTAIN;
        return disease.isHealthy() ? ScanStatus.HEALTHY : ScanStatus.DISEASE_DETECTED;
    }

    /** Full card for a fresh prediction, including alternatives, photo quality and model details. */
    public DiagnosisCard fromPrediction(MlPredictResponse response) {
        List<PredictionItem> ranked = response == null || response.prediction() == null
                ? List.of()
                : response.prediction().stream()
                        .filter(item -> item != null && item.confidenceScore() != null)
                        .sorted(Comparator.comparing(PredictionItem::confidenceScore).reversed())
                        .toList();
        if (ranked.isEmpty()) {
            throw new MlServiceResponseException("Missing prediction.");
        }

        PredictionItem top = ranked.getFirst();
        Disease disease = diseaseRepo.findByMlClassLabel(top.mlClassLabel()).orElse(null);
        BigDecimal confidence = top.confidenceScore();
        ScanStatus status = resolveStatus(disease, confidence);

        BigDecimal runnerUp = ranked.size() > 1
                ? ranked.get(1).confidenceScore()
                : BigDecimal.ZERO;
        BigDecimal margin = confidence.subtract(runnerUp);

        // Only surface friendly catalog names; unknown labels stay out of the main view.
        List<DiagnosisCard.Alternative> alternatives = ranked.subList(1, ranked.size()).stream()
                .filter(item -> item.confidenceScore().compareTo(MIN_ALTERNATIVE) >= 0)
                .map(item -> diseaseRepo.findByMlClassLabel(item.mlClassLabel())
                        .map(d -> new DiagnosisCard.Alternative(
                                d.getName(), toPercent(item.confidenceScore()))))
                .flatMap(Optional::stream)
                .limit(MAX_ALTERNATIVES)
                .toList();

        String confidenceBand = confidence.compareTo(HIGH_BAND) >= 0
                && margin.compareTo(CLOSE_CALL_MARGIN) >= 0
                && status != ScanStatus.UNCERTAIN
                && status != ScanStatus.UNSUPPORTED
                ? "HIGH"
                : status == ScanStatus.UNCERTAIN || status == ScanStatus.UNSUPPORTED
                        ? "LOW"
                        : "MODERATE";

        ModelInfo modelInfo = response.modelInfo();
        DiagnosisCard.Details details = new DiagnosisCard.Details(modelInfo, ranked);

        return build(disease, confidence, status, confidenceBand, alternatives,
                response.photoQuality(), details);
    }

    /** Compact card for saved scans, built from the persisted top prediction. */
    public DiagnosisCard fromScan(Scan scan) {
        Disease disease = scan.getDisease();
        ScanStatus status = scan.getStatus();
        BigDecimal confidence = scan.getConfidence() == null
                ? BigDecimal.ZERO
                : scan.getConfidence();

        String band = status == ScanStatus.UNCERTAIN || status == ScanStatus.UNSUPPORTED
                ? "LOW"
                : confidence.compareTo(HIGH_BAND) >= 0 ? "HIGH" : "MODERATE";

        return build(disease, confidence, status, band, List.of(), null, null);
    }

    private DiagnosisCard build(
            Disease disease,
            BigDecimal confidence,
            ScanStatus status,
            String confidenceBand,
            List<DiagnosisCard.Alternative> alternatives,
            PhotoQuality photoQuality,
            DiagnosisCard.Details details
    ) {
        String headline = switch (status) {
            case UNCERTAIN -> "Not quite sure yet";
            case UNSUPPORTED -> "Not supported yet";
            case HEALTHY, DISEASE_DETECTED -> disease.getName();
        };

        String urgency = switch (status) {
            case HEALTHY -> "No action needed";
            case UNCERTAIN -> "Try another photo";
            case UNSUPPORTED -> "Try a supported crop";
            case DISEASE_DETECTED -> "HIGH".equals(confidenceBand)
                    ? "Care recommended soon"
                    : "Check and confirm";
        };

        String summary = switch (status) {
            case HEALTHY, DISEASE_DETECTED -> disease.getDescription();
            case UNCERTAIN -> "We're not confident enough to name a disease. "
                    + "Try a clear, well-lit photo of a single leaf.";
            case UNSUPPORTED -> "This leaf or crop isn't supported yet. "
                    + "Try a leaf from one of our supported crops.";
        };

        List<String> nextSteps = switch (status) {
            case DISEASE_DETECTED -> limitOrDefault(disease.getTreatment(), MAX_NEXT_STEPS,
                    limit(disease.getCareTips(), MAX_NEXT_STEPS));
            case HEALTHY -> limitOrDefault(disease.getCareTips(), 2,
                    limit(disease.getPrevention(), 2));
            case UNCERTAIN -> List.of(
                    "Use natural light and avoid shadows",
                    "Fill the frame with a single leaf",
                    "Hold the camera steady");
            case UNSUPPORTED -> List.of(
                    "Try a leaf from a supported crop",
                    "Make sure the whole leaf is visible");
        };

        return new DiagnosisCard(
                headline,
                status,
                confidenceBand,
                toPercent(confidence),
                urgency,
                summary,
                nextSteps,
                alternatives,
                photoQuality,
                details
        );
    }

    private static List<String> limitOrDefault(List<String> values, int max, List<String> fallback) {
        List<String> limited = limit(values, max);
        return limited.isEmpty() ? fallback : limited;
    }

    private static List<String> limit(List<String> values, int max) {
        if (values == null) return List.of();
        return values.stream().filter(s -> s != null && !s.isBlank()).limit(max).toList();
    }

    private static int toPercent(BigDecimal confidence) {
        return confidence.movePointRight(2)
                .setScale(0, RoundingMode.HALF_UP)
                .intValue();
    }
}
