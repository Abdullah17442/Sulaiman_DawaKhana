# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend/src

WORKDIR /app

# Create non-root user for runtime security
RUN groupadd --system appgroup && useradd --system --gid appgroup --home /app appuser

COPY backend/pyproject.toml /app/backend/pyproject.toml
COPY backend/src /app/backend/src
COPY models /app/models
COPY database /app/database

# -----------------------------------------------------------------------------
# Runtime stage (zero third-party runtime dependencies for safety engine)
# -----------------------------------------------------------------------------
FROM base AS runtime

COPY backend/tests/emergency/gold/gss_v0.jsonl /app/backend/tests/emergency/gold/gss_v0.jsonl

RUN pip install --no-cache-dir --no-deps -e /app/backend \
    && chown -R appuser:appgroup /app

USER appuser

# Runs the emergency gold-set validation until the HTTP server entrypoint is added
CMD ["python", "-m", "generaldoctor.safety.emergency.validation", "/app/backend/tests/emergency/gold/gss_v0.jsonl"]

# -----------------------------------------------------------------------------
# Test stage (includes pytest and full backend test suite)
# -----------------------------------------------------------------------------
FROM base AS test

COPY backend/tests /app/backend/tests

RUN pip install --no-cache-dir -e "/app/backend[dev]" \
    && chown -R appuser:appgroup /app

USER appuser

WORKDIR /app/backend
CMD ["python", "-m", "pytest", "-q"]
