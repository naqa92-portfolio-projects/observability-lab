FROM python:3.15-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=from=ghcr.io/astral-sh/uv:0.13.15,source=/uv,target=/bin/uv \
    uv sync --locked --no-cache --no-python-downloads --compile-bytecode
ENV PATH="/app/.venv/bin:$PATH"
COPY main.py .
USER 65534:65534
EXPOSE 8080
CMD ["python", "main.py"]
