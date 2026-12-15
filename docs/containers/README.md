# Libra: the containerization block

This page is for the expert who checks the containerization part of the
diploma project "A Passage Retrieval System for an E-book Library Using
LLM-Generated Semantic Descriptors". It says how to run the project in Docker,
and where each requirement of the containerization review is met.

| | |
|---|---|
| Repository | https://github.com/eugene-chekan/libra (public, read access for everybody) |
| The checked commit | **[`30f3a94`](https://github.com/eugene-chekan/libra/tree/30f3a94836121825dbb22fa7e8e6e4fbca759d1a)** on the branch `dev`, version `0.3.0.dev11`. Every link on this page points to this commit, so the files do not change while you check them |
| The Docker files | [`backend/Dockerfile`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/backend/Dockerfile), [`.dockerignore`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.dockerignore), [`docker-compose.yml`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docker-compose.yml), [`.env.example`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.env.example) |
| The full description | [`docs/containers.md`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md): the image, the container, every variable, the diagrams, the requirements and the metrics |
| The published image | `ghcr.io/eugene-chekan/libra-experimental:0.3.0.dev11`, the build of this commit, for `linux/amd64` and `linux/arm64`. A version tag is pushed once and never moved; a build is also tagged `sha-<commit>`, here `sha-30f3a94` |
| Deployed copy | **[https://libra-dev.up.railway.app](https://libra-dev.up.railway.app)**, the health check at [/health](https://libra-dev.up.railway.app/health). Railway has two environments. `dev`, at this address, runs the diploma build: Railway builds `backend/Dockerfile` from the branch `dev` after its CI passes, so it uses the files this page describes; its `/health` names the commit it runs. `production` runs release 0.2.12 from `main` |
| This page | the folder `docs/containers/` on the branch `docs/diploma`, which holds only the diploma's texts. The Docker files are not copied here: a copy would drift from the code. They are checked at the commit above |

**Why `dev`, not `main`.** `main` is the released product. The diploma work,
the Librarian's search included, is on `dev`, and so is this containerization
work. On `main`, release 0.2.12 still has the older compose file at
`scripts/docker-compose.yml`.

A few Docker words, once:

- An **image** is a read-only file system with a program in it, built from a
  `Dockerfile`.
- A **container** is one running copy of an image.
- A **volume** is a folder that Docker keeps outside the container, so its
  files stay when the container is replaced.
- A **health check** is a command that Docker runs again and again inside the
  container, to see that the program still answers.

## What runs in the container

Libra is **one service**, so it has **one Dockerfile** and one container.

- The server (FastAPI, run by uvicorn) answers the API under `/api`.
- The same server sends the web client: the HTML, JavaScript and CSS that the
  browser runs. The client is built inside the image, in its own build stage.
- The database is SQLite: a file on the data volume. So there is no database
  container.
- The Librarian's indexer is a thread in the same server. It loads its
  embedding model only while it is used, and unloads it after 5 minutes.

So a second container would add a network hop and a second address, and give
nothing back. The diagrams of the container and of the four build stages are
in [docs/containers.md, Architecture](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#architecture).

## How to run

You need Git, and Docker Engine with Compose 2.24 or newer.

```bash
git clone https://github.com/eugene-chekan/libra.git
```

```bash
cd libra
```

```bash
git checkout 30f3a94
```

```bash
cp .env.example .env
```

Open `.env` and set `LIBRA_ADMIN_PASSWORD`. The first start then creates the
account `admin` with that password. `LIBRA_IMAGE_TAG` is already set to
`0.3.0.dev11`, the version of this commit. `.env` is in `.gitignore`, so the password
never reaches the repository. Then build the image and start it:

```bash
docker compose up --build -d
```

Open http://localhost:8000 and sign in as `admin`. To use the published image
instead of a build, run `docker compose up -d` without `--build`.

Check that it runs. After about 30 s, the first health check has run, and the
first command shows `(healthy)`:

```bash
docker compose ps
```

```bash
curl http://localhost:8000/health
```

The second command answers `{"status":"ok","version":"0.3.0.dev…",...}`.

- **Logs:** `docker compose logs -f`, one JSON object per line.
- **Stop:** `docker compose down`. The database, the books and the model stay
  in the volume `libra_data`. `docker compose down -v` deletes it too.

## The requirements, one by one

The commands run from the repository root, at commit `30f3a94`, with the
container started as above.

| Requirement | Where it is | How to check |
|---|---|---|
| A Dockerfile for each service | [`backend/Dockerfile`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/backend/Dockerfile). Libra is one service, see [above](#what-runs-in-the-container) | `docker build -f backend/Dockerfile -t libra .` |
| `.dockerignore` | [`.dockerignore`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.dockerignore) | The build line `transferring context` shows a few MB |
| `docker-compose.yml` | [`docker-compose.yml`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docker-compose.yml), at the root | `docker compose config` prints it with the values filled in |
| `.env.example` | [`.env.example`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.env.example) | After `cp .env.example .env`, `docker compose config --quiet` prints nothing |
| No keys or passwords in the repository | `.gitignore` has `.env`; every secret in `.env.example` is empty; the LLM key is stored in the database, set by an admin | `git ls-files \| grep '^\.env'` lists only `.env.example` |
| Each image: purpose, base and why, size, optimizations | [docs/containers.md, The image](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#the-image) | `docker compose images` shows the size |
| Each container: role, ports, volumes, variables, health check, limits | [docs/containers.md, The container](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#the-container) | `docker inspect libra-libra-1` |
| Health check | `HEALTHCHECK` in [`backend/Dockerfile`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/backend/Dockerfile) | `docker compose ps` shows `(healthy)` |
| Limits | `deploy.resources` in [`docker-compose.yml`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docker-compose.yml) | `docker stats libra-libra-1` shows the 2 GiB memory limit |
| Not running as root | `USER libra` in [`backend/Dockerfile`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/backend/Dockerfile); [`backend/docker-entrypoint.sh`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/backend/docker-entrypoint.sh). See [below](#not-root) | `docker compose exec libra id -un` and `docker compose exec libra stat -c %U /proc/1` both print `libra` |
| Pinned versions | Base images by digest in `backend/Dockerfile`; `uv.lock`; `LIBRA_IMAGE_TAG` required, with no default, and set to the version in `.env.example`. See [below](#pinned-versions) | Without `.env`, `docker compose config` fails on `LIBRA_IMAGE_TAG` |
| Known vulnerabilities | Trivy in the `docker` job of [`.github/workflows/ci.yml`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.github/workflows/ci.yml) | The job step "Scan the image for known vulnerabilities" lists them |
| A clean stop | [docs/containers.md, Stopping](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#stopping) | `docker compose stop`, then `docker compose logs` ends with `indexing_stopped` |
| List of environment variables | [docs/containers.md, Environment variables](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#environment-variables) | Compare with `.env.example` |
| Architecture scheme | [docs/containers.md, Architecture](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#architecture) | GitHub draws the two diagrams |
| Minimum RAM and CPU | [docs/containers.md, Requirements](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#requirements), and [below](#requirements-of-the-machine) | `docker stats` while the Librarian indexes |
| Metrics: build time, sizes before and after, cold start | [docs/containers.md, Metrics](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#metrics), and [below](#the-main-numbers) | `scripts/container-metrics.sh --baseline` measures them again |
| The image is checked on every pull request | The `docker` job in [`.github/workflows/ci.yml`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/.github/workflows/ci.yml) | The job's steps on any pull request |

## The image, in short

| | |
|---|---|
| Base | `python:3.12-slim` (Debian 13). Not Alpine: onnxruntime, which runs the embedding model, has no package for Alpine's C library. Not the full `python:3.12`: it is 1,602 MB against 177 MB, and nothing needs its compilers |
| Size | 561 MB on disk, 133 MB to download |
| Build | Four stages: the client (Node), the wheel, the dependencies, the final image. Node, uv and the source code stay in the build stages |
| User | `libra` (uid 1000), not `root`: `USER libra` in the Dockerfile |
| Base images | Pinned by digest: `python:3.12-slim@sha256:5b5f…`, `node:22-slim@sha256:bb1b…` |

The ten optimizations, each one measured, are in
[docs/containers.md, Optimizations](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#optimizations).

## Not root

The image ends with `USER libra`. So the container starts as `libra`, and
`docker exec` gives a `libra` shell, not a root one. A new volume belongs to
`libra` at once. The entry script only checks that `libra` owns every file in
`/app/data`; if not, it stops with the command that repairs the volume.

Root is used in one case, on purpose. Railway mounts a volume as root, and
its owner cannot be set. Railway's documented answer is the variable
`RAILWAY_RUN_UID=0`, which starts the container as root. Then the entry
script makes `libra` the owner of the volume's files and starts the server as
`libra` with `setpriv`. Nothing else runs as root. CI checks both ways on
every pull request: the image refuses a volume that root wrote, the root way
repairs it and still runs the server as `libra`, and then the image starts as
`libra` again.

## Pinned versions

- **Base images by digest.** A digest is the checksum of one exact image; a
  tag such as `3.12-slim` moves to a new image every few weeks.
- **Python packages by `uv.lock`**, installed with `uv sync --frozen`.
- **The image by version.** `docker-compose.yml` has no default tag:
  `LIBRA_IMAGE_TAG` is required, and `.env.example` sets the version of its
  commit. CI fails when that tag differs from the version in
  `backend/pyproject.toml`. The tag `0.3.0.dev11` was pushed once, with the
  build of `30f3a94`, and it is never moved.
- **The commit in `/health`.** Railway builds the Dockerfile from the branch
  and passes its commit, so `/health` and every page show it:
  `{"status":"ok","version":"0.3.0.dev11","build":"30f3a94"}`.

**Known vulnerabilities.** CI scans each image with Trivy 0.76.2, run from
its own image pinned by digest. It counts only a vulnerability that has a
fix. A critical one fails the job; the high ones are listed. The first scan
found 5 critical ones in Pillow, which were fixed by moving fastembed from
0.9.0 to 0.9.1 and Pillow to 13.0.0. The model gives the same vectors with
both versions. Nine high ones are left in Debian packages, fixed by Debian
after the newest `python:3.12-slim` was built. They go when the digest moves
to a newer image.

## Answers to the review's questions

**Why does the container start as root, and what prevents `USER libra`?**
It does not any more: the image has `USER libra`. Root is left for one case,
Railway, which mounts volumes as root. There `RAILWAY_RUN_UID=0` starts the
entry script as root only to give the volume to `libra`, and the server runs
as `libra`. CI checks this on every pull request (see [Not root](#not-root)).

**What happens to the indexer on `docker stop` during indexing?** Docker
sends `SIGTERM`, and the server shuts down. On shutdown it asks the indexer
to stop after the book in hand and waits up to 20 s. A book is stored in one
database transaction, so a book cut off half-way leaves nothing, and the next
start indexes it again. The log says `indexing_stopped`.
`stop_grace_period: 30s` gives this more time than Docker's 10 s default. CI
checks that `docker stop` ends with exit code 0 and that line.

**Why `latest` by default, and how is a Railway deployment reproducible?**
There is no default now: `LIBRA_IMAGE_TAG` is required, and `.env.example`
pins the version. Railway builds `backend/Dockerfile` from one commit of
`dev`, after its CI passes. The base images are pinned by digest and the
packages by `uv.lock`, so the same commit gives the same image. `/health`
names the commit it runs, so a deployment can be matched to its source.

## Requirements of the machine

| | Minimum | Recommended |
|---|---|---|
| CPU | 1 core, `x86_64` or `arm64` | 2 cores |
| RAM | 1 GB | 2 GB, the compose default |
| Disk | 1 GB, plus the books | 2 GB, plus the books |

Idle, the server uses 79 MiB. While the Librarian indexes books, it uses up to
719 MiB, and under a 1 GB limit it finished with no out-of-memory kill.

## The main numbers

Measured on 2026-12-03 on one machine: 4 CPUs (`x86_64`), 16 GB RAM, Docker
29.9.3. "Baseline" is a plain one-stage Dockerfile on the full `python:3.12`
image, kept in [`docs/containers/baseline.Dockerfile`](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers/baseline.Dockerfile)
only to be measured. "Before" is `backend/Dockerfile` before this work.

| | Baseline | Before | After |
|---|---|---|---|
| Image size | 3,017 MB | 596 MB | **561 MB** |
| Download size (compressed) | 785 MB | 137 MB | **133 MB** |
| Build with no cache | 111.5 s | 73.2 s | **67.4–70.0 s** |
| Rebuild after a server code change | | 14.1–15.1 s | **3.4–4.5 s** |
| New layer after a server code change | | 291 MB | **2.5 MB** |
| Cold start, `docker run` to the first `200` from `/health` | 1.30–1.83 s | | **1.52–2.04 s** |

Every number, with how it was measured, is in
[docs/containers.md, Metrics](https://github.com/eugene-chekan/libra/blob/30f3a94836121825dbb22fa7e8e6e4fbca759d1a/docs/containers.md#metrics).

## What is not done yet

- **This work is not released.** It is on `dev`. It reaches `main`, and the
  release image `ghcr.io/eugene-chekan/libra`, when the diploma's Phase 2
  ends and makes release 0.3.0.
