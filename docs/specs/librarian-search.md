# Spec: Librarian Search (Phase 2, part 2)

**Status:** Draft, 2026-11-30. Not approved yet. Every "Decision" below is a
recommendation that waits for the author. Due for the pre-defense demo on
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

### 2. When a book is indexed

**Decision: right after upload, in the background. Plus a command for books
already in the library.**

- After `POST /books/upload` stores a book, a background task chunks it, and
  stores its chunks, their full-text entries and their vectors. The upload
  answers at once and does not wait for this.
- The book keeps an index state: `pending`, `indexed` or `failed`. A failed
  book keeps its reason, for the admin.
- `python -m app.cli index-library` indexes every book that is not indexed.
  It is for an existing installation, and for a failed book after a fix.
- Search only sees indexed books. When some books are not indexed yet, the
  status line says how many.
- A book that is deleted loses its chunks with it.

Indexing is not free: the model reads every chunk of the book. That cost is
why it runs in the background, not in the upload request. It must be measured
on one book before the work is planned in detail.

### 3. The model file in Docker

**Decision: inside the image.**

The embedding model (`BAAI/bge-base-en-v1.5`) is a 0.21 GB file.

- **Inside the image:** the image is 0.21 GB larger. Search works at once, with
  no network. The model files are the same on `amd64` and `arm64`.
- **Downloaded on first use into the data volume:** the image stays small. But
  the first search after a fresh install waits for the download, and it fails
  without network. A container on a locked-down network never gets search.

For a demo, search that always works matters more than 0.21 GB. The run
scripts (`scripts/run.sh`, `scripts/run.ps1`) download the model into
`model_cache_dir` before they start the server, so the first search does not
wait.

### 4. What a reply holds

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

### 5. Who sees what

No filter by user. Every user sees every book
([architecture.md](../architecture.md), Non-goals). Conversations are already
kept per user.

## Where the code goes

All on `main`. Nothing comes from `diploma/experiment`. `main` already has
the chunker and BM25, dense and RRF search (#163).

| Place | Change |
|---|---|
| `backend/rag/index.py` | Index one library `Book`. Today `index_books` takes corpus books and checks them against `corpus-stats.csv`; a library book has no such check. |
| `backend/app/models.py` + an Alembic migration | The book's index state and its failure reason. |
| `backend/app/library.py` | Start indexing after an upload. Orchestration belongs here, not in the router ([layering.md](layering.md)). |
| `backend/app/librarian.py` | `generate_reply` calls `rag.search.search` and yields up to 3 citations. The router and the stream event types stay. |
| `backend/app/config.py` | `librarian_method`. |
| `backend/app/cli.py` | `index-library`. |
| `backend/Dockerfile`, `scripts/run.sh`, `scripts/run.ps1` | The model file, as decision 3 says. The two scripts change together. |
| `web/` | `MessageBubble` shows up to 3 quoted passages. The stub badge goes. |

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
- A book that is not indexed yet is not searched, and the status line counts
  it.
- When the model cannot load, search falls back to `bm25` and says so.
- An old message with one `citation` still shows in the client.
- The upload answers before indexing ends, and the book becomes `indexed`.
- e2e: ask a question in the panel, and see a quoted passage that links to its
  book.

## Open questions for the author

1. Is `bm25` as a fallback, and as a setting, fine for the defense? Or should
   the librarian use only the winner?
2. Is 0.21 GB more in the image fine?
3. Should the status line name the books that are not indexed, or only count
   them?
