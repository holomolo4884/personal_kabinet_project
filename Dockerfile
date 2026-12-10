FROM node:22-alpine AS ui
WORKDIR /web
COPY web/package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 LC_PORT=7860
WORKDIR /app

COPY pyproject.toml README.md ./
COPY app/ ./app/
COPY data/ ./data/
RUN pip install --no-cache-dir .

COPY --from=ui /app/static ./app/static

# HF Spaces запускает контейнер под uid 1000
RUN useradd -m -u 1000 user && mkdir -p /app/data && chown -R user:user /app
USER user
ENV HOME=/home/user LC_DATABASE_URL=sqlite+aiosqlite:////app/data/app.db

EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${LC_PORT}"]