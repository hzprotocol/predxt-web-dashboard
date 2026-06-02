FROM node:22-bookworm AS frontend
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
COPY pyproject.toml README.md ./
COPY src ./src
COPY --from=frontend /app/frontend/dist ./frontend/dist
RUN uv sync --no-dev
EXPOSE 8000
CMD ["uv", "run", "uvicorn", "predxt_web_dashboard.app:app", "--host", "0.0.0.0", "--port", "8000"]
