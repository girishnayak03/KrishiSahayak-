package com.krishisahayak.service;

import com.krishisahayak.dto.PredictionRequest;
import com.krishisahayak.entity.Prediction;
import com.krishisahayak.entity.User;
import com.krishisahayak.kafka.KafkaProducerService;
import com.krishisahayak.kafka.PredictionEvent;
import com.krishisahayak.repository.PredictionRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
@Slf4j
public class PredictionService {

    private final PredictionRepository predictionRepository;
    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    @Value("${ml.service.url}")
    private String mlServiceUrl;

    // Kafka producer is optional - null when kafka.enabled=false
    @Autowired(required = false)
    private KafkaProducerService kafkaProducer;

    @SuppressWarnings("unchecked")
    public Map<String, Object> predict(PredictionRequest request, User user) {
        String mlEndpoint = mlServiceUrl + "/api/predict";

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        Map<String, Object> mlRequest = new HashMap<>();
        mlRequest.put("N", request.getN() != null ? request.getN() : 0.0);
        mlRequest.put("P", request.getP() != null ? request.getP() : 0.0);
        mlRequest.put("K", request.getK() != null ? request.getK() : 0.0);
        mlRequest.put("pH", request.getPh() != null ? request.getPh() : 7.0);
        mlRequest.put("temperature", request.getTemperature() != null ? request.getTemperature() : 25.0);
        mlRequest.put("humidity", request.getHumidity() != null ? request.getHumidity() : 60.0);
        mlRequest.put("rainfall", request.getRainfall() != null ? request.getRainfall() : 500.0);
        mlRequest.put("district", request.getDistrict() != null ? request.getDistrict() : "Pune");
        mlRequest.put("top_k", 3);

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(mlRequest, headers);

        log.info("Calling ML service for district: {}", request.getDistrict());

        ResponseEntity<Map<String, Object>> response = restTemplate.exchange(
                mlEndpoint, HttpMethod.POST, entity,
                new org.springframework.core.ParameterizedTypeReference<Map<String, Object>>() {}
        );

        Map<String, Object> mlResponse = response.getBody();

        // Save to database if user is authenticated
        if (user != null && mlResponse != null && Boolean.TRUE.equals(mlResponse.get("success"))) {
            try {
                List<Map<String, Object>> predictions =
                        (List<Map<String, Object>>) mlResponse.get("predictions");

                if (predictions != null && !predictions.isEmpty()) {
                    Map<String, Object> topPred = predictions.get(0);

                    Prediction prediction = Prediction.builder()
                            .user(user)
                            .district(request.getDistrict())
                            .nitrogen(request.getN())
                            .phosphorus(request.getP())
                            .potassium(request.getK())
                            .phValue(request.getPh())
                            .temperature(request.getTemperature())
                            .humidity(request.getHumidity())
                            .rainfall(request.getRainfall())
                            .topCrop((String) topPred.get("crop"))
                            .topConfidence(((Number) topPred.get("confidence")).doubleValue())
                            .allPredictions(objectMapper.writeValueAsString(predictions))
                            .build();

                    predictionRepository.save(prediction);
                    log.info("Prediction saved for user: {}", user.getEmail());

                    // Publish event to Kafka if enabled
                    if (kafkaProducer != null) {
                        PredictionEvent event = PredictionEvent.builder()
                                .userId(user.getId().toString())
                                .district(request.getDistrict())
                                .nitrogen(request.getN())
                                .phosphorus(request.getP())
                                .potassium(request.getK())
                                .ph(request.getPh())
                                .temperature(request.getTemperature())
                                .humidity(request.getHumidity())
                                .rainfall(request.getRainfall())
                                .topCrop((String) topPred.get("crop"))
                                .confidence(((Number) topPred.get("confidence")).doubleValue())
                                .build();
                        kafkaProducer.publishPredictionResult(event);
                    }
                }
            } catch (Exception e) {
                log.error("Error saving prediction: {}", e.getMessage());
            }
        }

        return mlResponse;
    }

    public List<Prediction> getUserHistory(Long userId) {
        return predictionRepository.findByUserIdOrderByCreatedAtDesc(userId);
    }
}
