package com.krishisahayak.kafka;

import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Service;

@Service
@Slf4j
@ConditionalOnProperty(name = "kafka.enabled", havingValue = "true")
public class KafkaConsumerService {

    @KafkaListener(topics = KafkaConfig.PREDICTION_RESULT_TOPIC, groupId = "krishisahayak-group")
    public void consumePredictionResult(PredictionEvent event) {
        log.info("Received prediction result: eventId={}, crop={}, confidence={}",
                event.getEventId(), event.getTopCrop(), event.getConfidence());
    }

    @KafkaListener(topics = KafkaConfig.ADVISORY_TOPIC, groupId = "krishisahayak-group")
    public void consumeAdvisoryEvent(PredictionEvent event) {
        log.info("Received advisory event: eventId={}, district={}",
                event.getEventId(), event.getDistrict());
    }
}
