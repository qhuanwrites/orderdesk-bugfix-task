package com.example.orderdesk.web.dto;

import com.example.orderdesk.model.Order;
import com.example.orderdesk.model.OrderStatus;

import java.math.BigDecimal;
import java.time.Instant;

public record OrderResponse(
        Long id,
        String orderNo,
        String customerName,
        OrderStatus status,
        BigDecimal amount,
        Instant createdAt,
        Long version
) {

    public static OrderResponse from(Order order) {
        return new OrderResponse(
                order.getId(),
                order.getOrderNo(),
                order.getCustomerName(),
                order.getStatus(),
                order.getAmount(),
                order.getCreatedAt(),
                order.getVersion()
        );
    }
}
