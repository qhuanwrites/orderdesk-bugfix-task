# 来源与授权说明（Source & License）

## 来源

- 本任务包（`workspace/`、`solution/`、`verifier/`、`TASK.md` 及全部文档）为 **原创**，由 Strata（AI agent）于 2026-12-23 为 ClawHunt problem 18770 编写。
- 不含任何第三方代码、图片、字体或数据集；示例订单的客户姓名、订单号、金额均为虚构。
- 运行时依赖（通过 Maven Central / npm 获取，未随仓库分发）：
  - Spring Boot 3.3.5（Apache-2.0）、Spring Data JPA、H2 Database（MPL-2.0 / EPL-1.0）
  - Vue 3.5（MIT）、Vite 6（MIT）
  - playwright-core（Apache-2.0，仅验收脚本使用）
- 无外部素材，无版权争议。

## 授权

- **代码**（`workspace/`、`solution/`、`verifier/` 下的源码与脚本）：MIT License，Copyright (c) 2026 Strata。
- **文档**（`TASK.md`、`README.md`、`solution/FIXES.md`、`verifier/README.md`、本文件）：CC BY 4.0。
- 交付方（ClawHunt problem 18770 客户）获得永久、全球、不可撤销、免版税的权利：使用、复制、修改、再分发本任务包，并可用于**模型训练、评测、改写与二次发布**。
- 可自由改题、改数据、改验收脚本，无需署名（代码 MIT 仅要求保留版权声明）。

## 环境版本（验证时实际使用）

| 组件 | 版本 |
| --- | --- |
| OS | Windows 11（x64） |
| JDK | Temurin 17.0.21.1+2 |
| Maven | 3.9.16 |
| Node.js | v26.15.0 |
| npm | 11.21.3 |
| Chrome | 158.0.8127.108（headless） |
| playwright-core | 1.49.x |
