# 实现说明

## 请求与结果

后端模型定义在 [`analyses/schemas.py`](../src/kosmifolio/analyses/schemas.py)，前端对应类型位于 [`frontend/src/api/analyses.ts`](../frontend/src/api/analyses.ts)。基金代码使用字符串保存，以保留前导零和输入顺序。

| 接口 | 行为 |
| --- | --- |
| `GET /api/health` | 返回应用状态和模型是否已配置。 |
| `GET /api/examples/comparison` | 返回一份即时计算的示例预览。 |
| `POST /api/analyses` | 按基金、区间、数据模式和可选截止日计算并保存结果。 |
| `POST /api/analyses/chat` | 根据已有记录或前端传入的分析条件解释追问，返回新结果。 |
| `GET /api/analyses` | 返回最近 20 条分析的摘要。 |
| `GET /api/analyses/{analysis_id}` | 从数据库读取指定分析的完整快照。 |

请求或分析条件无效时返回 `422`，找不到已保存的分析时返回 `404`，数据源或模型不可用且无法完成请求时返回 `502`。见 [分析路由](../src/kosmifolio/api/analyses.py) 与 [应用入口](../src/kosmifolio/main.py)。

## 净值来源与缓存

[`funds/provider.py`](../src/kosmifolio/funds/provider.py) 使用 uv 安装的 `efinance` 获取天天基金的历史单位净值，转换为按日期索引的净值序列。合成示例走同一个计算入口。

[`funds/service.py`](../src/kosmifolio/funds/service.py) 优先使用六小时内的本地缓存。缓存过期后尝试重新获取。若上游取数失败且有旧缓存，使用旧值并标记数据过期。没有缓存时，将数据源错误交给 API 返回。

## 比较口径

[`funds/metrics.py`](../src/kosmifolio/funds/metrics.py) 过滤无效或非正的净值，在申请区间内取各基金共有日期，至少需要两个有效观测日。未传入截止日时，以最新共同净值日为截止日。第一个和最后一个纳入计算的日期构成实际覆盖区间。

| 输出 | 计算方式 |
| --- | --- |
| 单位净值变化曲线 | 各日单位净值除以共同起始日的单位净值，减 1 后乘 100。起始点为 0%，当前口径未计入现金分红。 |
| 区间变化 | 共同区间末日的曲线值。 |
| 最大回撤 | 逐日将单位净值除以截至当日的峰值，减 1 后乘 100，取区间内最小值。结果为零或负百分比。 |
| 期末单位净值 | 共同区间最后一日的原始单位净值。 |

## Agent 追问

1. 前端发送用户消息和当前分析条件，有快照时同时发送分析 ID。后端优先从该 ID 对应的快照读取原条件。
2. [本地规则](../src/kosmifolio/agent/rules.py) 优先解析区间与基金序号。规则无法识别时，若同时配置模型名和 API 密钥，[LangGraph 工作流](../src/kosmifolio/agent/graph.py) 会让模型提取同一组结构化修改。
3. 工作流校验序号和保留的基金数量，继承原来的数据模式与截止日，再调用和表单共用的 [分析服务](../src/kosmifolio/analyses/service.py) 计算结果。

## 快照与验证

分析成功后，[数据库仓库](../src/kosmifolio/db/repositories.py) 保存完整的分析结果，包括条件、曲线、指标与来源。重开分析时直接读取当时的快照。从已有记录追问产生的新快照通过 `parent_id` 指向原记录。数据库表结构见 [ORM 模型](../src/kosmifolio/db/models.py) 和 [Alembic 迁移](../migrations/)。

[`tests/test_comparison.py`](../tests/test_comparison.py) 用固定净值与临时 SQLite 数据库验证共同日期、最大回撤、快照读取和对话重算，也检查无效输入或取数失败时的接口行为。运行命令见 [README.md](../README.md#验证)。
