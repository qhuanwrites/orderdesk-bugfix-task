package com.example.orderdesk.web.dto;

import com.example.orderdesk.model.OrderStatus;
import jakarta.validation.constraints.NotNull;

public record StatusUpdateRequest(
        @NotNull OrderStatus status,
        @NotNull Long version
) {
}
