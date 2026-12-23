package com.example.orderdesk.config;

import com.example.orderdesk.model.Order;
import com.example.orderdesk.model.OrderStatus;
import com.example.orderdesk.repository.OrderRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.time.Instant;

@Component
public class DataSeeder implements CommandLineRunner {

    private final OrderRepository orderRepository;

    public DataSeeder(OrderRepository orderRepository) {
        this.orderRepository = orderRepository;
    }

    @Override
    public void run(String... args) {
        if (orderRepository.count() > 0) {
            return;
        }

        String[] names = {
                "张伟", "李娜", "王芳", "刘洋", "陈静",
                "杨帆", "赵磊", "黄敏", "周杰", "吴倩",
                "徐强", "孙丽", "马超", "朱婷", "胡军",
                "郭静", "何平", "高翔", "林雪", "罗刚",
                "郑爽", "梁宇", "谢娜", "宋佳", "唐磊"
        };

        OrderStatus[] statuses = {
                OrderStatus.PENDING, OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.CANCELLED, OrderStatus.PAID,
                OrderStatus.PENDING, OrderStatus.SHIPPED, OrderStatus.PAID, OrderStatus.CANCELLED, OrderStatus.PAID,
                OrderStatus.PENDING, OrderStatus.SHIPPED, OrderStatus.PAID, OrderStatus.CANCELLED, OrderStatus.PAID,
                OrderStatus.SHIPPED, OrderStatus.PENDING, OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.CANCELLED,
                OrderStatus.PAID, OrderStatus.SHIPPED, OrderStatus.PENDING, OrderStatus.PAID, OrderStatus.SHIPPED
        };

        Instant base = Instant.parse("2026-12-01T09:00:00Z");
        for (int i = 0; i < 25; i++) {
            Order order = new Order();
            order.setOrderNo("ORD-" + (1001 + i));
            order.setCustomerName(names[i]);
            order.setStatus(statuses[i]);
            order.setAmount(BigDecimal.valueOf(59 + (i * 37) % 240).add(BigDecimal.valueOf(0.50)));
            order.setCreatedAt(base.plusSeconds(3600L * i));
            order.setVersion(1L);
            orderRepository.save(order);
        }
    }
}
