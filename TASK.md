# 任务：订单管理台「缺陷修复」（Vue 3 + Spring Boot 3）

## 背景

`orderdesk` 是一个内部订单管理台：

- **后端** `backend/`：Spring Boot 3.3.5 + Java 17 + Spring Data JPA + H2（内存库，启动时自动写入 25 条示例订单）。
- **前端** `frontend/`：Vue 3.5 + Vite 6，单页「订单列表」：状态筛选、分页、行内状态流转。

系统上线后收到 3 类缺陷反馈。请定位并修复它们，同时保证既有功能不回归。

## 运行方式

```bash
# 后端（默认 8080 端口）
cd workspace/backend
mvn spring-boot:run
# 或：mvn -DskipTests package && java -jar target/orderdesk-backend-1.0.0.jar

# 前端（默认 5173 端口，/api 代理到 http://localhost:8080）
cd workspace/frontend
npm install
npm run dev
```

验收脚本：`python verifier/verify.py --workspace <workspace 目录>`（详见 `verifier/README.md`）。

## 数据模型

订单 `Order`：`id`、`orderNo`、`customerName`、`status`（`PENDING | PAID | SHIPPED | CANCELLED`）、`amount`、`createdAt`、`version`。

启动时写入 25 条示例订单（id 1..25，`createdAt` 依次递增，id 25 最新）：

| 状态 | 数量 | id（按 createdAt 倒序） |
| --- | --- | --- |
| PENDING | 5 | 23, 17, 11, 6, 1 |
| PAID | 9 | 24, 21, 18, 15, 13, 10, 8, 5, 2 |
| SHIPPED | 7 | 25, 22, 19, 16, 12, 7, 3 |
| CANCELLED | 4 | 20, 14, 9, 4 |

## API 契约（必须保持）

### `GET /api/orders`

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `page` | 1 | 页码，**从 1 开始** |
| `size` | 10 | 每页条数，取值 1..100 |
| `status` | 无 | 可选，`PENDING / PAID / SHIPPED / CANCELLED`，**不区分大小写** |

响应 `200`：

```json
{ "items": [ /* OrderResponse */ ], "page": 1, "size": 10, "total": 25, "totalPages": 3 }
```

- 排序：`createdAt` 倒序，`createdAt` 相同则 `id` 倒序。
- `page` 超出总页数：返回 `200`，`items: []`，`total` 与 `totalPages` 仍为真实值（不得报错）。
- `page < 1`、`size < 1`、`size > 100`：返回 `400`。
- `status` 非法值：返回 `400`。
- 带 `status` 时：`total`、`totalPages` 必须基于**筛选后的集合**计算，分页也在筛选后的集合上进行。

### `GET /api/orders/{id}`

`200` 返回 `OrderResponse`；不存在返回 `404`。

### `POST /api/orders`

请求体 `{ "customerName": "…", "amount": 12.34 }` → `201` 返回新建订单（`status: PENDING`，`version: 1`）。

### `PUT /api/orders/{id}/status`

请求体 `{ "status": "SHIPPED", "version": 3 }`。

- `version` 与当前订单的 `version` 一致：`200`，订单状态更新，`version` 加 1。
- `version` 不一致（过期）：`409`，响应体 `{ "error": "VERSION_CONFLICT", "currentVersion": <当前版本> }`，订单不得被修改。
- 缺少 `status` 或 `version`：`400`。订单不存在：`404`。
- 并发：两个请求携带同一个 `version` 同时更新同一订单，只能有一个成功（`200`），另一个必须 `409`。

### `GET /api/orders/summary`

返回 `{ "PENDING": n, "PAID": n, "SHIPPED": n, "CANCELLED": n, "TOTAL": n }`。

### `OrderResponse`

```json
{ "id": 1, "orderNo": "ORD-1001", "customerName": "张伟", "status": "PENDING",
  "amount": 59.50, "createdAt": "2026-12-01T09:00:00Z", "version": 1 }
```

## 需要修复的 3 个缺陷

### 缺陷 1 · 分页越界

- 复现：`GET /api/orders?page=4&size=10` → `500`（`IllegalArgumentException`）；`GET /api/orders?page=0&size=10` → `500`（`IndexOutOfBoundsException`）。
- 前端：总页数用 `Math.floor(total / size)` 计算，25 条 / 每页 10 条时显示「第 1 / 2 页」，第 3 页的 5 条订单永远翻不到。
- 期望：见「API 契约」；前端总页数应为 `ceil(total / size)`（至少 1），最后一页「下一页」禁用。

### 缺陷 2 · 状态筛选失效

- 复现：`GET /api/orders?page=1&size=10&status=PAID` → `total` 仍是 25，`items` 只有当前页里碰巧是 PAID 的几条。
- 期望：筛选在分页之前生效，`total` / `totalPages` 为筛选后的值；状态大小写不敏感；非法状态返回 400。

### 缺陷 3 · 并发更新丢失

- 复现：读取订单（`version=1`）；两个请求都用 `version=1` 调 `PUT /api/orders/1/status` → 都返回 `200`，后写覆盖先写。
- 期望：只有 `version` 与当前值一致才允许更新（`version` 加 1）；不一致返回 `409` 并带 `currentVersion`；两个并发请求只有一个成功。

## 约束

- 不得修改 `data-testid` 属性（验收脚本的定位点）：`status-filter`、`total-count`、`order-row`（带 `data-order-id`）、`next-page`、`prev-page`、`page-info`、`page-N`、`advance-status`、`error-message`。
- 不得改变上述 API 的路径、参数名与响应字段。
- 保持既有功能：列表默认分页、单条查询、创建订单、汇总、404 处理。
- 允许任意正确实现（Spring Data `Pageable`、`Specification`、`@Version` 乐观锁、条件 UPDATE 等均可）。

## 验收标准

> verifier 的设计复核（复核清单、覆盖矩阵、复核发现）见 `verifier/DESIGN_REVIEW.md`。

`python verifier/verify.py --workspace <workspace 目录>` 全部通过（24/24 = 1 构建 + 17 只读接口 + 1 前端 E2E（内含 6 个子检查）+ 5 并发/回归）：

1. 后端构建通过，启动后 25 条种子数据可读；
2. 17 项只读接口检查：分页 1/2/3 页、越界页、`page=0`、`size` 边界、默认值、状态筛选（含分页、大小写、非法值、越界）、`summary`、单条查询、404；
3. 6 项前端 E2E（无头 Chrome）：首页 10 行、翻到第 2 页、翻到第 3 页（5 行）、末页禁用「下一页」、状态筛选 PAID 显示 9 条、切回「全部」恢复 25 条；
4. 5 项并发/回归检查：过期 version 返回 409 且不覆盖、两个并发同 version 只有一个 200、缺 version 400、未知订单 404、创建订单 201 且可读。
