FROM python:3.15-slim@sha256:614f36057c9e5cc2d5e0f537d9e6986170e27bc010d05aefe969ab3e11da9f5f
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=from=ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027,source=/uv,target=/bin/uv \
    uv sync --locked --no-dev --no-cache --no-python-downloads --compile-bytecode
ENV PATH="/app/.venv/bin:$PATH"
COPY main.py .
USER 65534:65534
EXPOSE 8080
CMD ["python", "main.py"]
