# Verifier — 验收脚本

`verify.py` 是黑盒验收脚本：构建并启动后端 → 跑只读 HTTP 检查 → 构建前端并用无头 Chrome 跑 E2E → 跑并发/回归检查。

## 用法

```bash
python verify.py                          # 验收 ../workspace（初始 workspace，预期失败）
python verify.py --workspace ../solution_workspace   # 验收套用参考解后的 workspace（预期 24/24）
python verify.py --skip-frontend          # 只跑后端检查
python verify.py --json-out result.json   # 把结果写成 JSON
```

退出码：`0` = 全部通过；`1` = 有失败。

## 环境要求

- JDK 17+、Maven 3.9+（`java`、`mvn` 在 PATH 中，或设置 `JAVA_HOME`）
- Node.js 18+、npm
- Google Chrome（默认 `C:\Program Files\Google\Chrome\Application\chrome.exe`，可用 `CHROME_PATH` 覆盖）
- 首次运行会在 `verifier/` 下 `npm install` 安装 `playwright-core`

## 检查清单（24 项）

**只读接口检查（17 项，种子数据 25 条）**

1. 第 1 页返回最新 10 条（id 25..16），`total=25`，`totalPages=3`
2. 第 2 页返回 id 15..6
3. 第 3 页返回 id 5..1（5 条）
4. 越界页 `page=4` → 200、`items: []`、`total=25`、`totalPages=3`
5. `page=0` → 400
6. `page=-2` → 400
7. `size` 边界：0 → 400，101 → 400，100 → 200
8. 默认 `page=1&size=10`
9. `status=PAID` → `total=9`，id 24,21,18,15,13,10,8,5,2
10. `status=PAID&size=5` 分页：第 1 页 5 条、第 2 页 4 条，`totalPages=2`
11. `status=paid`（小写）同样生效
12. 非法状态 → 400
13. `status=PAID&page=5` → 200、`items: []`、`total=9`
14. SHIPPED / CANCELLED / PENDING 三个状态集合正确
15. `/api/orders/summary` 计数正确
16. `GET /api/orders/1` 正确
17. `GET /api/orders/999999` → 404

**前端 E2E（6 项，无头 Chrome）**

1. 首页 10 行、首行 id=25、「共 25 条」、「第 1 / 3 页」
2. 点「下一页」→ 第 2 页（id 15..6）
3. 再点「下一页」→ 第 3 页（5 行，id 5..1）
4. 末页「下一页」禁用
5. 状态筛选 PAID → 9 行、「共 9 条」、「第 1 / 1 页」
6. 切回「全部」→ 恢复 25 条

**并发 / 回归（5 项）**

1. 过期 version 更新 → 409，带 `currentVersion`，订单未被覆盖
2. 两个并发请求同 version → 恰好一个 200、一个 409，最终 version+1 且状态为胜者
3. 缺少 version → 400
4. 更新不存在的订单 → 404
5. 创建订单 → 201，可读回，`summary.TOTAL` 加 1

## 设计复核

完整的复核清单、覆盖矩阵与复核发现见 [`DESIGN_REVIEW.md`](DESIGN_REVIEW.md)。

## 设计说明

- **黑盒**：只通过 HTTP 与页面交互，不检查源码，任何正确实现都能通过。
- **防规避**：断言 `total` / `totalPages` / 精确 id 顺序 / 并发结果，硬编码或只改单页无法通过。
- **可重复**：每次运行使用随机空闲端口；后端 H2 内存库每次重建种子数据。
- **顺序**：只读检查 → 前端 E2E → 变更类检查（保证 E2E 看到的是 25 条种子数据）。
