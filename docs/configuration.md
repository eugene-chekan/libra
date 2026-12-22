# Settings

Every setting of a libra server, and what you need to run it in your own way. A normal
[install](self-hosting.md) needs none of this.

## How to change a setting

Settings are environment variables, values that a program gets when it starts. Their names begin
with `LIBRA_`.

- **Docker:** add a line under `environment:` in `compose.yaml`, then run `docker compose up -d`.
- **Railway:** add it under **Variables** and deploy.
- **From source:** set it in the shell, or in a file named `.env` in `backend/`.

## All settings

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

The Docker image also reads `LIBRA_ADMIN_PASSWORD` and `LIBRA_ADMIN_USERNAME` (default `admin`). Its
first start makes that admin. Once any account exists, they do nothing.

## Settings in the app

Some settings live in the database, and an admin changes them under **Admin → Settings**: the email
account for Send to Kindle, whether the librarian is on, and the model and key it uses. They need
no restart.

For email, each field is chosen on its own. A value saved on that page wins, and a field not saved
there takes its environment variable. **Use environment** beside a field removes the saved value.

The same settings can be changed in a terminal:

```bash
docker compose exec libra python -m app.cli settings show
docker compose exec libra python -m app.cli settings set librarian_enabled true
docker compose exec libra python -m app.cli settings set smtp_password
```

A secret, such as a password or a key, is asked for and never shown again. It is **not encrypted**
in the database, so keep a backup as safe as the secret itself.

## Behind your own HTTPS server

If a proxy such as Caddy, nginx or Cloudflare stands in front of libra:

- Set `LIBRA_SESSION_COOKIE_SECURE=true` when visitors use HTTPS. Do not set it for plain HTTP: the
  browser then never sends the sign-in cookie, and nobody can sign in.
- Set `LIBRA_CLIENT_IP_HEADER` to the header in which the proxy puts the visitor's address. Without
  it, all visitors look like one, and they share one sign-in limit. Any visitor can send that header
  too, so set it only when every request comes through the proxy.
- Set `LIBRA_PROXY_SECRET` to refuse requests that go around the proxy. The proxy must send the same
  value in the header `X-Libra-Proxy-Secret`. Set up the proxy first, or the whole site answers
  `403`. Only `/health` answers without it. [Part 3 of the internet guide](railway.md#part-3-let-requests-in-only-through-cloudflare)
  shows this with Cloudflare.

**The sign-in limit.** After 10 failed sign-ins from one address, or 20 for one username from any
address, libra refuses sign-ins for 15 minutes and answers `429`. A restart clears the counts.

**A web client on another address** needs `LIBRA_CORS_ORIGINS`, a JSON list such as
`'["http://localhost:8080"]'`. The normal client comes from the server itself and does not need it.

## Large books

libra stores a book of up to 100 MB. Amazon accepts emails of about 50 MB, and email makes a file
about a third larger, so a book of 45 MB is already too large to send.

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

## Database updates

libra updates its database by itself when it starts. To do it as a separate step, set
`LIBRA_AUTO_UPGRADE_DB=false` and run this from `backend/`:

```bash
uv run alembic upgrade head
```
