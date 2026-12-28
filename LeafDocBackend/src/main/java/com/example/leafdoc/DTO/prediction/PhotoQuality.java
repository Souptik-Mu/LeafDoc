package com.example.leafdoc.DTO.prediction;

import java.util.List;

public record PhotoQuality(
        String rating,
        List<String> tips
) {}
