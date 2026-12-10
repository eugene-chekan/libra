# Adding many books at once

**Status:** built.

## Why

The Add Book window takes one EPUB at a time. After each upload it shows a form
to check that book. Two cases make this slow:

- importing an existing collection into the app, often dozens of files;
- adding a whole book series.

The goal is to drop many EPUBs in one go, see what happened to each one, and
optionally put them all on one shelf.

## Goals, non-goals, anti-goals

- **Goal:** choose or drop many EPUBs in the Add Book window, and add them all.
- **Goal:** one row for each file, with what happened to it.
- **Goal:** an optional shelf for the whole batch.
- **Non-goal:** a check-each-book form during a batch. The user fixes a book
  later, from its own page.
- **Non-goal:** any server change.
- **Anti-goal:** one bad file stops the rest of the batch.
- **Anti-goal:** the one-file flow gets worse. With one file, the window works
  as it does today.

## Approaches

- **A. The client sends the files one by one to `POST /books/upload`, and
  shows a list of results.** Picked. No server change. Each file succeeds or
  fails on its own, and the list shows progress file by file.
- **B. Like A, then the form for each new book, one at a time.** Dropped. For
  30 books it brings back the slow part this feature removes.
- **C. One request with all the files.** Dropped. A large request can go over
  the upload size limit (413), it gives no progress for each file, and it needs
  new rules for a batch where only some files succeed.

The user picked A, with the optional shelf.

## The design

**Choosing files.** The file input gets `multiple`. A drop takes every file,
not only the first one.

**One file** goes to today's flow: upload, then the check-it form.

**Two or more files** go to a new list step:

```
Add Book
  Shelf: [ No shelf  v ]

  dune.epub               Added — Dune            (link)
  dune-messiah.epub       Already in your library  (link)
  children.epub           Adding…
  notes.pdf               Waiting
                                           [ Done ]
```

- The client uploads the files **one at a time**, in the order given. One at a
  time keeps the order stable, and does not flood a small home server.
- Each row shows the file name and one status:
  - *Waiting*;
  - *Adding…*;
  - *Added*, with the book's title and a link to its page;
  - *Already in your library*, with a link to the book the library has (the
    409 answer carries its `book_id`);
  - the error message, for 413, 415, 422 or any other failure (from
    `messageFor`).
- The client does not check file types itself. The server answers 415 for a
  file that is not an EPUB, and the row shows that. The rule lives in one place.
- **Shelf.** A select above the list lists the user's own shelves (those with
  `editable`), and "No shelf" by default. Each book added in this batch goes
  onto the chosen shelf right after its upload, with
  `PUT /books/{id}/state {shelf_id}`. Changing the choice moves the books this
  batch has already added. Books that were *already in your library* are never
  moved: they are not part of this batch.
- If the shelf write fails, the row says the book was added but not put on the
  shelf, with the error message.
- **Done** closes the window. Closing the window (Done, the X, or Escape) while
  files are still waiting stops the queue: the file being uploaded finishes,
  and the rest are not sent. Books already added stay.

## Left to the builder

- The names and the split of components and hooks.
- The exact text of each status, within the meanings above.
- How the list scrolls when there are many rows.
- Tests: component tests with `FakeLibraApi` for the mixed results, the shelf
  choice before and after books are added, and closing mid-queue; one e2e test
  that adds two real EPUBs.
