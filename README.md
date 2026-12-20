# libra

A self-hosted ebook library for a household or a small group, built around reading on a Kindle.
Everyone shares one catalog of EPUB books; shelves, ratings, progress and notes are each reader's
own. It runs as one server with a web client, in a browser on a computer or a phone, and can email
any book to a Kindle.

This is also a Bachelor's diploma project, so code quality, structure and testability are treated
as first-class concerns.

## Documentation

| Document | For whom |
|---|---|
| [User guide](docs/user-guide.md) | People who use the app. The app shows it too, under **Help** |
| [Self-hosting](docs/self-hosting.md) | Whoever installs and runs a server: setup, Docker, Railway, settings, email, logs |
| [API](docs/api.md) | Anyone calling the HTTP API |
| [Architecture](docs/architecture.md) | The design, the roadmap and the release process |
| [Specs](docs/specs/) | One design document for each feature |

## Status

- **Phase 1, the backend core:** done, except format conversion, which waits until after Phase 2.
- **Phase 4, the web client:** done. Version `0.2.0` was the first release with it.
- **Phase 2, retrieval:** in progress on the `dev` branch. It compares three ways to find the
  passage that answers a question in a book. See [the Phase 2 plan](docs/specs/phase-2-plan.md).
- **Phase 3, the librarian agent:** after the diploma. Until then the **Librarian** panel answers
  with placeholder text.

`main` is the product, and each version on it is a release. See
[the roadmap](docs/architecture.md) for the whole plan.

## Quick start

With Python 3.12+, [uv](https://docs.astral.sh/uv/) and Node 22+, from the repository root:

```bash
scripts/run.sh             # or scripts\run.ps1 on PowerShell 7+
```

It builds the client and the server, creates an admin account the first time, and serves the app
on port 8000. Add `--scratch` (`-Scratch`) for a throwaway instance that is wiped on every run.

With Docker:

```bash
docker compose -f scripts/docker-compose.yml up --build
```

Then create the first account. Both ways, and Railway, are in
[Self-hosting](docs/self-hosting.md).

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
│   ├── user-guide.md      # also shown in the app, under Help
│   ├── self-hosting.md
│   ├── api.md
│   ├── architecture.md
│   ├── evaluation.md
│   └── specs/             # per-feature design docs and the Phase 1 plan
├── scripts/
│   ├── run.sh             # build both halves and serve them on one origin
│   └── docker-compose.yml
└── .github/workflows/
    ├── ci.yml
    └── release.yml    # image to GHCR + GitHub Release on a version bump
```

## Development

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
- Small, tested functions — this needs to hold up to diploma committee scrutiny

## License

MIT — see [LICENSE](LICENSE).
