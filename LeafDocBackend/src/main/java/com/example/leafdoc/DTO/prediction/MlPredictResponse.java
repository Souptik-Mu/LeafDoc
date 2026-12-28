package com.example.leafdoc.DTO.prediction;

import java.util.List;

public record MlPredictResponse(
        String predictionStatus,
        List<PredictionItem> prediction,
        ModelInfo modelInfo,
        PhotoQuality photoQuality
) {
}
