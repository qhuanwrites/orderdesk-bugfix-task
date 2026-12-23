package com.example.orderdesk.service;

import com.example.orderdesk.model.Order;
import com.example.orderdesk.model.OrderStatus;
import com.example.orderdesk.repository.OrderRepository;
import com.example.orderdesk.web.dto.CreateOrderRequest;
import com.example.orderdesk.web.dto.OrderResponse;
import com.example.orderdesk.web.dto.PageResponse;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

@Service
public class OrderService {

    private final OrderRepository orderRepository;
    private final AtomicLong sequence = new AtomicLong(1025);

    public OrderService(OrderRepository orderRepository) {
        this.orderRepository = orderRepository;
    }

    @Transactional(readOnly = true)
    public PageResponse<OrderResponse> list(int page, int size, String status) {
        Sort sort = Sort.by(Sort.Order.desc("createdAt"), Sort.Order.desc("id"));
        List<Order> all = orderRepository.findAll(sort);

        int from = (page - 1) * size;
        int to = Math.min(from + size, all.size());
        List<Order> slice = all.subList(from, to);

        List<OrderResponse> items = slice.stream().map(OrderResponse::from).toList();
        if (status != null && !status.isBlank()) {
            items = items.stream()
                    .filter(item -> item.status().name().equalsIgnoreCase(status))
                    .toList();
        }

        int totalPages = (all.size() + size - 1) / size;
        return new PageResponse<>(items, page, size, all.size(), totalPages);
    }

    @Transactional(readOnly = true)
    public OrderResponse get(Long id) {
        return OrderResponse.from(orderRepository.findById(id)
                .orElseThrow(() -> new OrderNotFoundException(id)));
    }

    @Transactional
    public OrderResponse create(CreateOrderRequest request) {
        Order order = new Order();
        order.setOrderNo("ORD-" + sequence.incrementAndGet());
        order.setCustomerName(request.customerName());
        order.setStatus(OrderStatus.PENDING);
        order.setAmount(request.amount());
        order.setCreatedAt(Instant.now());
        order.setVersion(1L);
        return OrderResponse.from(orderRepository.save(order));
    }

    @Transactional
    public OrderResponse updateStatus(Long id, OrderStatus status, Long version) {
        Order order = orderRepository.findById(id)
                .orElseThrow(() -> new OrderNotFoundException(id));
        order.setStatus(status);
        order.setVersion(order.getVersion() + 1);
        return OrderResponse.from(orderRepository.save(order));
    }

    @Transactional(readOnly = true)
    public Map<String, Long> summary() {
        List<Order> all = orderRepository.findAll();
        Map<String, Long> counts = new LinkedHashMap<>();
        for (OrderStatus status : OrderStatus.values()) {
            counts.put(status.name(), 0L);
        }
        for (Order order : all) {
            counts.merge(order.getStatus().name(), 1L, Long::sum);
        }
        counts.put("TOTAL", (long) all.size());
        return counts;
    }
}
