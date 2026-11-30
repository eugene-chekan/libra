# Spec: Librarian Search (Phase 2, part 2)

**Status:** Approved 2026-11-30. The author's answers are written in below. Due for the pre-defense demo on
6 January.

This spec turns the sketch in
[phase-2-plan.md](phase-2-plan.md#part-2--the-librarian-panel-sketch) into a
plan. The panel itself, its layout and its message types are in
[librarian-panel.md](librarian-panel.md) and do not change here.

## What it does

Today `generate_reply` in `backend/app/librarian.py` returns canned text.
After this work:

1. A reader types a question in the panel.
2. The server searches the chunks of every indexed book.
3. The reply shows the 3 best passages. Each one names its book and chapter,
   quotes a short excerpt, and links to the book.

The reply does not write an answer in its own words. Written answers come after
the diploma.

## What the experiment says

From the main run `2026-11-27-main` (415 questions), recall@10:

| Method | All | Fiction | Non-fiction |
|---|---|---|---|
| `bm25+dense` | 0.860 | 0.841 | 0.879 |
| `bm25` | 0.843 | 0.865 | 0.821 |
| `dense` | 0.747 | 0.688 | 0.807 |
| `dense+descriptors` | 0.718 | 0.673 | 0.763 |
| `descriptors` | 0.414 | 0.346 | 0.483 |

Descriptors did not help (H1), and lost clearly to `bm25+dense` (H2). So the
librarian does not use descriptors. That removes the DeepSeek API, the
descriptor table and its migration from part 2.

## Decisions

### 1. The method

**Decision: `bm25+dense`, as a setting. `bm25` is the fallback.**

- `bm25+dense` has the best score overall, and the plan says the method is the
  experiment's winner.
- `bm25` alone is close: 0.843 overall, and better on fiction (0.865). It needs
  no embedding model, no vectors and no extra CPU work.
- So the method is a setting, `librarian_method`, with `bm25+dense` as its
  default. When the model cannot be loaded, search uses `bm25` and the status
  line says so.

### 2. Turning the librarian on

**Decision (author, 2026-11-30): the librarian works, and indexes, only when
it is activated and connected.**

- **Activated:** an admin turns the librarian on in the admin panel. It is off
  in a new installation. The setting is stored on the server, not in the
  browser.
- **Connected:** an LLM is set in the settings: its model name and its API
  key (today `deepseek_model` and `deepseek_api_key` in
  `backend/app/config.py`). Part 2 does not call the LLM yet: search finds the
  passages without it. The LLM writes answers after the diploma, so the
  librarian waits until that will work.
- **Ready:** activated and connected, and the embedding model is on disk.
  Turning the librarian on starts the model download (decision 4).
- Until the librarian is ready, nothing is indexed, and the panel says why
  instead of searching.
- Turning it off stops new indexing. The chunks already stored stay, so turning
  it on again does not start from zero.

**Settings (author, 2026-11-30): only the small part of #110 that the
librarian needs is built now.** That is a `setting` table with the librarian's
on/off switch, the LLM model name and the LLM API key, and their place on the
admin page. It follows #110's plan, so the rest of #110 builds on it later:

- The API key is a secret. It is stored, but no endpoint and no log ever shows
  it again, the same rule as `smtp_password` (`SMTP_PASSWORD` in
  `tests/conftest.py`).
- When a value is set both in the environment and in the table, the
  environment wins. An admin who set it in the environment meant it.
- Everything else in #110 (the SMTP settings, the size limits, a second
  database) waits.

### 3. When a book is indexed

**Decision: right after upload, in the background, while the librarian is on.
Plus indexing of every book that is not indexed yet.**

- After `POST /books/upload` stores a book, and the librarian is on and
  connected, a background task chunks it, and stores its chunks, their
  full-text entries and their vectors. The upload answers at once and does not
  wait for this.
- When the librarian is turned on, or becomes connected, it indexes every book
  that is not indexed yet, one at a time.
- The book keeps an index state: `pending`, `indexed` or `failed`. A failed
  book keeps its reason, for the admin.
- `python -m app.cli index-library` does the same from the command line, for
  example to retry a failed book after a fix.
- Search only sees indexed books.
- A book that is deleted loses its chunks with it.

Indexing is not free: the model reads every chunk of the book. That cost is
why it runs in the background, not in the upload request. It must be measured
on one book before the work is planned in detail.

### 4. The model file

**Decision (author, 2026-11-30): downloaded on first use, not inside the
image.**

The embedding model (`BAAI/bge-base-en-v1.5`) is a 0.21 GB file.

- **Inside the image:** the image is 0.21 GB larger. Search works at once, with
  no network. The model files are the same on `amd64` and `arm64`.
- **Downloaded on first use into the data volume:** the image stays small. But
  the first search after a fresh install waits for the download, and it fails
  without network. A container on a locked-down network never gets search.

So the image stays small. "First use" is the moment an admin turns the
librarian on: the server downloads the model into `model_cache_dir`, in the
data volume, so it survives a new image. Until the download ends, the
librarian is not connected (decision 2), and the admin panel shows the
download as the first step of the progress (decision 6). If the download
fails, the admin panel shows the reason and a button to try again.

For the demo on 6 January, the librarian should be turned on before the demo,
so the model is already on disk.

### 5. What a reply holds

**Decision: a list of up to 3 citations.**

- Each citation has `book_id`, `title`, `chapter_title` and `excerpt`.
- The excerpt is the start of the chunk, cut at a word end, about 300
  characters.
- A message stored today holds one `citation`. The client reads that as a
  list of one, so old conversations still show.
- The text of the reply is fixed, for example "Here are the passages that
  match your question." When nothing is found, it says so.
- A citation links to the book's page, as it does today
  ([librarian-panel.md](librarian-panel.md#citations-navigate-underneath)).

### 6. Indexing progress

**Decision (author, 2026-11-30): the full progress is in the admin panel. The
librarian panel shows only what a reader needs.**

- **Admin panel:** the librarian's state (off, no LLM set, downloading the model,
  indexing, ready, failed), the model download, and the books: how many are
  indexed, the book being indexed now, and each failed book with its reason.
- **Librarian panel:** one short line. For example "Indexing your library: 12
  of 40 books ready. Answers come from those 12 for now." When the librarian is
  off, it says that an admin can turn it on. When all books are ready, the line
  goes away.
- Both read the same state from the server, so they never disagree.

### 7. Who sees what

No filter by user. Every user sees every book
([architecture.md](../architecture.md), Non-goals). Conversations are already
kept per user.

## Where the code goes

All on `main`. Nothing comes from `diploma/experiment`. `main` already has
the chunker and BM25, dense and RRF search (#163).

| Place | Change |
|---|---|
| `backend/rag/index.py` | Index one library `Book`. Today `index_books` takes corpus books and checks them against `corpus-stats.csv`; a library book has no such check. |
| `backend/app/models.py` + an Alembic migration | The book's index state and its failure reason, and the librarian's on/off setting. |
| `backend/app/routers/` | The admin's on/off switch, the progress for the admin panel, and the short state for the librarian panel. |
| `backend/app/library.py` | Start indexing after an upload. Orchestration belongs here, not in the router ([layering.md](layering.md)). |
| `backend/app/librarian.py` | `generate_reply` calls `rag.search.search` and yields up to 3 citations. The router and the stream event types stay. |
| `backend/app/config.py` | `librarian_method`. |
| `backend/app/cli.py` | `index-library`. |
| `web/` | `MessageBubble` shows up to 3 quoted passages, and the stub badge goes. The admin panel gets the librarian switch and the progress. The librarian panel gets the short state line. |

## Things to watch

- **The vector index lives in memory.** `VectorIndex` loads every vector once.
  A book indexed later must reach it: reload the index after each book is
  indexed, or load it for each search. Measure before choosing.
- **One process indexes at a time.** Two uploads at once must not index the
  same book twice. The unique key on `(book_id, chunker_version, position)`
  already refuses a second copy of a chunk.
- **The chunker is frozen at version 1** for the experiment. The library uses
  the same version, so a passage the experiment measured is the passage the
  librarian shows.

## Tests

- A reply quotes the best 3 chunks of a known question, with book, chapter and
  excerpt (a fake embedder, as in the `rag` tests).
- A book that is not indexed yet is not searched, and the state line counts
  it.
- While the librarian is off, an upload indexes nothing and the panel says the
  librarian is off.
- Turning the librarian on downloads the model (a fake download in tests), then
  indexes the books that are not indexed.
- The admin panel and the librarian panel show the same count.
- When the model cannot load, search falls back to `bm25` and says so.
- An old message with one `citation` still shows in the client.
- The upload answers before indexing ends, and the book becomes `indexed`.
- e2e: ask a question in the panel, and see a quoted passage that links to its
  book.
