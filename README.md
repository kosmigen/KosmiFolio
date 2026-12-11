# KosmiFolio

KosmiFolio 是一个基金研究工作台。按基金代码比较单位净值走势和最大回撤，用对话调整比较条件，并从分析记录中重开当时的结果。

数据来自 `efinance` 提供的公开净值。对比按共同净值日期计算，页面同时显示实际覆盖区间和数据来源。单位净值变化按期初单位净值归一化计算，未计入现金分红。内置示例使用合成数据。

## 本地开发

在项目根目录初始化 Python 环境和 SQLite 数据库，再启动 FastAPI。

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

可在根目录创建 `.env`，参考 `.env.example` 配置 `OPENAI_API_KEY` 和 `OPENAI_MODEL`。模型可用于识别更多自然语言表达。本地规则可处理「改成近三年」和「删掉第二只」等追问，示例和表单对比也可以直接使用。

## 前端模板

前端基于 [CoreUI Free Vue Admin Template v5.6.0](https://github.com/coreui/coreui-free-vue-admin-template/tree/v5.6.0)。侧边栏、页头和布局入口在 `frontend/src/layouts/` 与 `frontend/src/components/`，主题入口为 `frontend/src/styles/coreui.scss`。基金对比和分析记录使用 `frontend/src/views/` 下的 Vue 页面。模板的许可见 `frontend/public/licenses/coreui.txt`。

## 构建与部署

```sh
docker compose up --build
```

打开 `http://localhost:8000`。容器启动时会执行数据库迁移，SQLite 文件保存在 Docker 卷中。

## 验证

```sh
uv run pytest
npm --prefix frontend run build
```
