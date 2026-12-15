FROM python:3.14-slim

# Production backend for the Visual Attendance System API.
# Entrypoint: tools/run_api.py -> src.api.run_server
# This is a Linux container; the local Windows single-process startup guard
# (msvcrt) is platform-specific and is not claimed to be portable here.

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Deterministic, minimal production image:
#   1. OS packages needed to fetch/build Python wheels only.
#   2. Copy dependency lockfile first so the dependency layer is cached.
#   3. Install production dependencies into an isolated venv.
#   4. Copy source last, so code changes invalidate only the last layer.

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      build-essential \
      pkg-config \
      libpq-dev \
      curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN python -m venv /app/.venv && \
    /app/.venv/bin/python -m pip install --no-cache-dir --upgrade pip && \
    /app/.venv/bin/python -m pip install --no-cache-dir -r /app/requirements.txt

# Application source (production code only).
COPY src /app/src
COPY tools /app/tools
COPY migrations /app/migrations
COPY pytest.ini /app/pytest.ini
COPY .env.example /app/.env.example
COPY backend/docker-entrypoint.sh /app/docker-entrypoint.sh

# Runtime non-root user.
RUN chmod 0755 /app/docker-entrypoint.sh && \
    useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/data /app/data/attendance /app/data/audit /app/data/embeddings /app/data/logs /app/models /app/.venv && \
    chown -R appuser:appuser /app

# Native runtime libraries for the OpenCV wheel (CP6b-Activation-E).
#
# opencv-python 5.x is the GUI build: its extension module links libGL,
# libglib-2.0 / libgthread-2.0 and libxcb at import time, and the slim base
# image ships none of them, so `import cv2` failed with
# "libxcb.so.1: cannot open shared object file" and every API route that
# (transitively) imports the face/enrollment chain answered 500.
#
# The headless distribution was rejected: tools/integration_demo.py uses
# cv2.namedWindow / cv2.imshow, which cv2-headless does not provide. The
# distribution is therefore unchanged and only the four missing shared
# libraries are installed (libglib-2.0-0t64 also provides libgthread-2.0).
#
# This is a dedicated layer after the dependency install so the expensive
# venv layer stays cached. It adds no Python dependency and changes no
# application source.
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      libgl1 \
      libglib2.0-0t64 \
      libxcb1 \
    && rm -rf /var/lib/apt/lists/*

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Run the existing startup path. This uses the same flow as the local runner:
# settings load -> (platform-relevant guard) -> G2/G8 startup schema gate ->
# Uvicorn. Do not bypass it with a raw "uvicorn src.api:app" command.
#
# The container does not apply migrations automatically. Migration and
# serving are separate operator-controlled steps (see docs/PHASE6_DOCKER_DEPLOYMENT.md).
#
# The backend should be reachable only on the internal Docker network in the
# intended Compose topology. The bind address is left at the config-validated
# loopback default: src/config.py rejects a non-loopback API_HOST, so do not
# override it to 0.0.0.0 (the container would refuse to start).
#
# No CMD is declared on purpose: the entrypoint supplies the command, so image
# arguments (e.g. `--print-bind`) are forwarded verbatim to tools/run_api.py.
ENTRYPOINT ["/app/docker-entrypoint.sh"]
