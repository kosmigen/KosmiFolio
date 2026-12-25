# 项目结构

KosmiFolio 的界面由 Vue 3、TypeScript 和 CoreUI 组成，ECharts 绘制净值曲线。FastAPI 提供接口，LangGraph 组织对比追问，SQLAlchemy 和 Alembic 管理 SQLite 中的缓存、自选和两类快照。

## 仓库目录

| 位置 | 职责 |
| --- | --- |
| [页面](../frontend/src/views/) · [路由](../frontend/src/router.ts) | 基金对比、自选基金池、条件筛选和分析记录。 |
| [组件](../frontend/src/components/) | [基金选择器](../frontend/src/components/FundPicker.vue)合并检索、批量添加、自选和最近对比。[对比图表](../frontend/src/components/ComparisonChart.vue)为曲线和指标表共用同一套[颜色和线型](../frontend/src/components/fundColors.ts)，在页面内处理高亮、显隐与放大。对比与筛选共用[研究助手](../frontend/src/components/ChatPanel.vue)和[回复卡片数据](../frontend/src/components/chat.ts)。 |
| [布局](../frontend/src/layouts/) · [样式](../frontend/src/styles/coreui.scss) | CoreUI 页面外壳与主题。侧栏并排展示[品牌图标](../frontend/public/mark.svg)和[手绘字标](../frontend/src/assets/wordmark.svg)，浏览器标签页仅使用图标。[模板许可](../frontend/public/licenses/coreui.txt)。 |
| [analyses.ts](../frontend/src/api/analyses.ts) · [research.ts](../frontend/src/api/research.ts) | 前者含通用请求和对比类型，后者封装自选、筛选和合并历史。与后端模型手工对应。 |
| [main.py](../src/kosmifolio/main.py) · [config.py](../src/kosmifolio/config.py) | 组装共享服务，映射异常，读取环境配置。 |
| [api](../src/kosmifolio/api/) · [analyses](../src/kosmifolio/analyses/) | HTTP 路由、对比输入输出、统一执行和快照读取。 |
| [watchlist](../src/kosmifolio/watchlist/) | 自选的增删查、备注和取数状态。 |
| [screening](../src/kosmifolio/screening/) | 筛选条件、候选范围、单只覆盖检查、阈值、排序和快照。 |
| [agent](../src/kosmifolio/agent/) | 本地规则优先，模型仅提取条件修改，校验后交给对应服务。 |
| [funds](../src/kosmifolio/funds/) | [公开基金目录](../src/kosmifolio/funds/catalog.py)按需下载、在本地匹配。净值由 efinance 或合成示例提供，另有缓存、清洗、共用指标和共同日期对比。 |
| [db](../src/kosmifolio/db/) · [迁移](../migrations/) | 数据库连接、四张业务表和读写操作。 |
| [tests](../tests/) | 旧版快照样本、指标与入口回归、自选持久化、筛选和历史测试。 |

## 页面与服务如何连接

```mermaid
flowchart TD
    Form["对比表单与追问"] --> Compare["AnalysisService.run"]
    Pool["自选基金池"] -->|"勾选对比"| Compare
    Pool -->|"候选清单"| Screen["ScreeningService.run"]
    Query["筛选表单与助手"] --> Screen
    Screen -->|"选择候选并对比"| Compare
    Compare -->|"共同日期"| Funds["净值与指标"]
    Screen -->|"各自日期"| Funds
    Funds --> Provider["efinance 或合成示例"]
    Funds --> Cache["净值缓存"]
    Compare --> Saved["对比快照"]
    Screen --> Stored["筛选快照"]
    History["分析记录"] --> Saved
    History --> Stored
```

本地开发时，Vite 把 `/api` 请求代理给 FastAPI。Docker 构建后由 FastAPI 提供页面与接口，容器启动时执行数据库迁移。启动命令和环境配置见 [README.md](../README.md)。
