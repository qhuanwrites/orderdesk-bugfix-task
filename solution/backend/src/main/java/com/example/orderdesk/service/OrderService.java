package com.example.orderdesk.service;

import com.example.orderdesk.model.Order;
import com.example.orderdesk.model.OrderStatus;
import com.example.orderdesk.repository.OrderRepository;
import com.example.orderdesk.web.dto.CreateOrderRequest;
import com.example.orderdesk.web.dto.OrderResponse;
import com.example.orderdesk.web.dto.PageResponse;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

@Service
public class OrderService {

    private static final int MAX_PAGE_SIZE = 100;

    private final OrderRepository orderRepository;
    private final AtomicLong sequence = new AtomicLong(1025);

    public OrderService(OrderRepository orderRepository) {
        this.orderRepository = orderRepository;
    }

    @Transactional(readOnly = true)
    public PageResponse<OrderResponse> list(int page, int size, String status) {
        if (page < 1) {
            throw new BadRequestException("page must be >= 1");
        }
        if (size < 1 || size > MAX_PAGE_SIZE) {
            throw new BadRequestException("size must be between 1 and " + MAX_PAGE_SIZE);
        }

        OrderStatus filter = parseStatus(status);
        Sort sort = Sort.by(Sort.Order.desc("createdAt"), Sort.Order.desc("id"));
        Pageable pageable = PageRequest.of(page - 1, size, sort);

        Page<Order> result = filter == null
                ? orderRepository.findAll(pageable)
                : orderRepository.findByStatus(filter, pageable);

        List<OrderResponse> items = result.getContent().stream().map(OrderResponse::from).toList();
        return new PageResponse<>(items, page, size, result.getTotalElements(), result.getTotalPages());
    }

    private OrderStatus parseStatus(String status) {
        if (status == null || status.isBlank()) {
            return null;
        }
        try {
            return OrderStatus.valueOf(status.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException ex) {
            throw new BadRequestException("Unknown status: " + status);
        }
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
        int updated = orderRepository.compareAndSetStatus(id, status, version);
        if (updated == 0) {
            Order current = orderRepository.findById(id)
                    .orElseThrow(() -> new OrderNotFoundException(id));
            throw new VersionConflictException(current.getVersion());
        }
        return OrderResponse.from(orderRepository.findById(id)
                .orElseThrow(() -> new OrderNotFoundException(id)));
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
