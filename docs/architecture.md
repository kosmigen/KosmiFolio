# 项目结构

KosmiFolio 的界面由 Vue 3、TypeScript 和 CoreUI 组成，使用 ECharts 展示净值曲线。FastAPI 提供分析接口，LangGraph 组织追问流程，SQLAlchemy 和 Alembic 管理 SQLite 中的净值缓存和分析快照。

## 仓库目录

| 位置 | 职责 |
| --- | --- |
| [`frontend/src/views/`](../frontend/src/views/) | 基金对比页与分析记录页。 |
| [`frontend/src/components/`](../frontend/src/components/) | 页头、侧栏、分析表单、净值曲线和追问面板。 |
| [`frontend/src/layouts/`](../frontend/src/layouts/) · [`styles/coreui.scss`](../frontend/src/styles/coreui.scss) | CoreUI 页面外壳与全局主题。模板许可在 [`frontend/public/licenses/`](../frontend/public/licenses/) 中。 |
| [`frontend/src/router.ts`](../frontend/src/router.ts) · [`api/analyses.ts`](../frontend/src/api/analyses.ts) | 页面路由、分析请求封装和响应类型。 |
| [`src/kosmifolio/main.py`](../src/kosmifolio/main.py) · [`config.py`](../src/kosmifolio/config.py) | FastAPI 入口、服务组装、错误映射和环境配置。 |
| [`src/kosmifolio/api/`](../src/kosmifolio/api/) · [`analyses/`](../src/kosmifolio/analyses/) | HTTP 路由、分析请求与结果模型、分析执行和历史读取。 |
| [`src/kosmifolio/agent/`](../src/kosmifolio/agent/) | 识别追问、校验条件修改并触发重新分析。 |
| [`src/kosmifolio/funds/`](../src/kosmifolio/funds/) | 从 efinance 或示例获取单位净值，管理缓存策略并计算指标。 |
| [`src/kosmifolio/db/`](../src/kosmifolio/db/) · [`migrations/`](../migrations/) | 数据库连接、缓存与快照的读写、Alembic 迁移。 |
| [`tests/`](../tests/) | 指标计算与 API 工作流测试。 |

## 页面与服务如何连接

```mermaid
flowchart TD
    Form["基金对比表单"] --> API["分析 API"]
    Chat["对话追问"] --> API
    History["分析记录"] --> API
    API -->|"表单提交"| Analysis["分析服务"]
    API -->|"解释追问"| Agent["Agent"]
    Agent -->|"修改条件"| Analysis
    API -->|"读取历史"| Analysis
    Analysis -->|"获取净值和计算指标"| Funds["基金服务"]
    Analysis -->|"读写分析快照"| DB["SQLite"]
    Funds -->|"读取实时净值"| Source["efinance"]
    Funds -->|"读写净值缓存"| DB
```

本地开发时，Vite 将页面的 `/api` 请求代理给 FastAPI。Docker 构建时先生成前端静态文件，再由 FastAPI 同时提供页面与接口。数据库迁移在容器启动时执行。启动命令和环境配置见 [README.md](../README.md)。
