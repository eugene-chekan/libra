# syntax=docker/dockerfile:1
#
# The context is the repository root, because the client is built from web/:
#
#   docker build -f backend/Dockerfile .
#
# docker-compose.yml, in the repository root, does this for you.
#
# Four stages. The image gets the same wheel that scripts/run.sh builds, so a
# file missing from the wheel fails here as well.

ARG PYTHON_VERSION=3.12
ARG UV_VERSION=0.12.20

# 1. The client. It runs on the CPU of the build machine, not the target's, so
#    an arm64 image does not run npm under emulation.
FROM --platform=$BUILDPLATFORM node:22-slim AS client
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. The wheel. It is plain Python, so the build machine builds it too. The
#    client goes into app/web, where the wheel picks it up.
FROM --platform=$BUILDPLATFORM python:${PYTHON_VERSION}-slim AS wheel
ARG UV_VERSION
RUN pip install --no-cache-dir uv==${UV_VERSION}
WORKDIR /src
COPY backend/pyproject.toml backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/rag ./rag
COPY backend/agent ./agent
COPY --from=client /web/dist ./app/web
RUN uv build --wheel --out-dir /dist

# 3. The virtual environment, on the target CPU, because some dependencies ship
#    compiled code. Versions come from uv.lock. That layer comes before the
#    wheel, so a code change does not reinstall the dependencies. The app goes
#    into /opt/app, not into the environment: then a code change makes a new
#    layer of about 2 MB, not a new copy of the 280 MB environment, and a
#    server that updates downloads only that.
FROM python:${PYTHON_VERSION}-slim AS venv
ARG UV_VERSION
RUN pip install --no-cache-dir uv==${UV_VERSION}
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1
WORKDIR /src
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY --from=wheel /dist /dist
RUN uv pip install --python /opt/venv/bin/python --no-deps --target /opt/app /dist/*.whl

# 4. What runs. No uv, no Node and no source tree.
FROM python:${PYTHON_VERSION}-slim
COPY --from=venv /opt/venv /opt/venv
COPY --from=venv /opt/app /opt/app
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/opt/app
WORKDIR /app

# The server does not run as root. It runs as this user, so a fault in the
# server cannot change the image or anything else that root owns. The number
# is fixed, so that the owner of the data is the same in every build.
# /app/data is where docker-compose.yml puts the data volume. A new
# volume starts as a copy of this folder, and so belongs to `libra` at once.
RUN useradd --system --uid 1000 --user-group --home-dir /app --shell /usr/sbin/nologin libra     && mkdir /app/data     && chown libra:libra /app /app/data

# Docker starts the script as root, and the script hands over to `libra`. A
# `USER libra` line here would be simpler, but then nobody could repair a data
# volume that an older image made, and every upgrade would need a manual step.
COPY --chmod=755 backend/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
ENTRYPOINT ["docker-entrypoint.sh"]

# Which commit this image was built from, for /health to report. The build
# context has no repository (.dockerignore leaves .git out), so it has to be
# handed in: `docker build --build-arg LIBRA_BUILD=$(git rev-parse --short HEAD)`.
# Empty when nobody passes it, which is why nothing may assume it is there.
ARG LIBRA_BUILD=""
ENV LIBRA_BUILD=$LIBRA_BUILD

# One JSON object per log line, so `docker compose logs` can be read by a log collector.
ENV LIBRA_LOG_FORMAT=json
# The embedding model the librarian downloads on first use (0.21 GB) goes on
# the data volume, so a new image does not download it again.
ENV LIBRA_MODEL_CACHE_DIR=/app/data/models

# uvicorn's own lines (start, stop, each request) as JSON on stdout too, with the app's
# formatter. Its default writes them as plain text, and the start and stop lines to stderr,
# which a host such as Railway files as errors.
COPY backend/uvicorn-log.json /app/uvicorn-log.json

# The experiment page's data: the corpus list, the used questions, both descriptor
# logs and the main run's results (10 MB). The page and the descriptor loading read
# only these files; the books themselves are not in the image.
COPY experiment/corpus.csv experiment/corpus-stats.csv experiment/descriptors.jsonl \
  experiment/query-descriptors.jsonl /app/experiment/
COPY experiment/questions/hand.jsonl experiment/questions/review.jsonl /app/experiment/questions/
COPY experiment/runs/2026-11-27-main/ /app/experiment/runs/2026-11-27-main/
ENV LIBRA_EXPERIMENT_DIR=/app/experiment

EXPOSE 8000

# The slim image has no curl, so Python makes the request.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-config", "/app/uvicorn-log.json"]
