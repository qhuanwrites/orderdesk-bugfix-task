# 参考解（FIXES）

共修改 6 个文件（见 `patch.diff`）：

| 文件 | 变更 |
| --- | --- |
| `backend/.../service/OrderService.java` | 用 Spring Data `Pageable` 重写分页；筛选下推到查询；条件更新实现乐观锁 |
| `backend/.../repository/OrderRepository.java` | 新增 `findByStatus(...)` 与 `compareAndSetStatus(...)` |
| `backend/.../service/BadRequestException.java` | 新增：400 业务异常 |
| `backend/.../service/VersionConflictException.java` | 新增：409 版本冲突异常（带 `currentVersion`） |
| `backend/.../web/ApiExceptionHandler.java` | 新增 400 / 409 处理 |
| `frontend/src/views/OrderList.vue` | 总页数改为 `Math.max(1, Math.ceil(total / size))` |

## 缺陷 1 · 分页越界

**根因**：`OrderService.list` 手写 `all.subList((page - 1) * size, min(from + size, all.size()))`：
`page` 超出总页数时 `from > all.size()`，`page < 1` 时 `from < 0`，都抛 `IndexOutOfBoundsException` → 500；
`size <= 0` 时 `(all.size() + size - 1) / size` 抛 `ArithmeticException` → 500。

**修复**：

```java
if (page < 1) throw new BadRequestException("page must be >= 1");
if (size < 1 || size > MAX_PAGE_SIZE) throw new BadRequestException("size must be between 1 and 100");
Pageable pageable = PageRequest.of(page - 1, size, sort);   // 1-based -> 0-based
Page<Order> result = ...;
return new PageResponse<>(items, page, size, result.getTotalElements(), result.getTotalPages());
```

Spring Data 的 `Page` 对越界页返回空 `content`，`totalElements` / `totalPages` 仍正确。

**前端**：`totalPages` 原为 `Math.floor(total / size)`（25/10 → 2，第 3 页永远翻不到），改为
`Math.max(1, Math.ceil(total / size))`。

## 缺陷 2 · 状态筛选失效

**根因**：`list()` 先分页、再对**当前页**的 `items` 做 `equalsIgnoreCase` 过滤：
`total` 仍是全量 25，跨页的 PAID 订单永远看不到，非法状态也不报错。

**修复**：把筛选下推到查询：

```java
OrderStatus filter = parseStatus(status);   // null / 400
Page<Order> result = filter == null
        ? orderRepository.findAll(pageable)
        : orderRepository.findByStatus(filter, pageable);
```

`parseStatus` 做 `trim().toUpperCase(Locale.ROOT)` 后 `valueOf`，非法值抛 `BadRequestException` → 400。

## 缺陷 3 · 并发更新丢失

**根因**：`updateStatus` 先 `findById` 再 `setStatus` + `setVersion(version + 1)` 后 `save`，完全忽略请求里的 `version`：
过期版本也能写成功，两个并发请求都返回 200，后写覆盖先写。

**修复**：原子条件更新（compare-and-set）：

```java
@Modifying(clearAutomatically = true, flushAutomatically = true)
@Query("update Order o set o.status = :status, o.version = o.version + 1 where o.id = :id and o.version = :version")
int compareAndSetStatus(@Param("id") Long id, @Param("status") OrderStatus status, @Param("version") Long version);
```

```java
int updated = orderRepository.compareAndSetStatus(id, status, version);
if (updated == 0) {
    Order current = orderRepository.findById(id).orElseThrow(() -> new OrderNotFoundException(id));
    throw new VersionConflictException(current.getVersion());   // -> 409 {error: VERSION_CONFLICT, currentVersion}
}
```

数据库行锁保证两个并发请求只有一个 `UPDATE` 命中 `version = ?`，另一个返回 0 行 → 409。

> 其它正确实现同样可通过验收：`@Version` 乐观锁（捕获 `OptimisticLockException` → 409）、
> `SELECT ... FOR UPDATE` + 版本比较等。验收脚本是黑盒 HTTP 检查，不依赖实现细节。
