# OrderDesk workspace（初始状态，含 3 个缺陷）

```
workspace/
├── backend/    Spring Boot 3.3.5 + Java 17 + Spring Data JPA + H2（内存）
└── frontend/   Vue 3.5 + Vite 6
```

## 启动

```bash
# 后端：http://localhost:8080
cd backend
mvn spring-boot:run

# 前端：http://localhost:5173（/api 代理到 http://localhost:8080）
cd frontend
npm install
npm run dev
```

后端启动时会自动写入 25 条示例订单（见 `TASK.md`「数据模型」）。

## 目录

```
backend/src/main/java/com/example/orderdesk/
├── OrderDeskApplication.java
├── config/DataSeeder.java          # 25 条种子数据
├── model/Order.java, OrderStatus.java
├── repository/OrderRepository.java
├── service/OrderService.java       # 缺陷 1 / 2 / 3 所在
└── web/OrderController.java, ApiExceptionHandler.java, dto/…
frontend/src/
├── api.js
└── views/OrderList.vue             # 缺陷 1（前端总页数）所在
```

缺陷描述与验收标准见根目录 `TASK.md`；验收脚本见 `verifier/`。
