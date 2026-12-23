package com.example.orderdesk.repository;

import com.example.orderdesk.model.Order;
import org.springframework.data.jpa.repository.JpaRepository;

public interface OrderRepository extends JpaRepository<Order, Long> {
}
