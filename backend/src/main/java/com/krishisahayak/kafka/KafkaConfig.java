package com.krishisahayak.kafka;

import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;

@Configuration
@ConditionalOnProperty(name = "kafka.enabled", havingValue = "true")
public class KafkaConfig {

    public static final String PREDICTION_REQUEST_TOPIC = "prediction-requests";
    public static final String PREDICTION_RESULT_TOPIC = "prediction-results";
    public static final String ADVISORY_TOPIC = "advisory-events";

    @Bean
    public NewTopic predictionRequestTopic() {
        return TopicBuilder.name(PREDICTION_REQUEST_TOPIC)
                .partitions(3)
                .replicas(1)
                .build();
    }

    @Bean
    public NewTopic predictionResultTopic() {
        return TopicBuilder.name(PREDICTION_RESULT_TOPIC)
                .partitions(3)
                .replicas(1)
                .build();
    }

    @Bean
    public NewTopic advisoryTopic() {
        return TopicBuilder.name(ADVISORY_TOPIC)
                .partitions(3)
                .replicas(1)
                .build();
    }
}
