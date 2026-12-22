<h1><img src="web/public/libra-wordmark.svg" alt="libra" height="96"></h1>

[![Release](https://img.shields.io/github/v/release/eugene-chekan/libra?label=release)](https://github.com/eugene-chekan/libra/releases/latest)
[![CI](https://github.com/eugene-chekan/libra/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/eugene-chekan/libra/actions/workflows/ci.yml?query=branch%3Amain)
[![Backend test coverage](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Feugene-chekan%2Flibra%2Fmain%2Fbackend%2Fpyproject.toml&query=%24.tool.coverage.report.fail_under&prefix=%E2%89%A5%20&suffix=%25&label=coverage&color=brightgreen)](#tests-and-lint)
[![Docker image for amd64 and arm64](https://img.shields.io/badge/docker-amd64%20%7C%20arm64-2496ED?logo=docker&logoColor=white)](https://github.com/eugene-chekan/libra/pkgs/container/libra)
[![Python version](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Feugene-chekan%2Flibra%2Fmain%2Fbackend%2Fpyproject.toml&logo=python&logoColor=white)](backend/pyproject.toml)
[![Client: TypeScript and React](https://img.shields.io/badge/client-TypeScript%20%2B%20React-3178C6?logo=react&logoColor=white)](web/README.md)
[![License: MIT](https://img.shields.io/github/license/eugene-chekan/libra)](LICENSE)

A self-hosted ebook library for a household or a small group, built around reading on a Kindle.
Everyone shares one catalog of EPUB books; shelves, ratings, progress and notes are each reader's
own. It runs as one server with a web client, in a browser on a computer or a phone, and can email
any book to a Kindle.

## Documentation

| Document | For whom |
|---|---|
| [User guide](docs/user-guide.md) | People who use the app. The app shows it too, under **Help** |
| [Install libra](docs/self-hosting.md) | Anyone who wants libra at home. It needs only Docker |
| [libra on the internet](docs/railway.md) | Anyone who wants to open libra from anywhere, with Railway, Cloudflare and Resend |
| [Settings](docs/configuration.md) | Whoever runs a server: every setting, HTTPS, logs |
| [API](docs/api.md) | Anyone calling the HTTP API |
| [Architecture](docs/architecture.md) | The design, the roadmap and the release process |
| [Specs](docs/specs/) | One design document for each feature |

## Install

You need only [Docker](https://docs.docker.com/get-started/get-docker/) and one small file. Follow
[Install libra](docs/self-hosting.md).

## Status

libra is in daily use. Every version on `main` is a
[release](https://github.com/eugene-chekan/libra/releases). The **Librarian** panel is not finished:
until it is, it answers with placeholder text.

## Project structure

```
libra/
├── web/                   # the client: TypeScript, React, Vite
├── backend/
│   ├── app/               # FastAPI app: routes, models, config
│   ├── rag/               # book search for the librarian
│   ├── agent/             # empty for now
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile         # builds from the repository root; see .dockerignore
├── docs/
│   ├── user-guide.md      # also shown in the app, under Help
│   ├── self-hosting.md    # install at home
│   ├── railway.md         # install on the internet
│   ├── configuration.md   # every setting
│   ├── api.md
│   ├── architecture.md
│   └── specs/             # one design document for each feature
├── scripts/
│   ├── run.sh             # build both halves and serve them on one origin
│   ├── run.ps1            # the same, for PowerShell
│   └── docker-compose.yml # build the image from this checkout
└── .github/workflows/
    ├── ci.yml
    └── release.yml        # image to GHCR + GitHub Release on a version bump
```

## Development

### Run it from source

With Python 3.12+, [uv](https://docs.astral.sh/uv/) and Node 22+, from the repository root:

```bash
scripts/run.sh             # or scripts\run.ps1 on PowerShell 7+
```

It builds the client and the server, creates an admin account the first time, and serves the app
on port 8000. The database and the books are in `.run/data/`, and a new build does not touch them.

| `run.sh` | `run.ps1` | What it does |
|---|---|---|
| `--skip-web` | `-SkipWeb` | Uses the last client build again |
| `--scratch` | `-Scratch` | Uses a throwaway instance in `.run/scratch/`, wiped on every run |
| `PORT=9000` before the command | `-Port 9000` | Uses another port |

The client and the API share one address, so any device on the network can open the app with no
extra settings.

To build and run the Docker image from this checkout, and then make the first account:

```bash
docker compose -f scripts/docker-compose.yml up --build
docker compose -f scripts/docker-compose.yml exec backend python -m app.cli create-admin --username yourname
```

### Backend only

```bash
cd backend
uv sync --all-groups
LIBRA_API_DOCS=true uv run uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`, and its interactive docs at `/docs`. With no client build
present it serves no pages, which is not an error. The client has its own commands, in
[`web/README.md`](web/README.md).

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


### Database migrations

After changing a model, generate the matching revision and read it before
committing — autogenerate is a good first draft, not a finished one:

```bash
uv run alembic revision --autogenerate -m "what changed"
```

`uv run pytest tests/test_migrations.py` fails if a model has drifted ahead
of the migrations, so a forgotten revision is caught locally rather than as
a runtime error later.

## Conventions

- Python 3.12+, type hints everywhere
- `ruff` for lint/format, `uv` for package management
- [Conventional commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `chore:`, `docs:`, `test:`)
- Small, tested functions

## License

MIT — see [LICENSE](LICENSE).
