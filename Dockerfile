FROM node:24-bookworm-slim AS frontend
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.15.2-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /usr/local/bin/uv
WORKDIR /app

ENV UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --locked --no-dev

COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY src/ ./src/
COPY --from=frontend /web/dist ./frontend/dist

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn --app-dir src kosmifolio.main:app --host 0.0.0.0 --port 8000"]
