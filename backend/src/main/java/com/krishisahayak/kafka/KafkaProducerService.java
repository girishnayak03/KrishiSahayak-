package com.krishisahayak.kafka;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
@ConditionalOnProperty(name = "kafka.enabled", havingValue = "true")
public class KafkaProducerService {

    private final KafkaTemplate<String, PredictionEvent> kafkaTemplate;

    public void publishPredictionRequest(PredictionEvent event) {
        event.setEventId(UUID.randomUUID().toString());
        event.setTimestamp(LocalDateTime.now());
        event.setStatus("REQUESTED");

        kafkaTemplate.send(KafkaConfig.PREDICTION_REQUEST_TOPIC, event.getEventId(), event)
                .whenComplete((result, ex) -> {
                    if (ex != null) {
                        log.error("Failed to publish prediction event: {}", ex.getMessage());
                    } else {
                        log.info("Prediction event published: {}", event.getEventId());
                    }
                });
    }

    public void publishPredictionResult(PredictionEvent event) {
        event.setTimestamp(LocalDateTime.now());
        event.setStatus("COMPLETED");

        kafkaTemplate.send(KafkaConfig.PREDICTION_RESULT_TOPIC, event.getEventId(), event)
                .whenComplete((result, ex) -> {
                    if (ex != null) {
                        log.error("Failed to publish result event: {}", ex.getMessage());
                    } else {
                        log.info("Result event published: {}", event.getEventId());
                    }
                });
    }
}
