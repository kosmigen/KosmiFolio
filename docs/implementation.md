# 实现说明

## 请求与结果

[对比模型](../src/kosmifolio/analyses/schemas.py)与[前端类型](../frontend/src/api/analyses.ts)手工对应。[自选模型](../src/kosmifolio/watchlist/schemas.py)和[筛选模型](../src/kosmifolio/screening/schemas.py)对应 [research.ts](../frontend/src/api/research.ts)。六位基金代码用字符串传递，保留前导零和勾选顺序。

| 接口 | 行为 |
| --- | --- |
| `GET /api/health` | 返回应用状态及模型配置是否齐全。 |
| `GET /api/funds/search?q=…` | 按名称、拼音首字母、代码前缀查找公开基金，最多返回 20 组代码和名称。 |
| `GET /api/funds/recent` | 读取最近 20 次对比中的公开基金，按最近使用顺序去重，排除示例和保留代码。 |
| `GET /api/examples/comparison` | 返回两只示例基金的对比预览，不保存。 |
| `POST /api/analyses` | 按 `fund_codes`、`period`、`mode` 和可选 `as_of` 对比并保存。至少选一只，数量无上限。代码须为六位、互不重复且属于同一数据模式。 |
| `POST /api/analyses/chat` | 从 `previous_id` 或传入条件解析追问，返回新对比。 |
| `GET /api/analyses` · `GET /api/analyses/{id}` | 保留最近 20 条对比摘要和单条完整对比快照接口。 |
| `GET /api/watchlist` | 按加入时间倒序读取自选和本地取数状态。 |
| `POST /api/watchlist` · `DELETE /api/watchlist/{code}` | 提交 `code` 和可选 `note` 加入自选，或按代码移除。 |
| `POST /api/screenings` | 筛选当前数据模式下的自选，保存并返回完整结果。 |
| `POST /api/screenings/chat` | 接受 `message`、可选 `conditions`、`previous_id` 和 `pending_threshold`。不明确时返回追问和空的 `screening`。 |
| `GET /api/screenings/{id}` | 读取指定筛选快照，候选和排名不受当前基金池影响。 |
| `POST /api/screenings/{id}/compare` | 检查 `fund_codes` 非空、互不重复且均来自原候选，继承区间、数据模式与申请截止日，按勾选顺序执行对比。 |
| `GET /api/history` | 两种摘要按保存时间合并取最近 20 条。用 `kind` 区分 `comparison` 和 `screening`。 |

[路由](../src/kosmifolio/api/)与[异常映射](../src/kosmifolio/main.py)对无效条件返回 422，重复加入返回 409，缺少记录返回 404。对比无缓存且上游失败或模型调用失败返回 502。自选加入和筛选逐只处理数据源异常。

## 净值来源与缓存

[选择器](../frontend/src/components/FundPicker.vue)在首页读取自选和最近对比，公开基金旧记录中缺失的名称可用目录补齐。开始搜索后等待 240 毫秒再请求目录，忽略过时响应。输入完整代码时允许直接添加。[目录服务](../src/kosmifolio/funds/catalog.py)按需通过 HTTPS 下载天天基金公开目录，仅解析其中的 JSON 数组。关键词留在本地服务，名称、代码和拼音首字母在本地匹配。进程内缓存 24 小时，刷新失败后保留已有目录，60 秒后允许重试。检索不拉取净值、不修改自选或分析记录。

[行情适配器](../src/kosmifolio/funds/provider.py)经 efinance 的 `get_quote_history` 读取日期、单位净值，过滤非法日期、非有限和非正数值。另用 `get_base_info` 查询基金简称，与净值一起缓存。名称查询失败时优先沿用缓存名称，再查公开目录。目录也不可用时保留代码。读取旧缓存时补全名称不延长净值有效期，也不改写快照。示例代码 `990901–990903` 使用截至 2026-11-30 的合成序列，不访问净值上游，不写入公开净值缓存。对比请求禁止混用两种模式。

[基金服务](../src/kosmifolio/funds/service.py)复用不足 6 小时的缓存，过期后尝试更新。更新失败时有缓存则返回原值和原取数时间，标记 `stale`。对比提示列出具体代码。筛选在该基金旁标明。缓存时间与最新可用净值日是两个独立概念。

[自选服务](../src/kosmifolio/watchlist/service.py)在加入时尝试获取净值。失败仍保存代码、备注、加入时间和错误。列表按本地缓存展示可用、过期或暂无净值。删除自选保留缓存及历史快照。

## 计算口径

[指标模块](../src/kosmifolio/funds/metrics.py)共用有效值过滤、日历月回推和区间指标函数。对比和筛选的预设区间为 `3m`、`6m`、`1y`、`3y`，申请起止日均包含在内，回推时以目标月最后一天为上限。

| 输出 | 计算方式 |
| --- | --- |
| 单位净值变化曲线 | 各日单位净值除以起始净值，减 1 后乘 100，起点为 0%。不计现金分红。 |
| 区间变化 `nav_change_pct` | 曲线的末值。 |
| 最大回撤 `max_drawdown_pct` | 逐日用当日净值除以截至当日的最高净值，减 1 后乘 100，取最小值，结果为零或负数。 |
| 期末单位净值 `latest_nav` | 对比最后一个共同净值日的原始单位净值。 |

### 对比

对比的 `period` 还接受 `all` 和正整数月数加 `m`（如 `18m`）。`all` 在过滤截止日后，取最早共同有效日作为申请和实际起点。月数从申请截止日回推，超出日历范围的请求返回 422。表单与助手使用同一字段，快照保存原区间，旧版预设值仍可读取。见[区间测试](../tests/test_comparison_periods.py)。

[对比服务](../src/kosmifolio/analyses/service.py)统一接收表单、追问、自选勾选及筛选转对比。未指定截止日时，取最新共同净值日。申请区间内至少需要两个共同净值日。首尾共同日构成实际覆盖区间。历史覆盖短或末日早于所选截止日时给出提示。

每只基金的 `excluded_dates_count` 为该基金在申请区间内的有效日期数减去共同日期数。区间外的日期不计入排除数。`latest_available_date` 为整个有效序列末日，可能晚于申请截止日。移除基金可能改变日期交集。

[对比图表](../frontend/src/components/ComparisonChart.vue)按结果顺序为每只基金分配[颜色和线型](../frontend/src/components/fundColors.ts)，指标表沿用曲线样式。前 42 色按 OKLab 色差选取和排列，每七只换一种线型。后续在 24 位 RGB 空间以奇数步长遍历，跳过预留色、饱和度低或对白底对比度不足的颜色。同图色值不重复，曲线很多时仍可能有肉眼相近的色彩。

初次加载或切换记录时显示全部基金。可见曲线超过七条时，按指针所在日期与净值变化的距离选出最近的曲线，高亮并显示该点数据。点击名称、单独查看、全部恢复及放大仅切换展示，不发起计算或改写快照。

### 筛选 v1

[筛选服务](../src/kosmifolio/screening/service.py)为同一批候选固定申请区间。指定日期时取 `as_of`，留空时公开基金取北京时间当天，示例取固定的示例末日。该选择不随候选组成变化。

1. [逐只判定](../src/kosmifolio/screening/ranking.py)只用该基金自己的有效日期。无数据、区间内少于两个观测日、首个观测较起点晚超过 7 个自然日，或末个观测较截止日早超过 7 个自然日，均记为 `insufficient`。不赋排名，指标置空。当前不另设区间内部的最大缺口要求。
2. 区间变化和最大回撤以保留 4 位小数的百分数判定。回撤幅度上限 `max_drawdown_limit_pct` 为 0 到 100 的非负数，要求 `max_drawdown_pct >= -max_drawdown_limit_pct`。变化下限要求 `nav_change_pct >= min_nav_change_pct`。空阈值跳过，等于边界算达标。
3. `sort_by` 默认按区间变化降序，也可按最大回撤的有符号值降序，即幅度从小到大。同分按代码升序。仅阈值达标者获得排名。设置 `top_n` 时，超出名额的基金保留排名并标明原因。
4. 入选为 `selected`，未满足阈值或超出名额为 `rejected`，数据不足单列。三类均保留原因。增加候选不改变已有基金的原始指标与阈值判断，可能改变相对排名和前 N 名名单。

## 助手与历史

[助手面板](../frontend/src/components/ChatPanel.vue)通过同一个 `submit` 事件提交消息和快捷操作。桌面侧栏与放大窗口共用对话状态。每轮[回复卡片](../frontend/src/components/chat.ts)只提取返回结果的名称、代码、日期、指标和必要的数据质量信息，不重复计算指标。

[对比助手](../src/kosmifolio/agent/graph.py)优先解析[本地指令](../src/kosmifolio/agent/rules.py)。没有结果时，使用已选基金和表单区间、截止日，可直接发起首次对比。已有结果时，追问使用该次结果的条件并保留未提交的表单草稿。直接对比、修改区间或移除指定序号都调用 `AnalysisService.run`，每次成功执行只保存一份快照。

[筛选助手](../src/kosmifolio/agent/screening.py)在当前条件上提取结构化修改。有 `previous_id` 时以原快照为准。筛选页编辑条件后发起新请求时使用表单条件。模糊的阈值要求会返回 `pending_threshold` 及已明确的 `pending_conditions`，后者回填表单。下次附带待确认的阈值字段和当前表单即可回复百分比。明确条件经同一模型校验后调用 `ScreeningService.run`。两个助手都在本地规则未命中且配置齐全时使用结构化模型，指标、筛选和排名由程序计算。

[数据库仓库](../src/kosmifolio/db/repositories.py)在 `analysis_snapshots` 和 `screening_snapshots` 分别保存完整结果。旧对比没有 `schema_version` 时按 1 读取。保留旧记录原有的数据模式和代码，重新提交才校验示例与公开代码是否匹配。新加的过期标记和排除日期统计缺失时读作空值。筛选保存结构版本、口径版本、容差、条件、每只候选的日期、来源、指标、排名和判定理由。快照记录当时结果，未另存完整原始净值序列。

追问的 `parent_id` 指向同类原记录。筛选转对比时 `parent_id` 和 `source_screening_id` 均指向筛选，继续对比追问会保留后者。历史重开只读取快照，重新运行使用当前数据。表结构见 [ORM 模型](../src/kosmifolio/db/models.py)和[迁移](../migrations/versions/)。

## 验证

- [对比与追问](../tests/test_comparison.py)和[回归测试](../tests/test_regression.py)覆盖共同日、截止日、缓存、失效分支、模型替身以及[旧版完整快照](../tests/fixtures/analysis_unversioned.json)。
- [多基金对比](../tests/test_many_funds.py)覆盖批量对比、按序号移除、筛选转对比、历史重开与输入校验。[曲线配色测试](../frontend/tests/fundColors.test.mjs)检查前 20 色的感知色差，以及六位代码全部可能位置的色值唯一性与白底对比度。
- [迁移测试](../tests/test_migrations.py)验证旧库带记录升级、重启和读回。
- [自选测试](../tests/test_watchlist.py)覆盖持久化、异常行、重复代码和对比一致性。
- [筛选测试](../tests/test_screening.py)覆盖阈值、覆盖边界、排序、对话、历史回放和筛选转对比。

命令见 [README.md](../README.md#验证)。数据库迁移验证需将 `KOSMIFOLIO_DATABASE_URL` 指向临时 SQLite 文件，运行 `uv run alembic upgrade head` 与 `uv run alembic check`。
