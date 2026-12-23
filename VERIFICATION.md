# 验证记录（Verification）

以下均为 2026-12-23 在本机实际执行的命令与原始输出（未删改）。

## 环境

```
$ java -version
openjdk version "17.0.21.1" 2026-11-17
OpenJDK Runtime Environment Temurin-17.0.21.1+2 (build 17.0.21.1+2)
OpenJDK 64-Bit Server VM Temurin-17.0.21.1+2 (build 17.0.21.1+2, mixed mode, sharing)

$ mvn -version
Apache Maven 3.9.16 (2bdd9fddda4b155ebf8000e807eb73fd829a51d5)
Maven home: C:\Users\USER~1.DES\AppData\Local\Temp\maven\apache-maven-3.9.16
Java version: 17.0.21.1, vendor: Eclipse Adoptium, runtime: C:\Users\USER~1.DES\AppData\Local\Temp\jdk17\jdk-17.0.21.1+2
Default locale: zh_CN, platform encoding: GBK
OS name: "windows 10", version: "10.0", arch: "amd64", family: "windows"

$ node --version
v26.15.0

$ npm --version
11.21.3

Chrome: 158.0.8127.108 (headless)
playwright-core: 1.66.1
```

## 1. 初始 workspace（含 3 个缺陷）— 预期失败

命令：

```
python verifier/verify.py --json-out result_buggy.json
```

输出（exit code 1）：

```
== building backend (mvn -DskipTests package)

  $ C:\Users\USER~1.DES\AppData\Local\Temp\maven\apache-maven-3.9.16\bin\mvn.CMD -B -q -DskipTests package

PASS  build: backend compiles

== starting backend: orderdesk-backend-1.0.0.jar on port 50614

== read-only checks

PASS  pagination: page 1 returns the first 10 orders (newest first)

PASS  pagination: page 2 returns the next 10 orders

PASS  pagination: page 3 returns the last 5 orders

FAIL  pagination: page beyond the last page returns 200 + empty items — CheckFailed: page beyond last must return 200 with empty items, got HTTP 500: {'error': 'INTERNAL_ERROR', 'message': 'IllegalArgumentException'}

FAIL  pagination: page=0 returns 400 — CheckFailed: page=0 must return 400, got HTTP 500: {'error': 'INTERNAL_ERROR', 'message': 'IndexOutOfBoundsException'}

FAIL  pagination: page=-2 returns 400 — CheckFailed: page=-2 must return 400, got HTTP 500: {'error': 'INTERNAL_ERROR', 'message': 'IndexOutOfBoundsException'}

FAIL  pagination: size bounds (0 / 101 -> 400, 100 -> 200) — CheckFailed: size=0 must return 400, got HTTP 500: {'error': 'INTERNAL_ERROR', 'message': 'ArithmeticException'}

PASS  pagination: default page=1 size=10

FAIL  filter: status=PAID returns only PAID orders with correct total — CheckFailed: total=25 expected 9

FAIL  filter: status=PAID paginates over the filtered set — CheckFailed: total=25 expected 9

FAIL  filter: status is case-insensitive (paid) — CheckFailed: lowercase status total=25 expected 9

FAIL  filter: unknown status returns 400 — CheckFailed: unknown status must return 400, got HTTP 200: {'items': [], 'page': 1, 'size': 10, 'total': 25, 'totalPages': 3}

FAIL  filter: filtered page beyond the last page returns 200 + empty items — CheckFailed: HTTP 500: {'error': 'INTERNAL_ERROR', 'message': 'IllegalArgumentException'}

FAIL  filter: SHIPPED / CANCELLED / PENDING return the right sets — CheckFailed: SHIPPED ids=[25, 22, 19, 16] expected [25, 22, 19, 16, 12, 7, 3]

PASS  regression: /api/orders/summary counts

PASS  regression: GET /api/orders/1

PASS  regression: GET /api/orders/999999 -> 404

== frontend build + E2E

  $ C:\Program Files\nodejs\npm.CMD run build

  $ C:\Program Files\nodejs\node.EXE C:\AI\Strata Project\chats\5f9227cd992b537455a5b5a3fadb539d\.qwen-work\clawhunt\s2_18770\verifier\frontend_checks.mjs

FAIL  frontend: page 1 shows 10 rows, newest first, 共 25 条, 第 1 / 3 页 — page-info text="第 1 / 2 页"

PASS  frontend: next page shows page 2 (ids 15..6)

FAIL  frontend: last page (page 3) is reachable and shows 5 rows — next-page is disabled on page 2 — page 3 is unreachable

PASS  frontend: next-page is disabled on the last page

FAIL  frontend: status filter PAID shows 9 rows and 共 9 条 — page.waitForFunction: Timeout 8000ms exceeded.

FAIL  frontend: switching back to 全部 restores 25 orders — expected 10 rows after reset, got 3



frontend: 2/6 checks passed



FAIL  frontend: page 1 shows 10 rows, newest first, 共 25 条, 第 1 / 3 页 — page-info text="第 1 / 2 页"

PASS  frontend: next page shows page 2 (ids 15..6)

FAIL  frontend: last page (page 3) is reachable and shows 5 rows — next-page is disabled on page 2 — page 3 is unreachable

PASS  frontend: next-page is disabled on the last page

FAIL  frontend: status filter PAID shows 9 rows and 共 9 条 — page.waitForFunction: Timeout 8000ms exceeded.

FAIL  frontend: switching back to 全部 restores 25 orders — expected 10 rows after reset, got 3



frontend: 2/6 checks passed

FAIL  frontend: Vue build + headless Chrome E2E — 条, 第 1 / 3 页 — page-info text="第 1 / 2 页"

PASS  frontend: next page shows page 2 (ids 15..6)

FAIL  frontend: last page (page 3) is reachable and shows 5 rows — next-page is disabled on page 2 — page 3 is unreachable

PASS  frontend: next-page is disabled on the last page

FAIL  frontend: status filter PAID shows 9 rows and 共 9 条 — page.waitForFunction: Timeout 8000ms exceeded.

FAIL  frontend: switching back to 全部 restores 25 orders — expected 10 rows after reset, got 3



frontend: 2/6 checks passed

== mutation checks

FAIL  locking: stale version update returns 409 and does not overwrite — CheckFailed: stale version update must be 409, got HTTP 200: {'id': 1, 'orderNo': 'ORD-1001', 'customerName': '张伟', 'status': 'PAID', 'amount': 59.5, 'createdAt': '2026-12-01T09:00:00Z', 'version': 3}

FAIL  locking: two concurrent updates with the same version -> one 200, one 409 — CheckFailed: two concurrent updates with the same version must give one 200 and one 409, got [200, 200]: {1: (200, {'id': 2, 'orderNo': 'ORD-1002', 'customerName': '李娜', 'status': 'SHIPPED', 'amount': 96.5, 'createdAt': '2026-12-01T10:00:00Z', 'version': 2}), 0: (200, {'id': 2, 'orderNo': 'ORD-1002', 'customerName': '李娜', 'status': 'PAID', 'amount': 96.5, 'createdAt': '2026-12-01T10:00:00Z', 'version': 2})}

PASS  locking: missing version -> 400

PASS  locking: update unknown order -> 404

PASS  regression: create order -> 201 and readable



== 11/24 checks passed
```

## 2. 套用参考解 — 预期全部通过

命令：

```
python verifier/apply_solution.py --out ../solution_workspace
python verifier/verify.py --workspace ../solution_workspace --json-out result_solved.json
```

输出（exit code 0）：

```
== building backend (mvn -DskipTests package)

  $ C:\Users\USER~1.DES\AppData\Local\Temp\maven\apache-maven-3.9.16\bin\mvn.CMD -B -q -DskipTests package

PASS  build: backend compiles

== starting backend: orderdesk-backend-1.0.0.jar on port 50536

== read-only checks

PASS  pagination: page 1 returns the first 10 orders (newest first)

PASS  pagination: page 2 returns the next 10 orders

PASS  pagination: page 3 returns the last 5 orders

PASS  pagination: page beyond the last page returns 200 + empty items

PASS  pagination: page=0 returns 400

PASS  pagination: page=-2 returns 400

PASS  pagination: size bounds (0 / 101 -> 400, 100 -> 200)

PASS  pagination: default page=1 size=10

PASS  filter: status=PAID returns only PAID orders with correct total

PASS  filter: status=PAID paginates over the filtered set

PASS  filter: status is case-insensitive (paid)

PASS  filter: unknown status returns 400

PASS  filter: filtered page beyond the last page returns 200 + empty items

PASS  filter: SHIPPED / CANCELLED / PENDING return the right sets

PASS  regression: /api/orders/summary counts

PASS  regression: GET /api/orders/1

PASS  regression: GET /api/orders/999999 -> 404

== frontend build + E2E

  $ C:\Program Files\nodejs\npm.CMD ci

  $ C:\Program Files\nodejs\npm.CMD run build

  $ C:\Program Files\nodejs\node.EXE C:\AI\Strata Project\chats\5f9227cd992b537455a5b5a3fadb539d\.qwen-work\clawhunt\s2_18770\verifier\frontend_checks.mjs

PASS  frontend: page 1 shows 10 rows, newest first, 共 25 条, 第 1 / 3 页

PASS  frontend: next page shows page 2 (ids 15..6)

PASS  frontend: last page (page 3) is reachable and shows 5 rows

PASS  frontend: next-page is disabled on the last page

PASS  frontend: status filter PAID shows 9 rows and 共 9 条

PASS  frontend: switching back to 全部 restores 25 orders



frontend: 6/6 checks passed

PASS  frontend: Vue build + headless Chrome E2E

== mutation checks

PASS  locking: stale version update returns 409 and does not overwrite

PASS  locking: two concurrent updates with the same version -> one 200, one 409

PASS  locking: missing version -> 400

PASS  locking: update unknown order -> 404

PASS  regression: create order -> 201 and readable



== 24/24 checks passed
```

## 3. 结论

| 状态 | 通过项 | 退出码 |
| --- | --- | --- |
| 初始 workspace（含缺陷） | 11 / 24 | 1 |
| 参考解 | 24 / 24 | 0 |

- 初始 workspace 的失败项与 `TASK.md` 中 3 个缺陷一一对应：分页越界（越界页 500、page=0 500、size 边界 500、前端总页数 floor 导致第 3 页不可达）、状态筛选失效（total 仍为 25、跨页缺失、非法状态不报 400）、并发更新丢失（过期 version 仍 200、并发两个都 200）。
- 参考解下 24 项检查全部通过，包括 6 项无头 Chrome 前端 E2E 与 5 项并发/回归检查。
