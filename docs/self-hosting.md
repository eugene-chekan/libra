# Self-hosting libra

How to run libra, set it up, and keep it running. For how to use the app, see the
[user guide](user-guide.md). For the HTTP API, see [api.md](api.md).

## Running the whole thing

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

## Running with Docker

The image holds the API and the web client, so it works like `scripts/run.sh`:
one port, one address.

```bash
docker compose -f scripts/docker-compose.yml up --build
```

`--build` builds the image from this checkout. Open `http://localhost:8000`. The
database and the books live in the `libra_data` volume, so they survive
restarts and rebuilds.

The container runs as the user `libra`, not as `root`, and so does
`docker compose exec`. A volume from an older release, which `root` wrote, is
refused with a message. Repair it once, then start as usual:

```bash
docker compose -f scripts/docker-compose.yml run --rm --user root backend true
```

Started as `root`, the image gives every file in the volume to `libra`, and
then the server runs as `libra` anyway.

**Create the first account.** Unlike `run.sh`, the image does not make one
unless you ask. Run this once. It asks for a password:

```bash
docker compose -f scripts/docker-compose.yml exec backend python -m app.cli create-admin --username yourname
```

Or set `LIBRA_ADMIN_PASSWORD` (and, if you like, `LIBRA_ADMIN_USERNAME`, which
is `admin` by default) for the container. Its first start then makes that admin.
Once any account exists, the variable does nothing. This is for a host where you
cannot run a command inside the container, such as Railway.

**Run a published release instead of building.** Each release is pushed to
`ghcr.io/eugene-chekan/libra` for `linux/amd64` and `linux/arm64`, so a
Raspberry Pi or a NAS can run it. The tags are `0.2.4` (exactly that release),
`0.2` (the newest patch of it) and `latest`. Compose pulls the image when it is
not on the machine yet:

```bash
LIBRA_VERSION=0.2.4 docker compose -f scripts/docker-compose.yml up -d
```

Pin a version rather than using `latest`. To upgrade, back up the volume, change
`LIBRA_VERSION`, then run `docker compose -f scripts/docker-compose.yml pull`
and `up -d` again. The app applies migrations when it starts, and an older image
may not run on a newer database, so keep the backup until the new one works.

How a release is made is in
[`docs/architecture.md`](architecture.md#version-numbers).

## Deploying to Railway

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
   | `LIBRA_CLIENT_IP_HEADER` | `CF-Connecting-IP` | Only when Cloudflare is in front, as on `mylibra.net`: the visitor's real address |
   | `LIBRA_PROXY_SECRET` | a long random value | Only when Cloudflare is in front. **Make the Cloudflare rule first**, see [Refusing requests that go around the proxy](#refusing-requests-that-go-around-the-proxy) |
   | `LIBRA_ADMIN_PASSWORD` | a password you choose | Makes the first admin, `admin`, on the first start |
   | `RAILWAY_RUN_UID` | `0` | Railway mounts the volume as root. This starts the container as root, so the entry script can give the volume to `libra`; the server still runs as `libra` |

3. **Volume →** mount path `/app/data`. Without it, every deploy starts with an
   empty library.
4. **Settings → Deploy:** healthcheck path `/health`. Turn on **Wait for CI**,
   so a commit that fails CI is never deployed.
5. **Settings → Networking → Generate domain**, on port `8000`.

The image runs the migrations when it starts, so a deploy needs no other step.
Keep `LIBRA_ADMIN_PASSWORD` in Railway's variables only, never in the
repository.

### The dev environment

The diploma work lives on the branch `dev` (see [`CLAUDE.md`](../CLAUDE.md)). A second Railway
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

## First account and security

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

**Somebody forgot their password?** Another admin sets a new one on
**Admin → Users**. If the only admin forgot theirs, set it from a shell on the
host:

```bash
cd backend
uv run python -m app.cli reset-password --username yourname
```

In Docker:

```bash
docker compose -f scripts/docker-compose.yml exec backend python -m app.cli reset-password --username yourname
```

It asks for the new password twice, or reads it from standard input in a script.
It does not read `LIBRA_ADMIN_PASSWORD`. It works for any account, and signs that
account out on every device. If too many wrong passwords were tried just before,
the server still refuses sign-ins for up to 15 minutes; a restart clears that.

Logging in sets an httpOnly `SameSite=Lax` session cookie. Sessions live in
the database, so logging out revokes them server-side rather than merely
clearing the browser's copy.

**Serving over HTTPS?** Set `LIBRA_SESSION_COOKIE_SECURE=true`. It defaults
to `false` because the common deployment is plain HTTP on a home LAN, where a
secure-only cookie would never be sent and login would appear to fail
silently.

**Browser client on another origin?** Set `LIBRA_CORS_ORIGINS` to a JSON list,
e.g. `'["http://localhost:8080"]'`. Cookie auth requires credentialed CORS,
which the spec forbids combining with a `*` origin — so origins have to be
enumerated and there is no permissive default.

**Behind a proxy such as Cloudflare?** Set `LIBRA_CLIENT_IP_HEADER` to the
header the proxy writes the visitor's address in: `CF-Connecting-IP` for
Cloudflare. Without it, every request seems to come from the proxy. Then the
log cannot tell visitors apart, and the sign-in limit counts them all as one.
Any visitor can send that header, so set it only when every request passes
through the proxy, or together with `LIBRA_PROXY_SECRET` (next section).

### Refusing requests that go around the proxy

A visitor can send a request to your host directly, and not through
Cloudflare. Such a request skips Cloudflare's limits and can carry a false
address. `LIBRA_PROXY_SECRET` stops this. Cloudflare adds a secret header to
every request, and the server answers `403` to a request without it. Only
`/health` answers without the secret, so the host's health check still works.

With no proxy in front, leave it unset. Then nothing is checked.

Do the steps in this order. If the variable comes first, the whole site
answers `403` until the rule exists.

1. Make a long random value, for example with `openssl rand -hex 32`. Keep it
   out of the repository.
2. In Cloudflare, open the domain, then **Rules → Overview → Create rule →
   Request Header Transform Rule**. Apply it to **all incoming requests**.
   Choose **Set static**, header name `X-Libra-Proxy-Secret`, and the random
   value. Deploy it.
3. On the server, set `LIBRA_PROXY_SECRET` to the same value and restart.
4. Check it: the site opens as usual. The host's own address, such as
   `<name>.up.railway.app`, answers `403`.

To turn the check off, remove the variable and restart.

**The sign-in limit.** After 10 failed sign-ins from one address, or 20 for
one username from any address, the server refuses sign-ins for 15 minutes and
answers `429`. The counts live in memory, so a restart clears them.

## Configuration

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
| `LIBRA_SESSION_COOKIE_SECURE` | `false` | Set `true` when serving over HTTPS. It also turns on HSTS, which tells browsers to use HTTPS only |
| `LIBRA_CLIENT_IP_HEADER` | — | The header a proxy in front puts the visitor's address in, such as `CF-Connecting-IP`. Set it only behind that proxy |
| `LIBRA_PROXY_SECRET` | — | The value the proxy sends in `X-Libra-Proxy-Secret`. When set, a request without it gets `403`, except `/health`; never commit it |
| `LIBRA_API_DOCS` | `false` | `true` serves the API docs at `/docs`, `/redoc` and `/openapi.json` |
| `LIBRA_SMTP_HOST` | — | Mail server for Kindle delivery. Each `LIBRA_SMTP_*` value is used only when the admin page saves none for that field |
| `LIBRA_SMTP_PORT` | `587` | Mail server port |
| `LIBRA_SMTP_USERNAME` | — | Mail account username |
| `LIBRA_SMTP_PASSWORD` | — | Mail account password; never commit it |
| `LIBRA_SMTP_FROM` | — | Sender address; **every user must approve this one** |
| `LIBRA_SMTP_STARTTLS` | `true` | Upgrade the connection to TLS before the login |
| `LIBRA_SMTP_TIMEOUT_SECONDS` | `30` | How long to wait for the mail server, or for Resend |
| `LIBRA_EMAIL_PROVIDER` | `smtp` | How to send email: `smtp`, or `resend` (Resend's web API, for hosts that block SMTP) |
| `LIBRA_RESEND_API_KEY` | — | Resend API key; never commit it |
| `LIBRA_RESEND_FROM` | — | Resend sender address, on a domain verified in Resend; **every user must approve this one** |
| `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES` | `52428800` (50 MB) | Amazon's attachment ceiling |

## Instance settings

A few settings live in the database, not in the environment: whether the
librarian is on, the LLM model name, the LLM API key, and the mail account for
Kindle delivery (`smtp_host`, `smtp_port`, `smtp_username`, `smtp_password`,
`smtp_from`, `smtp_starttls`). The first start writes their defaults. After
that, an admin changes them on the admin page (**Admin → Settings**) or from a
shell on the host:

```bash
cd backend
uv run python -m app.cli settings show
uv run python -m app.cli settings set librarian_enabled true
uv run python -m app.cli settings set llm_api_key
uv run python -m app.cli settings set smtp_password
```

A secret (the API key, the mail password) is asked for with a hidden prompt
(or read from standard input), never taken as an argument, so it does not
stay in the shell history. No endpoint and no log line shows it again:
`GET /api/settings` says only whether it is set. A secret is not encrypted in
the database, so a backup of the database file holds it. Keep backups as safe
as the secret.

The endpoints behind the Settings tab are in [api.md](api.md#instance-settings).

## Kindle delivery

Setup has two halves: email is configured **once for the whole server**, and
then **each user approves the sender address on their own Amazon account**.
libra cannot do the second half for anyone — Amazon exposes no API for it.

**1. Configure email (server admin, once)**

libra sends email in one of two ways. Pick it under **Send with** on
**Admin → Settings**, or with `LIBRA_EMAIL_PROVIDER`:

- **SMTP**, a mail server, such as a Gmail account with an app password.
- **Resend**, a web service that sends email over HTTPS. Use it when your
  host blocks SMTP: Railway does on its Free, Trial and Hobby plans. Resend
  needs a domain you own. Add the domain in Resend, copy the DNS records it
  gives into your DNS provider, and make an API key that can only send. Then
  pick **Resend** on the admin page, paste the key, and set a sender on that
  domain, such as `libra@example.com`. Full detail is in
  [`docs/specs/resend-email.md`](specs/resend-email.md).

The rest of this step describes the SMTP fields. The Resend fields follow the
same rules. There are two ways, and they can be mixed:

- **On the admin page.** Open **Admin → Settings**, fill in the mail server,
  port, username, password and sender address, and press **Save**. Then
  press **Send test email** to check the account. This needs no restart.
- **With the environment.** Set the `LIBRA_SMTP_*` variables above and
  restart. This is how Docker and Railway installs set it up before this page
  existed, and it keeps working.

Each field is chosen on its own. A field saved on the admin page wins, and a
field not saved there takes its `LIBRA_SMTP_*` value. For example, you can
keep the password in `LIBRA_SMTP_PASSWORD` and set only the server on the
page. The page shows each value in use and where it comes from. It never
shows a password, only whether one is set. **Use environment** beside a
saved field removes it, so that field takes its `LIBRA_SMTP_*` value again.
Full detail is in [`docs/specs/smtp-settings.md`](specs/smtp-settings.md).

Use a dedicated mailbox rather than a personal one: the address becomes
something every user has to approve, and a dedicated account's app password
is easy to revoke without disrupting anything else.

**2. Approve the sender address (each user, once)**

Each reader adds the sender address to their approved list on Amazon, and sets their own
`@kindle.com` address in libra. The [user guide](user-guide.md#send-to-kindle) walks them through
it. libra shows each reader the sender address on their **Profile** page.

> **Mail from an unapproved address is silently discarded.** No bounce, no
> error, no notification — Amazon simply drops it. libra can only report that
> its mail server accepted the message, never that a Kindle received it. If
> sends look successful but nothing arrives on the device, an unapproved
> sender address is almost always the reason.

Amazon's attachment ceiling (~50 MB) is lower than libra's upload ceiling
(100 MB), so a very large book can be stored but not emailed — and the check
runs against the *encoded* size, since base64 inflates an attachment by about
a third. A 45 MB book is roughly 60 MB on the wire.

## Logs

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
([`backend/uvicorn-log.json`](../backend/uvicorn-log.json)), so its start and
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

Admins also see an events log in the app, under **Admin → Events**. It is
separate from these lines: it is a table in the database, and each entry is
deleted after 90 days. It stores no network address. After a failed sign-in it
stores the username only if that account exists, because people sometimes type
their password there.

**What is never logged:** a password, a session token, the text of a note or
of a question to the librarian, or a Kindle address. A changed account logs
the names of the changed fields, never their values.

Set `LIBRA_LOG_LEVEL=DEBUG` for more, `WARNING` for less. It governs only the
app's own loggers; uvicorn's access log is configured by uvicorn.

## Database migrations

The schema is owned by [Alembic](https://alembic.sqlalchemy.org/). The app
applies pending migrations on startup, so a normal upgrade needs no action —
pull the new version and start it.

To run them yourself (or if you set `LIBRA_AUTO_UPGRADE_DB=false` to make
migrations a separate deploy step):

```bash
cd backend
uv run alembic upgrade head
```

> **Upgrading a database created before Alembic was introduced?** It already
> has a `book` table, so the baseline revision would fail trying to create
> one. Mark it as current instead of running it — once, then upgrade
> normally from then on:
>
> ```bash
> uv run alembic stamp 45e89aabeb7c
> ```
