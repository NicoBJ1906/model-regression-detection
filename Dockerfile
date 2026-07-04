# Imagen para correr la evaluación en CI o de forma reproducible
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder
WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev --no-install-project || uv sync --no-dev --no-install-project
COPY src ./src
RUN uv sync --no-dev

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY prompts ./prompts
COPY datasets ./datasets
COPY regression.yaml ./
ENV PATH="/app/.venv/bin:$PATH"
ENTRYPOINT ["regdetect"]
CMD ["--help"]
