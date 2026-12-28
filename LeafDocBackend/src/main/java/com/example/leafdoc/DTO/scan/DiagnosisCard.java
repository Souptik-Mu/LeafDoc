package com.example.leafdoc.DTO.scan;

import com.example.leafdoc.DTO.prediction.ModelInfo;
import com.example.leafdoc.DTO.prediction.PhotoQuality;
import com.example.leafdoc.DTO.prediction.PredictionItem;
import com.example.leafdoc.enums.ScanStatus;

import java.util.List;

/**
 * Concise, user-facing diagnosis built from raw ML predictions and the disease catalog.
 * Raw probabilities stay under {@code details} so the main view is never a wall of text.
 */
public record DiagnosisCard(
        String headline,
        ScanStatus status,
        String confidenceBand,      // HIGH | MODERATE | LOW
        int confidencePercent,
        String urgency,
        String summary,
        List<String> nextSteps,
        List<Alternative> alternatives,
        PhotoQuality photoQuality,
        Details details
) {
    public record Alternative(String displayName, int percent) {}

    public record Details(ModelInfo modelInfo, List<PredictionItem> rawPredictions) {}
}
