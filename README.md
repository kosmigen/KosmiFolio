# KosmiFolio

KosmiFolio 是面向个人用户的基金研究工作台。可以维护自选基金池，用表单或对话筛选候选基金，再勾选基金进行对比。对比至少选一只，不设数量上限。分析记录保留当时的条件、数据区间、指标和筛选理由。

对比采用共同净值日，筛选采用每只基金自身的有效净值日。两者均按单位净值计算，未计入现金分红。对比图默认显示全部曲线，每只基金使用不同颜色。可放大图表，悬停高亮，点击表中基金名切换显隐。公开净值和基金简称经 `efinance` 获取。内置示例使用合成数据，可离线体验。

**基金对比**　按名称、拼音首字母或代码搜索，也可从自选或最近对比中点选。区间可选「成立以来」，或选「自定义」输入月数。点「对比」运行，也可让研究助手「对比近 18 个月」。桌面端可放大右侧助手，手机端从页顶打开。点「查看示例」可离线预览。

**体验筛选**　在「自选基金池」依次加入 `990901` 和 `990902`。进入「条件筛选」，选择「合成示例」，点击研究助手的「快捷操作」，选择「近一年 · 回撤 ≤ 15% · 区间变化前 5」。勾选结果进行对比，点击「原筛选」回看判定依据。

[页面操作](docs/features.md) · [计算和接口](docs/implementation.md) · [项目结构](docs/architecture.md) · [业务口径](product/business-features.md) · [进度](product/roadmap.md)

## 本地开发

在项目根目录初始化 Python 环境和 SQLite 数据库，再启动 FastAPI。已有数据库也需运行迁移，新增自选池和筛选快照表，保留原有对比记录。

```sh
uv sync
uv run alembic upgrade head
uv run uvicorn --app-dir src kosmifolio.main:app --reload
```

另开一个终端启动 Vue 开发服务器，然后访问 `http://localhost:5173`。

```sh
cd frontend
npm ci
npm run dev
```

可在根目录创建 `.env`，参考 `.env.example` 配置 `OPENAI_API_KEY` 和 `OPENAI_MODEL`。模型可用于识别更多自然语言表达。本地规则可处理「改成近三年」「删掉第二只」和「近一年回撤不超过 15%」等指令。表单和示例不依赖模型。

## 前端模板

前端基于 [CoreUI Free Vue Admin Template v5.6.0](https://github.com/coreui/coreui-free-vue-admin-template/tree/v5.6.0)。侧边栏、页头和布局入口在 `frontend/src/layouts/` 与 `frontend/src/components/`，主题入口为 `frontend/src/styles/coreui.scss`。基金对比、自选基金池、条件筛选和分析记录使用 `frontend/src/views/` 下的 Vue 页面。模板的许可见 `frontend/public/licenses/coreui.txt`。

## 构建与部署

```sh
docker compose up --build
```

打开 `http://localhost:8000`。容器启动时会执行数据库迁移，SQLite 文件保存在 Docker 卷中。

## 验证

```sh
uv run pytest
npm --prefix frontend test
npm --prefix frontend run build
```

配色测试直接用 Node.js 读取 TypeScript 源码，已在 Node.js 24.18.0 下验证。
