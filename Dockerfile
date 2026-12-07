FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY test ./tests

RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH" \
    UV_NO_DEV=1
EXPOSE 8000

CMD ["fastapi", "run", "src/mercado/api.py", "--host", "0.0.0.0", "--port", "8000"]
