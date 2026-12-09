# Spec: Librarian Search (Phase 2, part 2)

**Status:** Approved 2026-11-30; the author's answers are written in below.
Built on `dev` on 2026-12-02, in five steps: the settings (#219, also on
`main`), indexing (#220, #222), the replies (#223) and the admin page (#224).
The minimum score for a reply came after, in #237, and the link from a
passage to the reader in #260. The method picker, `dense+descriptors` and
"New chat" came on 2026-12-09 (decision 8).
Due for the pre-defense demo on 6 January.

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
- Built 2026-12-02, at the author's request: an admin sees and changes it on
  the admin page (Search method) or with `settings set librarian_method`. The
  choices are `bm25+dense`, `bm25` and `dense`. The descriptor methods are not
  offered: they need LLM descriptors for every library book. (Changed on
  2026-12-09 for the demo: `dense+descriptors` is offered, see decision 8.) The reply's
  summary names the method that ran, for example "Searched 12 of 40 books ·
  bm25+dense".

### 2. Turning the librarian on

**Decision (author, 2026-11-30): the librarian works, and indexes, only when
it is activated and connected.**

- **Activated:** an admin turns the librarian on in the admin panel. It is off
  in a new installation. The setting is stored on the server, not in the
  browser.
- **Connected:** an LLM is set in the settings: its model name and its API
  key (see "Settings" below). Part 2 does not call the LLM yet: search finds the
  passages without it. The LLM writes answers after the diploma, so the
  librarian waits until that will work.
- **Ready:** activated and connected, and the embedding model is on disk.
  Turning the librarian on starts the model download (decision 4).
- Until the librarian is ready, nothing is indexed, and the panel says why
  instead of searching.
- Turning it off stops new indexing. The chunks already stored stay, so turning
  it on again does not start from zero.

**Settings (author, 2026-11-30): only the small part of #110 that the
librarian needs is built now.** That is a `setting` table with three values:
the librarian's on/off switch, the LLM model name and the LLM API key.

**Where they live (author, 2026-11-30): in the database only.**

- On the first start, the server writes a default for each value that is not
  in the table yet: the librarian off, the model name `deepseek-v4-pro`, and no
  API key.
- After that, only two places change them: the Settings tab on the admin page,
  and a CLI command, for example
  `python -m app.cli settings set librarian_enabled true`.
- No environment variable sets them, so there is no rule for "the environment
  and the table disagree". The settings that the server needs before the
  database opens (`database_url`, `library_dir`, `log_level` and the like)
  stay in the environment, as #110 says.

**The API key is a secret.** Keeping it in the database is as safe as keeping
it in the environment, if these rules hold:

- No endpoint ever sends the key back. The Settings tab shows only "set" or
  "not set", and a field to replace it. The same rule as `smtp_password`
  (`SMTP_PASSWORD` in `tests/conftest.py`).
- No log line holds the key.
- The CLI reads the key from a hidden prompt or from standard input, never
  from a command argument. An argument can be seen in the shell history and
  in the process list.
- Only an admin can change any setting.
- The key is not encrypted in the database. To encrypt it, the server would
  need a second key, and that key would have to live in the environment or a
  file next to the database, so it would add little. What this means for the
  admin: a copy of the database file holds the key, so a backup must be kept
  as safe as the key itself. The admin page says this next to the field.

The rest of #110 (the SMTP settings, the size limits, a second database)
waits. It can use the same table and the same rules later.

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

**The model is in memory only while it is used (2026-12-03).** The loaded model
holds about 0.6 GB, and on Railway memory is paid for even while nobody asks
anything. So the server unloads the model, and the passage vectors, after 5
minutes unused (`IDLE_SECONDS` in `rag/indexer.py`). Then it asks the C library
to give the freed memory back to the system (`malloc_trim`). Without that step
the process stays at about 0.6 GB.

Measured with the real model on 3 books:

| | Process memory | Time |
|---|---|---|
| Model loaded, after indexing | 739 MB | |
| Model unloaded | 143 MB | |
| First question after the unload | 730 MB | 0.67 s |
| Next question | 730 MB | 0.07 s |

The model loads again for the next question, or when a new book waits to be
indexed. The librarian stays `ready` while the model is unloaded: the state
`downloading` means that the model has not loaded once since the server
started. At start, the server loads the model once to check that it works,
and unloads it 5 minutes later.

**The vectors are read in batches (2026-12-09).** On the dev server, one search
on the Experiment page took memory from 1.6 GB to 2.29 GB. The descriptor
matrix of the 40 test books is only 222 MB (75,752 vectors of 768 numbers).
The loaders read every row first, so about 150,000 small objects lived at
once. glibc keeps the memory of small objects after they are freed, and keeps
a separate pool for each thread. So a load on a new request thread added the
same garbage again. Now `VectorIndex.load` and `DescriptorIndex.load` read
`LOAD_BATCH` (1,000) rows at a time, in `rag/search.py`.

Measured on Linux (WSL) with the real model and the experiment database:

| | Before | After |
|---|---|---|
| Model, vectors and descriptor index loaded | 1,465 MB | 1,020 MB |
| The index loaded again on a new thread | 1,927 MB | 1,040 MB |
| After the idle unload and `malloc_trim` | 188 MB | 177 MB |

**The unload also drops the file cache (2026-12-09).** After the batched
loading, Railway still showed about 1 GB after the idle unload. That was not
the process. Linux keeps the pages of files it has read in its file cache, and
it counts that cache as the container's memory. A search reads the model
(0.21 GB) and the database (0.36 GB on the 40 test books). So `unload_if_idle`
in `rag/indexer.py` now asks the system to drop the pages of the database file
and of every file in the model cache (`posix_fadvise` with
`POSIX_FADV_DONTNEED`). The next search reads them from disk again; it loads
the model again at that moment anyway. Windows and macOS have no such call,
and nothing is done there.

Measured in the real image (Docker 29.10.1, the `libra` user, no network), with
the experiment database and the model on a volume:

| | Without the drop | With the drop |
|---|---|---|
| After the startup check's unload | 300 MB (208 MB file cache) | 92 MB |
| One Experiment search, six methods | 1,518 MB | 1,513 MB |
| After that search's unload | 669 MB (571 MB file cache) | 106 MB |

### 5. What a reply holds

**Decision: a list of citations, as many as an admin sets (author,
2026-12-02).** The setting `librarian_passages` is 3 by default, and 1 to 10.

- Search ranks at the experiment's depth (100), then keeps the first
  `librarian_passages`, so `bm25+dense` fuses the same lists the experiment
  measured.
- Dense search always returns its nearest passages. So the reply shows none
  when the best passage scores below `librarian_min_score` (0.529): the
  cosine between the question and its nearest passage, by the embedding
  model. The score was measured on the experiment's questions (#237,
  [experiment/no-answer/README.md](../../experiment/no-answer/README.md)). It
  keeps 95% of the answerable questions and refuses 37 of 40 that no book
  answers. Word search alone, when the model is not loaded, has no such score
  and shows what it finds.
- Each citation has `book_id`, `title`, `chapter_title`, `spine_index` and
  `excerpt`. `spine_index` is the chunk's spine item, counting from zero; the
  reader and the chunker count the spine the same way. A reply stored before
  #260 has no `spine_index`.
- The excerpt is the start of the chunk, cut at a word end, about 300
  characters.
- A reply is stored with `meta["citations"]`, a list. A message stored
  before holds one `citation`. The client reads that as a list of one, so old
  conversations still show.
- The text of the reply is fixed, for example "Here are the passages that
  match your question." When nothing is found, it says so.
- The book's title links to the book's page, as it did before
  ([librarian-panel.md](librarian-panel.md#citations-navigate-underneath)).
- The chapter links to the reader at that spine item:
  `/books/{id}/read?chapter={spine_index}` (US-4.2, #260). It is the chapter,
  not the passage: the chunker stores no place inside a chapter. The reader
  opens there instead of the saved place, and keeps the saved place as its
  way back ("Back to where you were"). Pages turned before that are not
  saved, so the place where the reader stopped is never lost. The reader
  fills the window, so a click on the chapter link closes the panel. The
  reader's own **Ask the librarian** button opens the panel over the book
  (#278). A reply with no `spine_index` shows the chapter as plain text.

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

### 8. The method picker and "New chat"

**Decision (author, 2026-12-09): for the pre-defense demo only.** The author
expects the librarian to change a lot after the defense, so this is the
simplest version that shows the experiment's methods in the panel.

- **`dense+descriptors` is a method again.** It is the supervisor's method
  (H1, H2). An admin can pick it on the admin page, and a reader can pick it
  in the panel. It is offered only while an LLM API key is stored.
- **Each question costs one LLM call.** The server asks the LLM for the
  question's descriptors, with the experiment's prompt
  (`app/live_descriptors.py`, shared with the experiment page). It keeps the
  last 256 answers, so the same question asked again makes no new call. The
  call comes after the minimum-score check, so a question about nothing in
  the library costs no call.
- **Only the 40 experiment books have chunk descriptors.** They come from
  `rag import-descriptors`. A library book without descriptors is still
  found, but only by the `dense` half of the fusion.
- **It falls back to `dense`** when no book has descriptors or the LLM gives
  none. The summary says why, for example "Searched 40 of 40 books · dense
  (the LLM could not be reached (ConnectError))".
- **The panel has a "Search" pick list.** It lists the methods in
  `GET /librarian/status` (`methods`) and starts at the admin's method
  (`default_method`). The browser remembers the reader's pick
  (`libra.librarian.method` in `localStorage`). A remembered pick that is no
  longer offered gives way to the admin's method. The message carries the
  pick as `method`. A method that is not offered gets a 422, and the question
  is not stored.
- **"New chat"** calls `POST /conversations`, which makes a new, empty
  conversation. `GET /conversations/mine` returns the newest one from then on.
  The old conversations stay in the database, and nothing shows them. The
  button is off while a reply streams, and while the chat is empty.

## Where the code goes

All on `dev`, which deploys to the Railway dev environment (see CLAUDE.md,
decided 2026-12-02). The instance settings (#219) are on `main` too. `dev`
already has the chunker and BM25, dense and RRF search (#163).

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

- **The vector index lives in memory.** `VectorIndex` loads every vector once,
  and loads them again after a book is indexed or deleted. It is dropped with
  the model when the model is unloaded (decision 4).
- **Embed a few passages at a time.** fastembed's default batch of 256 made
  indexing use about 12 GB. `EMBED_BATCH` is 4, and indexing uses under 1 GB.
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
- A question whose best passage scores below the minimum gets no passage.
- An old message with one `citation` still shows in the client.
- The upload answers before indexing ends, and the book becomes `indexed`.
- e2e: ask a question in the panel, and see a quoted passage that links to its
  book.
