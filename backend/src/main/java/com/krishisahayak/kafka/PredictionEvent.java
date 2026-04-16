package com.krishisahayak.kafka;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PredictionEvent {
    private String eventId;
    private String userId;
    private String district;
    private Double nitrogen;
    private Double phosphorus;
    private Double potassium;
    private Double ph;
    private Double temperature;
    private Double humidity;
    private Double rainfall;
    private String topCrop;
    private Double confidence;
    private String status; // REQUESTED, COMPLETED, FAILED
    private LocalDateTime timestamp;
}
