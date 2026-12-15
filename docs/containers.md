# Containers

How libra runs in Docker: the image, the container, the variables, the
architecture, what the machine needs, and the measured numbers.

A few Docker words, once:

- An **image** is a read-only file system with a program in it. It is built
  from a `Dockerfile`, one step at a time.
- A **layer** is the change one step makes. Layers are stored and downloaded
  one by one, and a layer that did not change is reused.
- A **container** is one running copy of an image.
- A **volume** is a folder that Docker keeps outside the container, so its
  files stay when the container is replaced.
- A **health check** is a command Docker runs again and again inside the
  container, to see that the program still answers.

## One service

libra is **one service**, so it has **one Dockerfile**: `backend/Dockerfile`.
The server (FastAPI, run by uvicorn) answers the API under `/api`, and it also
sends the web client: the HTML, JavaScript and CSS files that the browser runs.
The client is built inside the image, in its own build stage, and the server
sends it from the same address. So there is no second container for the
client, and no second address that the browser must be allowed to call.

The database is SQLite: a file on the data volume, opened by the server
itself. So there is no database container either.

## Architecture

```mermaid
flowchart LR
    browser["Browser"] -- "HTTP, port LIBRA_PORT (8000)" --> server

    subgraph host["Docker host"]
        subgraph container["Container libra-libra-1 (user libra, not root)"]
            server["uvicorn :8000<br/>API under /api<br/>and the web client"]
            indexer["Indexer thread<br/>embedding model, loaded only while used"]
            server --- indexer
        end
        volume[("Volume libra_data → /app/data<br/>libra.db · library/ · models/")]
        container --- volume
    end

    indexer -. "first use only: the model, 0.21 GB" .-> hf["Hugging Face"]
    server -. "only if Send to Kindle is set up" .-> smtp["SMTP server"]
```

How the image is built, in four stages. Only the last one is the image; the
others are thrown away after the build.

```mermaid
flowchart LR
    client["1 · client<br/>node:22-slim<br/>npm ci, npm run build"] --> wheel
    wheel["2 · wheel<br/>python:3.12-slim<br/>uv build: one .whl file<br/>with the client inside"] --> venv
    venv["3 · venv<br/>python:3.12-slim<br/>dependencies from uv.lock → /opt/venv<br/>the app → /opt/app"] --> final
    final["4 · final image<br/>python:3.12-slim<br/>/opt/venv + /opt/app<br/>no Node, no uv, no source"]
```

## The image

| | |
|---|---|
| Name | `ghcr.io/eugene-chekan/libra-experimental` on `dev` (the diploma build); `ghcr.io/eugene-chekan/libra` for releases from `main` |
| Purpose | Run the libra server and serve its web client, for `linux/amd64` and `linux/arm64` |
| Dockerfile | [`backend/Dockerfile`](../backend/Dockerfile), built from the repository root |
| Base image | `python:3.12-slim`: Debian 13, Python 3.12.16, pinned by digest (see [Pinned versions](#pinned-versions)) |
| Size | **561 MB** on disk, **133 MB** to download (compressed) |
| Layers | The base (177 MB), the dependencies in `/opt/venv` (291 MB), the app in `/opt/app` (2.5 MB), and small files |
| Runs as | The user `libra` (uid 1000), never `root`: `USER libra` in the Dockerfile, so `docker exec` is `libra` too. See [Not root](#not-root) |

### Why `python:3.12-slim`

- **Not Alpine.** Alpine uses another C library (musl). onnxruntime, the
  library that runs the embedding model, publishes no package for it:
  onnxruntime 1.31.0 has 24 files on PyPI, none for musl, and no source to
  build from. numpy, tokenizers and pillow would have to be compiled. So the
  image needs a glibc system, which Debian is.
- **Not the full `python:3.12`.** It is 1,602 MB against 177 MB. The extra
  part is compilers and headers, and every dependency of libra installs from
  a ready-made wheel, so nothing needs them.
- **Not distroless.** The entry script needs a shell, `find`, `setpriv` and
  `getent` to check the data folder, and to hand it to `libra` and drop root
  when a host starts the container as root
  ([`docker-entrypoint.sh`](../backend/docker-entrypoint.sh)). A distroless
  Python image also fixes the Python version for you.
- **The same base in every Python stage.** The dependencies are installed in
  stage 3 on `python:3.12-slim`, and the final stage is the same image. So the
  compiled parts of the dependencies find the same system libraries they were
  installed against.
- `node:22-slim` is used only in stage 1, to build the client. Nothing of
  Node reaches the final image.

### Pinned versions

A build of one commit gets the same software today and next month, and a
running copy can be matched to its source.

- **Base images by digest.** A digest is the checksum of one exact image. Each
  `FROM` line names one: `python:3.12-slim@sha256:5b5f…` and
  `node:22-slim@sha256:bb1b…`. The tag before `@` is only for people. A tag
  like `3.12-slim` moves to a new image every few weeks; a digest never moves.
- **uv by version** (`UV_VERSION=0.12.20`), and **every Python package by
  `uv.lock`** (`uv sync --frozen`).
- **The published image by version.** Each build of `dev` is tagged
  `sha-<commit>`, and the first build of each version is also tagged with the
  version, such as `0.3.0.dev10`. That tag is never moved to a later build.
  `latest` always moves to the newest build.
- **The compose file has no default tag.** `LIBRA_IMAGE_TAG` is required, and
  `.env.example` sets it to the version of its own checkout. CI fails when the
  two differ. So nobody runs `latest` without choosing it.
- **`/health` names the commit.** The publish workflow passes it as
  `LIBRA_BUILD`. Railway builds from the repository itself and passes its own
  `RAILWAY_GIT_COMMIT_SHA`, which the Dockerfile uses when `LIBRA_BUILD` is
  empty. That is the full commit, and the server cuts it to the first 7
  characters, the same as `git rev-parse --short`. So each deployed copy says
  which commit it runs, in `/health` and under the account row of every page.

**Known vulnerabilities.** CI scans every image with Trivy 0.76.2, pinned by
digest. A vulnerability counts only when a fixed version exists. A critical one
fails the job. The high ones are printed in the job's log. On 2026-12-15 the
scan found 5 critical and 24 high in Pillow 12.3.0, which fastembed installs.
Moving fastembed from 0.9.0 to 0.9.1 allowed Pillow 13.0.0, which fixes all of
them; the embedding model gives the same vectors with both versions (the
largest difference was 0.0). Nine high ones are left, in Debian's libc,
OpenSSL and zstd. Debian has fixed them, but after the newest
`python:3.12-slim` image was built. They go away when the digest is moved to a
newer image: `docker buildx imagetools inspect python:3.12-slim` prints the
newest digest. The scan does not install the Debian fixes itself
(`apt-get upgrade`), because then two builds of one commit would differ.

### Optimizations

Each one is in `backend/Dockerfile` or `.dockerignore`, and each is measured
in [Metrics](#metrics).

1. **Multi-stage build.** Node, npm, uv, pip, the source tree and the build
   caches stay in the build stages. The final image gets only `/opt/venv`,
   `/opt/app` and three small files.
2. **The slim base,** as above.
3. **Dependencies before code.** `pyproject.toml` and `uv.lock` are copied and
   installed before any code. A code change reuses that layer and does not
   install the dependencies again.
4. **The app in its own layer** (`/opt/app`). A code change makes a new 2.5 MB
   layer (0.9 MB compressed). Before, the app was installed into `/opt/venv`,
   so every code change made a new 291 MB layer, and every server that updated
   downloaded about 100 MB again.
5. **Only what the server needs.** `uv sync --no-dev` leaves out the test and
   lint tools. The experiment's tools (`openai`, `matplotlib`, `scipy`) are in
   the `experiment` group, which the image does not install. Moving `openai`
   there saved 35 MB.
6. **Exact versions.** `uv sync --frozen` installs exactly what `uv.lock`
   says, so two builds of one commit have the same dependencies.
7. **Bytecode compiled at build time** (`UV_COMPILE_BYTECODE=1`), so the server
   does not compile its Python files on each start.
8. **No caches in the image.** `pip install --no-cache-dir`, and the stages
   that download things are thrown away.
9. **A small build context.** `.dockerignore` leaves out `.git`, the docs, the
   tests, local databases, local builds and `node_modules`.
10. **The client and the wheel are built on the build machine's own CPU**
    (`--platform=$BUILDPLATFORM`). An `arm64` image does not run npm under
    emulation, which is many times slower.

## The container

| | |
|---|---|
| Service | `libra` in [`docker-compose.yml`](../docker-compose.yml); the container is `libra-libra-1` |
| Role | The whole app: the API, the web client, the background indexer of the librarian |
| Port | `8000` inside; `LIBRA_PORT` on the host (default `8000`) |
| Volume | `libra_data` → `/app/data`: the database `libra.db`, the books in `library/`, the embedding model in `models/` (0.21 GB, downloaded on first use) |
| Environment | See [Environment variables](#environment-variables) |
| Health check | `GET http://127.0.0.1:8000/health` from Python every 30 s, 5 s timeout, 3 retries, 20 s start period (`HEALTHCHECK` in `backend/Dockerfile`) |
| Limits | Memory `LIBRA_MEMORY_LIMIT` (default `2g`), CPUs `LIBRA_CPU_LIMIT` (default `2`); 256 MB reserved |
| Restart | `unless-stopped`: Docker starts it again after a crash or a reboot |
| Stop | `stop_grace_period: 30s`: Docker waits 30 s after `SIGTERM` before it kills the server. See [Stopping](#stopping) |
| User | `libra` from the start. A host that mounts volumes as root starts it as root instead; see [Not root](#not-root) |
| Logs | One JSON object per line on stdout (`LIBRA_LOG_FORMAT=json`); read them with `docker compose logs -f` |

The health check uses Python, not `curl`, because the slim image has no
`curl`. The `docker` job in [`ci.yml`](../.github/workflows/ci.yml) starts
the image on every pull request and checks that it becomes `healthy`, that
`/health` reports the version in `pyproject.toml`, that `/` serves the client,
that the server and `docker exec` run as `libra`, that `docker stop` ends it
cleanly, that a volume written by root is refused or repaired (see
[Not root](#not-root)), and that the image has no fixable critical
vulnerability.

## Not root

The image ends with `USER libra`, so the container starts as `libra` (uid
1000). The server, everything it starts, and a shell from `docker exec` run as
`libra`. A fault in the server cannot change the image or anything else that
root owns.

A new volume takes the owner of `/app/data` from the image, so it belongs to
`libra` at once. The entry script
([`docker-entrypoint.sh`](../backend/docker-entrypoint.sh)) only checks that
every file in `/app/data` belongs to `libra`. If one does not, the container
stops at once with this message:

```text
/app/data does not belong to libra, most likely because an older image ran as root. Repair the volume once, then start as usual: docker compose run --rm --user root libra true
```

**Root on purpose, for one step.** The script has a second branch for a
container that is started as root. It makes `libra` the owner of every file
in `/app/data`, and then runs the server as `libra` with `setpriv`. Root is
used for nothing else. Two cases need it:

- **The repair above**, once, for a volume made by an image older than this
  one, which ran as root.
- **Railway.** Railway mounts a volume as root, and the volume's owner cannot
  be set. Railway's documented answer is the service variable
  `RAILWAY_RUN_UID=0`, which starts the container as root. The script then
  hands the volume to `libra` on each start, and the server still runs as
  `libra`.

So the compromise is known and limited: on Railway the entry script runs as
root for a moment. CI checks both branches on every pull request: the image
refuses a volume that root wrote, the root branch repairs it and still runs as
`libra`, and then the image starts as `libra` again.

## Stopping

`docker stop` sends `SIGTERM` to the server, and uvicorn shuts down. The
librarian's indexer runs in a thread of the server. On shutdown the server asks
it to stop after the book in hand, and waits up to 20 s
(`STOP_WAIT_SECONDS`). A book is stored in one database transaction, so a book
cut off half-way leaves nothing behind, and the next start indexes it again.
The log says `indexing_stopped`, or `indexing_stop_timeout` when the book
needed longer than 20 s. `stop_grace_period: 30s` in `docker-compose.yml`
gives the whole stop more time than that before Docker kills the process. A
stop with nothing to index took 0.7 s.

## Environment variables

Three kinds of variables. None of them is a key that the repository holds:
`.env` is in `.gitignore`, and `.env.example` leaves every secret empty.

**Read by `docker compose`** (from `.env`):

| Variable | Default | What it does |
|---|---|---|
| `LIBRA_IMAGE_TAG` | none: required | The published image tag to pull. `.env.example` sets the version of its checkout, such as `0.3.0.dev10`. `sha-<commit>` names one build; `latest` moves to every new build |
| `LIBRA_PORT` | `8000` | The port on the host |
| `LIBRA_MEMORY_LIMIT` | `2g` | The container's memory limit |
| `LIBRA_CPU_LIMIT` | `2` | The container's CPU limit |
| `LIBRA_BUILD` | empty | Build argument: the short commit that `/health` reports. Set it in the shell: `LIBRA_BUILD=$(git rev-parse --short HEAD) docker compose build`. On Railway, `RAILWAY_GIT_COMMIT_SHA` is used instead |

**Set by the image or by `docker-compose.yml`** (change them only with a
reason):

| Variable | Value | What it does |
|---|---|---|
| `LIBRA_DATABASE_URL` | `sqlite:////app/data/libra.db` | The database, on the volume |
| `LIBRA_LIBRARY_DIR` | `/app/data/library` | The uploaded books, on the volume |
| `LIBRA_MODEL_CACHE_DIR` | `/app/data/models` | The embedding model, on the volume, so a new image does not download it again |
| `LIBRA_LOG_FORMAT` | `json` | One JSON object per log line |
| `PATH`, `PYTHONPATH` | `/opt/venv/bin`, `/opt/app` | Where Python finds the dependencies and the app |
| `HOME` | `/app` | Set by the entry script for `libra`; libraries keep files under it |

**Read by the server** (from `.env`, all optional):

| Variable | Default | Secret | What it does |
|---|---|---|---|
| `LIBRA_ADMIN_USERNAME` | `admin` | | The first admin's name |
| `LIBRA_ADMIN_PASSWORD` | empty | yes | With a value, the first start creates that admin; once any account exists, it does nothing |
| `LIBRA_LOG_LEVEL` | `INFO` | | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `LIBRA_SESSION_COOKIE_SECURE` | `false` | | `true` behind HTTPS: the browser then sends the sign-in cookie only over HTTPS |
| `LIBRA_SESSION_TTL_DAYS` | `14` | | How long a sign-in lasts |
| `LIBRA_MAX_UPLOAD_BYTES` | `104857600` | | The largest book upload (100 MB) |
| `LIBRA_MAX_COVER_BYTES` | `10485760` | | The largest cover image (10 MB) |
| `LIBRA_CORS_ORIGINS` | `[]` | | Other web addresses allowed to call the API, as a JSON list. Not needed here: the client comes from the same address |
| `LIBRA_AUTO_UPGRADE_DB` | `true` | | Apply database migrations at start |
| `LIBRA_SMTP_HOST` | empty | | The mail server for Send to Kindle; empty turns it off |
| `LIBRA_SMTP_PORT` | `587` | | |
| `LIBRA_SMTP_USERNAME` | empty | | |
| `LIBRA_SMTP_PASSWORD` | empty | yes | |
| `LIBRA_SMTP_FROM` | empty | | The sender address that Kindle must approve |
| `LIBRA_SMTP_STARTTLS` | `true` | | |
| `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES` | `52428800` | | The largest book to email (50 MB) |
| `LIBRA_EMBEDDING_MODEL` | `BAAI/bge-base-en-v1.5` | | The librarian's model. Do not change it: the stored vectors belong to it |
| `LIBRA_LIBRARIAN_MIN_SCORE` | `0.529` | | Below this score, the librarian shows no passage. Measured for the model above: `experiment/no-answer/README.md` |

**Not variables.** The librarian's settings, including its LLM API key, are
stored in the database. An admin sets them on the Librarian page of the admin
panel, or with the CLI, which reads the key from standard input so that it is
never in a command line:

```bash
docker compose exec -T libra python -m app.cli settings set llm_api_key < key.txt
```

`LIBRA_DEEPSEEK_*` belong to the experiment, which runs on a developer's
machine, not in the container.

On `dev`, the image also sets `LIBRA_EXPERIMENT_DIR=/app/experiment`. That
folder holds the experiment's saved results (9.5 MB), which the Experiment
page shows. See "The experiment page" in `experiment/README.md`.

## Requirements

| | Minimum | Recommended | Why |
|---|---|---|---|
| CPU | 1 core, `x86_64` or `arm64` | 2 cores | Indexing 3 books took 671 s on 1 CPU and 188 s on 4. Answering is fast on either |
| RAM | 1 GB | 2 GB (the compose default) | 79 MiB idle; up to 719 MiB while the librarian indexes. Under a 1 GB limit it indexed with no out-of-memory kill |
| Disk | 1 GB, plus the books | 2 GB, plus the books | The image is 561 MB; the embedding model is 0.21 GB; the database grows with the books |
| Software | Docker Engine with Compose 2.24 or newer | | Compose 2.24 added the optional `.env` file (`required: false`) |
| Network | none to run | | The librarian downloads its model from Hugging Face on first use, once |

Without the librarian (it is off until an admin turns it on), the server
stays near its idle size. No limit below 1 GB was measured.

## Metrics

All numbers were measured on 2026-12-03, on one machine: 4 CPUs (`x86_64`),
16 GB RAM, Docker 29.9.3. The base images were already on the machine. npm
and PyPI were reached through an HTTPS proxy, which makes downloads slower than
a direct line. [`scripts/container-metrics.sh`](../scripts/container-metrics.sh)
repeats the build, size, cold start and idle memory measurements on any
machine.

**Three images are compared:**

- **Baseline:** [`docs/containers/baseline.Dockerfile`](containers/baseline.Dockerfile),
  the image a first, plain Dockerfile would make. One stage, the full
  `python:3.12` base, Node copied in, everything left in the image. Not used;
  it exists to be measured.
- **Before:** `backend/Dockerfile` as it was before this change: multi-stage
  and slim, but with `openai` in the image and the app inside `/opt/venv`.
- **After:** `backend/Dockerfile` now.

### Image size and build time

| | Baseline | Before | After |
|---|---|---|---|
| Image size | 3,017 MB | 596 MB | **561 MB** |
| Download size (gzip, about) | 785 MB | 137 MB | **133 MB** |
| Build with no cache | 111.5 s | 73.2 s | **67.4–70.0 s** |

From the baseline to now, the image is 5.4 times smaller, and a new server
downloads 652 MB less.

### Rebuilds with the cache

| Change | App inside `/opt/venv` (before) | App in `/opt/app` (after) |
|---|---|---|
| Server code only | 14.1–15.1 s | **3.4–4.5 s** |
| Client code only | 5.9–6.4 s | 5.5–6.6 s |
| Nothing | 0.6 s | 0.7 s |
| New layer after a server code change | 291 MB (about 100 MB compressed) | **2.5 MB (0.9 MB compressed)** |

Each code change was measured three times. The server code rebuild is faster
because the 291 MB environment layer is no longer written again. A server
that updates to a new commit then downloads 0.9 MB, not about 100 MB.

### Cold start

The time from `docker run` to the first `200` answer from `/health`, five
runs each:

| | Baseline | After |
|---|---|---|
| New volume (the database is created) | 1.30–1.75 s | 1.52–2.04 s |
| Existing volume | 1.31–1.83 s | 1.56–1.79 s |

Both start in about 1.5 to 2 seconds, so the smaller image does not cost start
time. The baseline is a little faster because it has no entry script: the
script checks the owner of the volume's files before the server starts. The baseline also keeps its database outside the volume, so in
its second row the database is created again too.

### Memory and CPU

| | No limit (4 CPUs) | `--memory=1g --cpus=1` |
|---|---|---|
| Idle, librarian off | 79 MiB | |
| Indexing 3 books: time | 188 s | 671 s |
| Indexing 3 books: peak memory | 712 MiB | 719 MiB |
| Out-of-memory kill | no | no |
| 5 minutes after the last use (model unloaded) | 111 MiB | 106 MiB |

The model was already on the volume, as it is after its first download.
