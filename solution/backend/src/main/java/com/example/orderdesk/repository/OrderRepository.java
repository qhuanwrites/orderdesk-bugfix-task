package com.example.orderdesk.repository;

import com.example.orderdesk.model.Order;
import com.example.orderdesk.model.OrderStatus;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface OrderRepository extends JpaRepository<Order, Long> {

    Page<Order> findByStatus(OrderStatus status, Pageable pageable);

    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("update Order o set o.status = :status, o.version = o.version + 1 where o.id = :id and o.version = :version")
    int compareAndSetStatus(@Param("id") Long id,
                            @Param("status") OrderStatus status,
                            @Param("version") Long version);
}
