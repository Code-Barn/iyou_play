FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_TARGET=true

RUN addgroup --system play && \
    adduser --system --ingroup play --home /app --no-create-home play

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    curl -LsSf https://astral.sh/uv/install.sh | sh && \
    cp /root/.local/bin/uv /usr/local/bin/uv && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./

RUN chown -R play:play /app && \
    runuser -u play -- uv sync --frozen --no-dev --no-install-project

COPY . .

RUN chown -R play:play /app && \
    runuser -u play -- uv sync --frozen --no-dev

USER play
ENV HOME=/app

EXPOSE 8000

CMD ["sh", "-c", "uv run python manage.py migrate --noinput && uv run uvicorn config.asgi:application --host 0.0.0.0 --port 8000"]
