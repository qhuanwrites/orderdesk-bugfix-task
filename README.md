# OrderDesk — Vue 3 + Spring Boot 3 订单管理台「缺陷修复」任务包

本仓库是 ClawHunt problem **18770** 的完整交付物：一道可直接运行的「Vue 3 + Spring Boot 3 · 缺陷修复」工程题。

| 目录 | 内容 |
| --- | --- |
| [`TASK.md`](TASK.md) | 任务说明：背景、API 契约、3 个缺陷、验收标准 |
| [`workspace/`](workspace/) | 初始 workspace（含 3 个缺陷，可直接运行） |
| [`solution/`](solution/) | 参考解（修复后的文件 + `FIXES.md` + `patch.diff`） |
| [`verifier/`](verifier/) | 验收脚本（黑盒 HTTP 检查 + 无头 Chrome 前端 E2E） |
| [`SOURCE_AND_LICENSE.md`](SOURCE_AND_LICENSE.md) | 来源与授权说明 |

## 一分钟跑通

```bash
# 1) 初始 workspace：应失败（24 项检查通过 11 项）
python verifier/verify.py

# 2) 套用参考解后：应全部通过（24/24）
python verifier/apply_solution.py --out ../solution_workspace
python verifier/verify.py --workspace ../solution_workspace
```

环境要求：JDK 17+、Maven 3.9+、Node.js 18+（含 npm）、Google Chrome（或 `CHROME_PATH` 指向 chrome.exe）。
`verifier/` 首次运行会自动 `npm install` 安装 `playwright-core`。

## 交付清单

- 任务说明：`TASK.md`
- 初始 workspace：`workspace/`（`backend/` Spring Boot 3.3.5 + Java 17；`frontend/` Vue 3.5 + Vite 6）
- 参考解：`solution/`（6 个文件 + `FIXES.md` + `patch.diff`）
- verifier：`verifier/verify.py`（24 项检查 = 1 构建 + 17 只读接口检查 + 1 前端 E2E（内含 6 个子检查）+ 5 并发/回归检查）+ `verifier/DESIGN_REVIEW.md`（设计复核）
- 验证记录：`VERIFICATION.md`（真实命令与原始输出）
- 来源与授权：`SOURCE_AND_LICENSE.md`
