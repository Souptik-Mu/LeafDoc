package com.example.leafdoc.controllers;

import com.example.leafdoc.DTO.prediction.MlPredictResponse;
import com.example.leafdoc.DTO.scan.DiagnosisCard;
import com.example.leafdoc.client.MlServiceClient;
import com.example.leafdoc.service.DiagnosisCardService;
import com.example.leafdoc.util.ImageFile;
import com.example.leafdoc.util.ImageValidator;
import lombok.RequiredArgsConstructor;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

@RequiredArgsConstructor
@RestController
@RequestMapping("/ml")
public class MlController {

    private final MlServiceClient mlServiceClient;
    private final ImageValidator imageValidator;
    private final DiagnosisCardService diagnosisCardService;

    @PostMapping(
            value = "/predict",
            consumes = MediaType.MULTIPART_FORM_DATA_VALUE
    )
    public ResponseEntity<DiagnosisCard> predict(
            @RequestParam("file") MultipartFile file
    ) {
        MlPredictResponse resp = mlServiceClient.predict(new ImageFile(file, imageValidator));
        return ResponseEntity.ok(diagnosisCardService.fromPrediction(resp));
    }

    @GetMapping("/test")
    public ResponseEntity<Map<String, Object>> test() {
        return ResponseEntity.ok().body(mlServiceClient.check());
    }
}
