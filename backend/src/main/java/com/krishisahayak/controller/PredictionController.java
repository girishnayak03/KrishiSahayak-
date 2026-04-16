package com.krishisahayak.controller;

import com.krishisahayak.dto.PredictionRequest;
import com.krishisahayak.entity.Prediction;
import com.krishisahayak.entity.User;
import com.krishisahayak.service.PredictionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class PredictionController {

    private final PredictionService predictionService;

    @PostMapping("/predict")
    public ResponseEntity<Map<String, Object>> predict(
            @Valid @RequestBody PredictionRequest request,
            @AuthenticationPrincipal User user
    ) {
        Map<String, Object> result = predictionService.predict(request, user);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/predictions/history")
    public ResponseEntity<List<Prediction>> getHistory(
            @AuthenticationPrincipal User user
    ) {
        if (user == null) {
            return ResponseEntity.status(401).build();
        }
        List<Prediction> history = predictionService.getUserHistory(user.getId());
        return ResponseEntity.ok(history);
    }
}
