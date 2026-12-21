# The libra API

The HTTP API that the web client uses. For running the server, see
[self-hosting.md](self-hosting.md).

**Every endpoint lives under `/api`.** That keeps them apart from the web
client's own URLs, which are real paths rather than `#` fragments — without the
prefix, reloading the client at `/shelves` would ask this server for `/shelves`
and get the shelf list as JSON instead of the app.

`/health` is the one exception and stays at the root: it is a liveness check
for whatever watches the process, not something the client calls, and probes
expect to find it there.

All endpoints except `/health` and `POST /api/auth/login` require a session. See
[Accounts](#accounts) below.

## Books, shelves, tags and notes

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
[`docs/specs/batched-add.md`](specs/batched-add.md).

**The librarian answers, but it does not think yet.** Each reader has one
conversation, created on first access. `POST /api/conversations/{id}/messages`
saves the question, then streams the reply back as Server-Sent Events — a
long-lived HTTP response that sends text in pieces as it is produced, so the
client can show words as they arrive. The reply itself is canned text from
`app/librarian.py`. Phase 3 replaces that one module with the real agent; the
endpoint, the storage and the streaming stay as they are.

## Accounts

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/login` | Exchange credentials for a session cookie |
| `POST` | `/api/auth/logout` | Revoke the current session |
| `GET` | `/api/auth/me` | The current user |
| `GET` | `/api/users` | List accounts (admin) |
| `POST` | `/api/users` | Create an account (admin) |
| `GET` | `/api/users/me/reading` | The caller's own numbers: books finished, books being read, notes |
| `PATCH` | `/api/users/{id}` | Update a profile; admin to change `is_admin` or edit another user |
| `DELETE` | `/api/users/{id}` | Delete an account and everything private to it (admin) |

**A new password for your own account needs `current_password` too**, so an open
session alone cannot take the account over. A wrong one is a `422`, and it
counts towards the sign-in limit. An admin sets another user's password without
it. Every new password ends the account's other sessions.

**Deleting an account keeps their books.** A shared catalog should not lose
volumes because a household member left, so uploads survive with
`uploaded_by` nulled while shelves, personal tags, reading state, notes and
sessions are removed. Their public shelves vanish for everyone — the visible
consequence, accepted rather than overlooked. An admin cannot delete their own
account, which is also why an instance can never be left with no administrator.

Every other endpoint requires a session. Reading the catalog and uploading to
it are open to any user; **editing shared book metadata and deleting books
are admin-only**, because both change what everyone sees.

## Instance settings

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/settings` | The instance settings (admin) |
| `PATCH` | `/api/settings` | Change some of them (admin) |
| `POST` | `/api/settings/test-email` | Send a test email with the mail account in use (admin) |

## Events log

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/events` | What happened here, newest first, 50 at a time (admin) |

Each item has a `kind`, an `actor` (a username, or `null` when nobody was signed
in), a `subject` (the book's title, the username or the file name) and
`created_at`. `next_before` is `null` on the last page; otherwise pass it back as
`?before=` for the older events.

## Send to Kindle

Books are sent as EPUB with no conversion: Send to Kindle accepts EPUB
directly. `GET /api/auth/me` returns `kindle_sender`, the address to approve, so
you never have to go looking for it.

`POST /api/books/{id}/send-to-kindle` responds `202`, not `200`, and reports
`attempted_at` rather than `sent_at`. Handing the message to the mail server
is the last thing libra can observe.
