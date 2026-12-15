# libra

A local-first, self-hosted personal ebook library manager — simpler in scope
than Calibre-web, built around Kindle delivery workflows — with a RAG-backed
AI "librarian" agent that can answer questions about and across your library.

This is also a Bachelor's diploma project (6-month build window), so code
quality, structure, and testability are treated as first-class concerns.

## Status

**Phase 1 — Backend core: complete.** A FastAPI backend with EPUB upload and
metadata extraction, Alembic migrations, multi-user accounts with password
auth, per-user reading state, shelves, tags, search, cover art, and Kindle
delivery over SMTP.

**Phase 4 — Web client: complete (version 0.2.0, 2026-09-11).** A TypeScript
and React client, served by the same server as the API: the library grid,
book details with covers, shelves, tags, uploads, notes, an in-browser EPUB
reader that also works on a phone, the librarian chat screen against a stubbed
service, and an admin page for users and maintenance.

Next: the RAG pipeline (Phase 2), then the librarian agent (Phase 3). The
client was deliberately built first. Format conversion was deferred out of
Phase 1 — see [docs/specs/phase-1-plan.md](docs/specs/phase-1-plan.md) for
that decision and [docs/architecture.md](docs/architecture.md) for the roadmap.

### API

**Every endpoint lives under `/api`.** That keeps them apart from the web
client's own URLs, which are real paths rather than `#` fragments — without the
prefix, reloading the client at `/shelves` would ask this server for `/shelves`
and get the shelf list as JSON instead of the app.

`/health` is the one exception and stays at the root: it is a liveness check
for whatever watches the process, not something the client calls, and probes
expect to find it there.

All endpoints except `/health` and `POST /api/auth/login` require a session —
see [Accounts and login](#accounts-and-login).

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/books/upload` | Upload an EPUB; metadata is parsed from the file |
| `POST` | `/api/books` | Create a book row from supplied metadata |
| `GET` | `/api/books` | Search books: `?q=`, `?tags=`, `?shelf_id=`, `?sort=` |
| `GET` | `/api/books/{id}` | Fetch one book |
| `GET` | `/api/books/{id}/cover` | The cover image, read from the EPUB |
| `GET` | `/api/books/{id}/file` | Download the stored EPUB |
| `GET` | `/api/shelves` | Your shelves in order, plus others' public ones |
| `POST` | `/api/shelves` | Create a shelf |
| `PATCH` | `/api/shelves/{id}` | Rename a shelf or publish it (owner) |
| `DELETE` | `/api/shelves/{id}` | Delete it; `?reassign_to=` moves its books first |
| `PUT` | `/api/shelves/order` | Reorder your shelves from a complete list |
| `GET` | `/api/tags` | Global tags plus your own |
| `POST` | `/api/tags` | Create a tag; `?make_global=true` is admin-only |
| `PATCH` | `/api/tags/{id}` | Rename a tag |
| `DELETE` | `/api/tags/{id}` | Delete it and remove it from every book |
| `PUT` | `/api/books/{id}/state` | Set your own rating, progress and shelf |
| `GET` | `/api/books/{id}/notes` | Your own notes on a book, newest first |
| `POST` | `/api/books/{id}/notes` | Add a note or highlight |
| `PATCH` | `/api/notes/{id}` | Edit a note's text or page |
| `DELETE` | `/api/notes/{id}` | Delete a note |
| `POST` | `/api/books/{id}/send-to-kindle` | Email the book to your own Kindle |
| `PATCH` | `/api/books/{id}` | Correct a book's shared metadata (admin) |
| `DELETE` | `/api/books/{id}` | Delete a book and its stored file (admin) |
| `GET` | `/api/conversations/mine` | Your one librarian conversation and its messages |
| `POST` | `/api/conversations/{id}/messages` | Ask the librarian; the reply streams back |

`GET /api/books` returns `{"items": [...], "total": N}` — an envelope rather than
a bare list, so adding pagination later cannot change the shape under a
client. Filters: `q` matches title or author case-insensitively, `tags` takes
a comma-separated list of ids, `shelf_id` narrows to one shelf, and `sort` is
`title` (default) or `added`. **Tag filters OR each other** — a book matches
if it carries any one of them — and **`q` ANDs against that result**.
Filtering by a tag or shelf you cannot see is a `404`, not an empty list.

Tags come in two kinds. **Global** tags are curated by an admin and seen by
everyone — "Sci-Fi" is a fact about the book the household should agree on.
**Personal** tags belong to one reader and are invisible to the rest;
"read-before-the-trip" is nobody else's business. Both go on a book through
`tag_ids` on `PUT /api/books/{id}/state`, and who may set what differs: a
reader sets their own personal tags, and an admin may set global ones as well,
because curating the shared vocabulary is what makes a global tag worth having.
A reader who names a global tag is refused (`403`).

**That write replaces exactly what the caller may set.** A reader's write
leaves the book's global tags alone; an admin's replaces those too, so a global
tag can come off a book as well as go on.

**A tag name may not contain a space** (`422`). The client's search box reads
`#tag` tokens and splits the text on spaces, so a tag called "lent out" could
be created and then never searched for: `#lent` matches nothing, and `out`
becomes a title search. Use a hyphen — "lent-out". Shelf names are unaffected,
because a shelf is never typed into that box.

**`GET /api/books/{id}/file` serves the stored EPUB as an attachment**, for
reading on a Kindle, in KOReader, or wherever else you keep books. The offered
filename is rebuilt from the book's title and author rather than echoed from
whatever the uploader called the file: stored names are UUIDs precisely so a
client-supplied string never touches the filesystem, and it should not come
back out in a response header either. An in-browser reader is planned
alongside this, not instead of it — downloading a book you own stays a
first-class action.

**Notes and highlights are private**, including from an admin. The catalog is
shared and the book's existence is public, but what someone wrote in the
margin is not, so another reader's note is a `404` rather than a `403` — a
"forbidden" would confirm it exists. `page` is optional, since a reflowable
EPUB has no pages to cite; sending `{"page": null}` clears one, while omitting
the field leaves it alone.

Shelves belong to readers and are private by default. Making one public lets
others read it — including your progress on the books it holds — but never
write to it. A book sits on at most one of *your* shelves; two people can
file the same book differently.

The catalog is shared; reading state is not. `GET /api/books` and
`GET /api/books/{id}` return each book with the *calling user's* rating and
progress merged in, defaulting to unrated and unstarted for a book they have
never opened. Two people can be at different points in the same book.

`year`, `blurb` and `pages` are parsed from the EPUB when it declares them —
and left blank when it does not, rather than estimated. `schema:numberOfPages`
is rare in practice, so `pages` is mostly a field an admin fills in via
`PATCH`.

Uploading is the primary path: `POST /api/books/upload` validates the EPUB, pulls
title/author/language/publisher/subjects out of its OPF package document, and
stores the file under a generated name. Missing metadata falls back to the
filename and `"Unknown"` rather than failing the upload, and `PATCH` is there
to fix whatever the parser guessed wrong.

The Add Book window takes many EPUBs at once. It uploads them one at a time,
shows what happened to each file, and can put them all on one shelf. See
[`docs/specs/batched-add.md`](docs/specs/batched-add.md).

**The librarian answers, but it does not think yet.** Each reader has one
conversation, created on first access. `POST /api/conversations/{id}/messages`
saves the question, then streams the reply back as Server-Sent Events — a
long-lived HTTP response that sends text in pieces as it is produced, so the
client can show words as they arrive. The reply itself is canned text from
`app/librarian.py`. Phase 3 replaces that one module with the real agent; the
endpoint, the storage and the streaming stay as they are.

### Configuration

Settings are read from the environment with a `LIBRA_` prefix (or a `.env`
file in `backend/`):

| Variable | Default | Purpose |
|---|---|---|
| `LIBRA_DATABASE_URL` | `sqlite:///./libra.db` | Database connection |
| `LIBRA_LIBRARY_DIR` | `./library` | Where ebook files are stored |
| `LIBRA_MAX_UPLOAD_BYTES` | `104857600` (100 MB) | Upload size ceiling |
| `LIBRA_AUTO_UPGRADE_DB` | `true` | Apply pending migrations on startup |
| `LIBRA_LOG_LEVEL` | `INFO` | Level for the app's own logs; uvicorn's request logging is separate |
| `LIBRA_LOG_FORMAT` | `text` | `json` for one JSON object per log line; the Docker image sets it |
| `LIBRA_CORS_ORIGINS` | `[]` | Browser origins allowed to call the API, as JSON |
| `LIBRA_SESSION_TTL_DAYS` | `14` | How long a login lasts |
| `LIBRA_SESSION_COOKIE_SECURE` | `false` | Set `true` when serving over HTTPS |
| `LIBRA_SMTP_HOST` | — | Mail server for Kindle delivery; unset disables the feature |
| `LIBRA_SMTP_PORT` | `587` | Mail server port |
| `LIBRA_SMTP_USERNAME` | — | Mail account username |
| `LIBRA_SMTP_PASSWORD` | — | Mail account password — environment only, never commit it |
| `LIBRA_SMTP_FROM` | — | Sender address; **every user must approve this one** |
| `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES` | `52428800` (50 MB) | Amazon's attachment ceiling |

## Project structure

```
libra/
├── web/                   # the client: TypeScript, React, Vite (Phase 4)
├── backend/
│   ├── app/              # FastAPI app: routes, models, config
│   ├── rag/              # ingestion, chunking, embeddings, retrieval (Phase 2)
│   ├── agent/             # librarian agent + tools (Phase 3)
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile     # builds from the repository root; see .dockerignore
├── docs/
│   ├── architecture.md
│   ├── evaluation.md
│   └── specs/             # per-feature design docs and the Phase 1 plan
├── scripts/
│   └── run.sh             # build both halves and serve them on one origin
├── docker-compose.yml     # the one container; see docs/containers.md
├── .env.example           # the variables compose and the server read
└── .github/workflows/
    ├── ci.yml
    └── release.yml    # image to GHCR + GitHub Release on a version bump
```

## Setup

### Running the whole thing

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/) and Node 22+. From the
repository root:

```bash
scripts/run.sh
```

On PowerShell 7 or newer, `scripts\run.ps1` does the same thing with native
switches — `-SkipWeb`, `-Scratch`, `-Port` — and writes to the same directories,
so the two can be used interchangeably on one machine.

That builds the client, builds a wheel with the client inside it, and installs
the libraries from `backend/uv.lock` and then the wheel into a throwaway
environment. It applies migrations, creates an admin account if the
installation has none, and serves everything on port 8000:

```
    this machine   http://localhost:8000
    other devices  http://192.168.1.6:8000
```

**Both halves share one origin**, and that is what makes the second line work.
The client asks whichever host served the page for its data, so any device on
the network can open the app as it is — no rebuild per address, no CORS
allowlist to maintain, one port to open. Serving the client separately would
mean compiling the server's address into it and rebuilding whenever that
address changed.

The script is safe to re-run: `--skip-web` reuses the last client build, `PORT`
moves the port, and the database and books live in `.run/data/`, untouched by
rebuilds.

For anything exploratory — trying a change, showing the app to someone, filling
it with throwaway books — use `scripts/run.sh --scratch`. That keeps its data
in `.run/scratch/` and wipes it on every run, so a clean slate never means
deleting a real library.

### Backend only

The API runs perfectly well on its own — useful while working on it.

```bash
cd backend
uv sync --all-groups
uv run uvicorn app.main:app --reload
```

The API is served at `http://localhost:8000`; interactive docs at
`http://localhost:8000/docs`. With no client build present it simply serves no
UI, which is not an error.

### Accounts and login

One instance serves a household. The book catalog is shared; reading state,
and later shelves and personal tags, belong to individual users.

There is **no open registration endpoint** — on a self-hosted server reachable
from the network, the first stranger to find one would own the library. The
first account is created from a shell on the host:

```bash
cd backend
uv run python -m app.cli create-admin --username yourname
```

It prompts for a password (or reads `LIBRA_ADMIN_PASSWORD`, for scripted
setup) and runs any pending migrations first, so it works on a fresh install
with no database yet. That admin then creates everyone else via
`POST /api/users`.

Logging in sets an httpOnly `SameSite=Lax` session cookie. Sessions live in
the database, so logging out revokes them server-side rather than merely
clearing the browser's copy.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/login` | Exchange credentials for a session cookie |
| `POST` | `/api/auth/logout` | Revoke the current session |
| `GET` | `/api/auth/me` | The current user |
| `GET` | `/api/users` | List accounts (admin) |
| `POST` | `/api/users` | Create an account (admin) |
| `PATCH` | `/api/users/{id}` | Update a profile; admin to change `is_admin` or edit another user |
| `DELETE` | `/api/users/{id}` | Delete an account and everything private to it (admin) |

**Deleting an account keeps their books.** A shared catalog should not lose
volumes because a household member left, so uploads survive with
`uploaded_by` nulled while shelves, personal tags, reading state, notes and
sessions are removed. Their public shelves vanish for everyone — the visible
consequence, accepted rather than overlooked. An admin cannot delete their own
account, which is also why an instance can never be left with no administrator.

Every other endpoint requires a session. Reading the catalog and uploading to
it are open to any user; **editing shared book metadata and deleting books
are admin-only**, because both change what everyone sees.

**Serving over HTTPS?** Set `LIBRA_SESSION_COOKIE_SECURE=true`. It defaults
to `false` because the common deployment is plain HTTP on a home LAN, where a
secure-only cookie would never be sent and login would appear to fail
silently.

**Browser client on another origin?** Set `LIBRA_CORS_ORIGINS` to a JSON list,
e.g. `'["http://localhost:8080"]'`. Cookie auth requires credentialed CORS,
which the spec forbids combining with a `*` origin — so origins have to be
enumerated and there is no permissive default.

### Instance settings

A few settings live in the database, not in the environment: whether the
librarian is on, the LLM model name, the LLM API key, how many passages a
librarian reply shows (`librarian_passages`, 1 to 10, 3 by default), and how
it searches (`librarian_method`: `bm25+dense` by default, `bm25` or `dense`). The first start
writes their defaults. After that, an admin changes them on the admin page or
from a shell on the host:

```bash
cd backend
uv run python -m app.cli settings show
uv run python -m app.cli settings set librarian_enabled true
uv run python -m app.cli settings set llm_api_key
```

The API key is asked for with a hidden prompt (or read from standard input),
never taken as an argument, so it does not stay in the shell history. No
endpoint and no log line shows it again: `GET /api/settings` says only
whether it is set. The key is not encrypted in the database, so a backup of
the database file holds it. Keep backups as safe as the key.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/settings` | The instance settings (admin) |
| `PATCH` | `/api/settings` | Change some of them (admin) |
| `GET` | `/api/settings/librarian` | The indexing progress: state, counts, the book in hand, the model error, every failed book (admin) |
| `POST` | `/api/settings/librarian/retry` | Try the model download and the failed books again (admin) |
| `GET` | `/api/librarian/status` | The librarian's state and counts, for the panel (any reader) |

Once the librarian is on and an LLM is set, the library's books are indexed
for its search. From a shell on the host:

```bash
cd backend
uv run python -m app.cli index-library
uv run python -m app.cli index-library --retry-failed
```

The server does the same by itself, in the background: when an admin turns
the librarian on, after each upload, and when it starts. The command is for
doing it by hand, for example to retry a failed book. It indexes every book not
indexed yet, one at a time, and downloads the embedding model first if it is
not on disk. A book that cannot be indexed (no
text, or a broken file) keeps its reason and is skipped next time, unless
`--retry-failed` is given.

### Logs

Written to stdout under the `libra.*` namespace, alongside uvicorn's own
request logging. Read them with `docker compose logs -f` or journald. There
are no log files to rotate.

**Two formats.** `LIBRA_LOG_FORMAT=text` (the default) writes one readable
line per record. `LIBRA_LOG_FORMAT=json` writes one JSON object per line, for
a log collector: `time`, `level`, `logger`, `message`, the event's own fields,
and `exception` with the traceback when there is one. The Docker image uses
`json`.

**In the Docker image, uvicorn's lines are JSON too.** The image starts
uvicorn with `--log-config /app/uvicorn-log.json`
([`backend/uvicorn-log.json`](backend/uvicorn-log.json)), so its start and
stop lines and its request log use the same formatter, on stdout. Nothing goes
to stderr. A host such as Railway files every plain line on stderr as an
error, whatever its level.

```json
{"time": "2026-11-24T20:13:45.715+00:00", "level": "INFO", "logger": "libra.routers.books", "message": "anna added the book 1", "event": "book_uploaded", "book_id": 1, "by_user_id": 1}
```

**What is logged.**

- Key events, at INFO, each with an `event` name: `sign_in`, `sign_out`,
  `user_created`, `user_updated`, `user_deleted`, `book_uploaded`,
  `book_updated`, `book_deleted`, `book_sent_to_kindle`,
  `librarian_question`, `sessions_pruned`, `database_vacuumed`,
  `orphan_deleted`.
- An error that no route handled, at ERROR, with its traceback
  (`unhandled_error`). The client gets only "The server ran into a problem."
- The places where the app carries on after something went wrong: a stored
  file that could not be deleted, a commit falling back from a rename to a
  copy, an orphaned file cleaned up after a failed insert, a rejected login,
  and a schema upgrade applying on startup.

**What is never logged:** a password, a session token, the text of a note or
of a question to the librarian, or a Kindle address. A changed account logs
the names of the changed fields, never their values.

Set `LIBRA_LOG_LEVEL=DEBUG` for more, `WARNING` for less. It governs only the
app's own loggers; uvicorn's access log is configured by uvicorn.

### Database migrations

The schema is owned by [Alembic](https://alembic.sqlalchemy.org/). The app
applies pending migrations on startup, so a normal upgrade needs no action —
pull the new version and start it.

To run them yourself (or if you set `LIBRA_AUTO_UPGRADE_DB=false` to make
migrations a separate deploy step):

```bash
cd backend
uv run alembic upgrade head
```

After changing a model, generate the matching revision and read it before
committing — autogenerate is a good first draft, not a finished one:

```bash
uv run alembic revision --autogenerate -m "what changed"
```

`uv run pytest tests/test_migrations.py` fails if a model has drifted ahead
of the migrations, so a forgotten revision is caught locally rather than as
a runtime error later.

> **Upgrading a database created before Alembic was introduced?** It already
> has a `book` table, so the baseline revision would fail trying to create
> one. Mark it as current instead of running it — once, then upgrade
> normally from then on:
>
> ```bash
> uv run alembic stamp 45e89aabeb7c
> ```

### Kindle delivery

Setup has two halves: SMTP is configured **once for the whole server**, and
then **each user approves the sender address on their own Amazon account**.
libra cannot do the second half for anyone — Amazon exposes no API for it.

**1. Configure SMTP (server admin, once)**

Set the `LIBRA_SMTP_*` variables above. Use a dedicated mailbox rather than a
personal one: the address becomes something every user has to approve, and a
dedicated account's app password is easy to revoke without disrupting anything
else.

**2. Approve the sender address (each user, once)**

Amazon accepts personal documents only from addresses on your approved list:

1. Sign in to Amazon → **Account & Lists → Manage Your Content and Devices →
   Preferences → Personal Document Settings** (the exact path moves
   occasionally).
2. Under **Approved Personal Document E-mail List**, add the address in
   `LIBRA_SMTP_FROM`.
3. On the same page, find your device's own **`@kindle.com` address** and set
   it as your Kindle address in libra.

> **Mail from an unapproved address is silently discarded.** No bounce, no
> error, no notification — Amazon simply drops it. libra can only report that
> its mail server accepted the message, never that a Kindle received it. If
> sends look successful but nothing arrives on the device, an unapproved
> sender address is almost always the reason.

Books are sent as EPUB with no conversion: Send to Kindle accepts EPUB
directly. `GET /api/auth/me` returns `kindle_sender`, the address to approve, so
you never have to go looking for it.

Amazon's attachment ceiling (~50 MB) is lower than libra's upload ceiling
(100 MB), so a very large book can be stored but not emailed — and the check
runs against the *encoded* size, since base64 inflates an attachment by about
a third. A 45 MB book is roughly 60 MB on the wire.

`POST /api/books/{id}/send-to-kindle` responds `202`, not `200`, and reports
`attempted_at` rather than `sent_at`. Handing the message to the mail server
is the last thing libra can observe.

### Running with Docker

The image holds the API and the web client, so it works like `scripts/run.sh`:
one port, one address. Everything about the image and the container (what is
in them, the variables, the architecture, what the machine needs, and the
measured numbers) is in [`docs/containers.md`](docs/containers.md).

The diploma build is on the `dev` branch, and these steps are for it. You need
Docker Engine with Compose 2.24 or newer.

```bash
git clone https://github.com/eugene-chekan/libra.git
cd libra
git checkout dev
cp .env.example .env
```

Open `.env` and set `LIBRA_ADMIN_PASSWORD`: the first start then creates the
admin `admin` with that password. `LIBRA_IMAGE_TAG` is already set to the
version of this checkout; compose refuses to start without it. `.env` is in `.gitignore`, so the password
never reaches the repository. Then build the image from this checkout and
start it in the background:

```bash
docker compose up --build -d
```

Open `http://localhost:8000` and sign in. Check that the container is running.
After about 30 s, the first health check has run and it shows `(healthy)`:

```bash
docker compose ps
```

```bash
curl http://localhost:8000/health
```

The second command answers `{"status":"ok","version":"0.3.0.dev…",...}`,
with the version in `backend/pyproject.toml`.

- **Logs:** `docker compose logs -f`, one JSON object per line.
- **Stop:** `docker compose down`. The database, the books and the model stay
  in the `libra_data` volume. `docker compose down -v` deletes the volume too.
- **No admin yet?** Leave `LIBRA_ADMIN_PASSWORD` empty and create one by hand.
  It asks for the password:

  ```bash
  docker compose exec libra python -m app.cli create-admin --username yourname
  ```

- **The librarian:** an admin turns it on, and sets the LLM API key, on the
  Librarian page of the admin panel. The first time, the server downloads its
  model (0.21 GB) from Hugging Face into the volume.
- **The published image instead of a build:** `docker compose up -d` without
  `--build` pulls `ghcr.io/eugene-chekan/libra-experimental` with the tag in
  `LIBRA_IMAGE_TAG`. It is built for `linux/amd64` and `linux/arm64` on every
  merge into `dev`. The version tag, such as `0.3.0.dev10`, never moves to a
  later build. To update, set the newer version in `.env` and run
  `docker compose up -d` again. Releases from `main` are
  `ghcr.io/eugene-chekan/libra`, and how they are made is in
  [`docs/architecture.md`](docs/architecture.md#version-numbers).

The container runs as the user `libra`, not as `root`, and so does
`docker compose exec`. A volume from an older release, which `root` wrote, is
refused with a message. Repair it once, then start as usual:

```bash
docker compose run --rm --user root libra true
```

Why, and the one case where the entry script runs as root (Railway), is in
[docs/containers.md, Not root](docs/containers.md#not-root).

#### Where each requirement is

| Requirement | Where it is | How to check |
|---|---|---|
| A Dockerfile for each service | [`backend/Dockerfile`](backend/Dockerfile). libra is one service; [why](docs/containers.md#one-service) | `docker build -f backend/Dockerfile -t libra .` |
| `.dockerignore` | [`.dockerignore`](.dockerignore) | The build context is small: the first build line `transferring context` shows a few MB |
| `docker-compose.yml` | [`docker-compose.yml`](docker-compose.yml) | `docker compose config` prints it with the values filled in |
| `.env.example` | [`.env.example`](.env.example) | `cp .env.example .env` then `docker compose config --quiet` prints nothing |
| No keys or passwords in the repository | `.gitignore` has `.env`; every secret in `.env.example` is empty; the LLM key is stored in the database | `git ls-files \| grep '^\.env'` lists only `.env.example` |
| Each image: purpose, base and why, size, optimizations | [docs/containers.md, The image](docs/containers.md#the-image) | `docker compose images` shows the size |
| Each container: role, ports, volumes, variables, health check, limits | [docs/containers.md, The container](docs/containers.md#the-container) | `docker inspect libra-libra-1` |
| Health check | `HEALTHCHECK` in [`backend/Dockerfile`](backend/Dockerfile) | `docker compose ps` shows `(healthy)` after about 30 s |
| Limits | `deploy.resources` in [`docker-compose.yml`](docker-compose.yml) | `docker stats libra-libra-1` shows the memory limit (2 GiB) |
| Not running as root | `USER libra` in [`backend/Dockerfile`](backend/Dockerfile); [`backend/docker-entrypoint.sh`](backend/docker-entrypoint.sh) | `docker compose exec libra id -un` and `docker compose exec libra stat -c %U /proc/1` both print `libra` |
| Pinned versions | Base images by digest in [`backend/Dockerfile`](backend/Dockerfile); `uv.lock`; a required `LIBRA_IMAGE_TAG`, set in [`.env.example`](.env.example) to the version; [why](docs/containers.md#pinned-versions) | `docker compose config` with no `.env` fails on `LIBRA_IMAGE_TAG` |
| Known vulnerabilities | Trivy in the `docker` job of [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | The step "Scan the image for known vulnerabilities" lists them |
| A clean stop | [docs/containers.md, Stopping](docs/containers.md#stopping) | `docker compose stop`, then `docker compose logs` ends with `indexing_stopped` |
| List of environment variables | [docs/containers.md, Environment variables](docs/containers.md#environment-variables) | Compare with [`.env.example`](.env.example) |
| Architecture scheme | [docs/containers.md, Architecture](docs/containers.md#architecture) | GitHub draws the diagrams |
| Minimum RAM and CPU | [docs/containers.md, Requirements](docs/containers.md#requirements) | `docker stats` while the librarian indexes |
| Metrics: build time, sizes before and after, cold start | [docs/containers.md, Metrics](docs/containers.md#metrics) | `scripts/container-metrics.sh --baseline` measures them again |
| The image is checked on every pull request | The `docker` job in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | The job's steps on any pull request |

### Deploying to Railway

The public demo runs on [Railway](https://railway.com), built from this
repository. Every push to `main` builds and deploys it again, after CI passes.
The settings live in the Railway dashboard, not in a file: Railway has
deprecated its `railway.json`.

1. **New project → Deploy from GitHub repo →** `eugene-chekan/libra`, branch
   `main`.
2. **Variables** of the service:

   | Variable | Value | Why |
   |---|---|---|
   | `RAILWAY_DOCKERFILE_PATH` | `backend/Dockerfile` | The Dockerfile is not at the root |
   | `PORT` | `8000` | Railway checks health on `PORT`; the app listens on 8000 |
   | `LIBRA_DATABASE_URL` | `sqlite:////app/data/libra.db` | The database on the volume |
   | `LIBRA_LIBRARY_DIR` | `/app/data/library` | The books on the same volume |
   | `LIBRA_SESSION_COOKIE_SECURE` | `true` | Railway serves HTTPS |
   | `LIBRA_ADMIN_PASSWORD` | a password you choose | Makes the first admin, `admin`, on the first start |
   | `RAILWAY_RUN_UID` | `0` | Railway mounts the volume as root. This starts the container as root, so the entry script can give the volume to `libra`; the server still runs as `libra`. See [Not root](docs/containers.md#not-root) |

3. **Volume →** mount path `/app/data`. Without it, every deploy starts with an
   empty library.
4. **Settings → Deploy:** healthcheck path `/health`. Turn on **Wait for CI**,
   so a commit that fails CI is never deployed.
5. **Settings → Networking → Generate domain**, on port `8000`.

The image runs the migrations when it starts, so a deploy needs no other step.
Keep `LIBRA_ADMIN_PASSWORD` in Railway's variables only, never in the
repository.

#### The dev environment

The diploma work lives on the branch `dev` (see CLAUDE.md). A second Railway
environment, `dev`, runs it, next to `production`:

1. In the project's environment menu: **New Environment → Duplicate**
   `production`, named `dev`. It copies the service and its variables. Its
   volume starts empty: `dev` never shares a database with production,
   because `dev` has migrations that `main` does not.
2. In `dev`, the service's **Settings → Source:** branch `dev`.
3. Set a different `LIBRA_ADMIN_PASSWORD` in the `dev` variables.
4. **Settings → Networking → Generate domain**, on port `8000`.

A push to `dev` runs CI and publishes the `libra-experimental` image
(`.github/workflows/experimental.yml`); with **Wait for CI** on, Railway
deploys it after that. Only `main` makes real releases.

### Tests and lint

```bash
cd backend
uv run pytest
uv run ruff check .
```

`uv run pytest --cov` also measures how much of `app` and `rag` the tests run, and fails
below 90%. CI runs it that way. On 2026-11-24 it was 97%.

### Git hooks

A [pre-commit](https://pre-commit.com) config mirrors the CI checks locally:
lint/format run on every commit. On push, the backend tests run when the pushed
commits change Python code, and the client tests run when they change the
client. So a broken branch never leaves the machine, and a push of only docs
or a version number does not wait for the tests. One-time setup:

```bash
uv tool install pre-commit
pre-commit install --hook-type pre-commit --hook-type pre-push
```

To run everything on demand without committing:

```bash
pre-commit run --all-files
```

## Conventions

- Python 3.12+, type hints everywhere
- `ruff` for lint/format, `uv` for package management
- [Conventional commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `chore:`, `docs:`, `test:`)
- Small, tested functions — this needs to hold up to diploma committee scrutiny

## License

MIT — see [LICENSE](LICENSE).
