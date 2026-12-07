# The retrieval experiment's data

The design is in [docs/specs/phase-2-plan.md](../docs/specs/phase-2-plan.md).
Everything here goes to the branch `dev`, not to `main`.

- `protocol.md` — the experiment protocol v1, frozen on 2026-11-22 by the tag
  `experiment-protocol-v1`. Any later change is a deviation the report lists.

- `corpus.csv` — the 42 books: 20 fiction and 20 non-fiction test books, and
  2 pilot books for tuning the descriptor prompt (*Mike*, fiction, and
  *Essays* by Malatesta, non-fiction). Each row has the file name, the file's
  `sha256`, the title and author, the genre and role, and the Standard Ebooks
  link.
- `corpus-stats.csv` — what chunker version 1 makes of each book: words,
  chunks, the largest chunk in tokens, chunks under 100 words, and
  `chunks_sha256`, a hash of the book's chunk texts.
- `questions/hand.jsonl` — the 40 hand questions, one JSON line for each
  answer. See "Writing the hand questions" below.
- `pilot/` — the prompt pilot on the 2 pilot books: the questions, the logs
  of prompt v0 and v1, and `notes.md`, which compares them.

## The files

The books come from Standard Ebooks and are public domain (CC0). They were
exported once, on 2026-10-11, through libra's own API, from the author's
public shelf "Diploma experiment pick". They are not in the repository:
`experiment/files/` is git-ignored. Each file is named after its Standard
Ebooks link, for example `john-buchan_huntingtower.epub`.

Get them from the GitHub release
[`experiment-corpus-v1`](https://github.com/eugene-chekan/libra/releases/tag/experiment-corpus-v1)
and unzip `corpus-v1.zip` (sha256 `5f15b95eeda2f8f4eaf6a9e9f676b9db6131f40fa2b54411b8710f38fb02e822`)
into `experiment/files/`.

Standard Ebooks corrects its books over time, so a link can later give a
different file. `rag load-corpus` and `rag corpus-stats` refuse any file
whose `sha256` differs from `corpus.csv`.

The genre of each book was decided by hand, using the rule in the spec's
Books section. Standard Ebooks' own `z3998:fiction` and `z3998:non-fiction`
tags were not used: they are wrong for some books.

## The database

The experiment uses its own database, never a real library. From
`backend/`:

    mkdir -p ../.run/experiment
    export LIBRA_DATABASE_URL="sqlite:///../.run/experiment/libra.db"
    export LIBRA_LIBRARY_DIR="../.run/experiment/library"
    uv run python -m app.cli rag load-corpus ../experiment/corpus.csv ../experiment/files
    uv run python -m app.cli rag index ../experiment/corpus.csv --stats ../experiment/corpus-stats.csv

In PowerShell, set the two settings this way instead:

    $env:LIBRA_DATABASE_URL = "sqlite:///../.run/experiment/libra.db"
    $env:LIBRA_LIBRARY_DIR = "../.run/experiment/library"

Only the 40 test books go into it. `load-corpus` and `index` refuse a
database that holds any other book, and they check this before they migrate
anything.

`index` stores every chunk, its full-text index entry and its text vector.
It checks every book's chunks against `corpus-stats.csv` before it writes
anything, and it writes each book whole or not at all. A second run skips the
books already indexed.

`rag smoke --hand ../experiment/questions/hand.jsonl` checks that each method
finds a chunk from its own first 12 words. It is a check of the index, not a
result. It refuses to run until all 40 hand questions are written.

## The prompt pilot

The descriptor prompt is tried on the 2 pilot books first, never on a test
book. The command needs a DeepSeek API key in the setting
`LIBRA_DEEPSEEK_API_KEY`. Put it in `backend/.env`, which git ignores:

    LIBRA_DEEPSEEK_API_KEY=your-key

From `backend/`:

    uv run python -m app.cli rag pilot-describe ../experiment/corpus.csv ../experiment/files --stats ../experiment/corpus-stats.csv --out ../experiment/pilot/descriptors-v1.jsonl --sample 20 --questions ../experiment/pilot/questions.txt

It picks 20 chunks of 100 words or more from each pilot book, always the same
ones, and asks for 8 descriptors of each. Then it asks for 5 descriptors of
each line in `questions.txt`. The model sees the chunk text or the question
and nothing else: no title and no author.

Name the log after the prompt version, as above. `pilot/` holds the logs of
prompt v0 and v1, and `pilot/notes.md` compares them.

Every answer is written to the log file before the next request. So a stopped
run loses nothing, and the next run asks only for what the log does not hold.
An answer of the wrong shape is asked for again, up to 3 requests, and then
logged with the status `failed`. A refused key or an empty balance stops the
run at once.

## The full descriptor run

`rag describe` asks DeepSeek for 8 descriptors of every chunk of the 40 test
books, with the prompt version in `rag/descriptors.py`. It reads the chunks
from the experiment database, so run `index` first, with the same two
settings as in "The database" above. Run it only after the protocol is frozen,
and only off-peak. From `backend/`:

    uv run python -m app.cli rag describe ../experiment/corpus.csv --out ../experiment/descriptors.jsonl

- It sends up to 8 requests at once (`--workers`, from 1 to 8; 8 is the
  default). DeepSeek has no batch API.
- Each answer is written to the log as it arrives, so the log is not in
  chunk order. Each line names its book file and chunk position.
- A second run asks only for the chunks the log does not hold, failed answers
  included. So a stopped run goes on where it stopped.
- A refused key, an empty balance or any other failed request stops the run.
  No new request starts, and the answers of the requests already running are
  still logged. Ctrl-C does the same.
- `--limit N` asks for at most N chunks in this run.

The run writes the log only. `import-descriptors` then loads it into the
database, with the same two settings:

    uv run python -m app.cli rag import-descriptors ../experiment/corpus.csv --log ../experiment/descriptors.jsonl

- It checks each raw answer again with the current rule, not the `status`
  the run logged. So an answer that failed the old 2–6 word check, and passes
  the 1–8 word check of deviation 1, is loaded.
- It embeds each descriptor with no prefix, and stores 8 rows for each chunk.
  A chunk with no valid descriptors gets none.
- It matches every log entry to a stored chunk before it writes anything, and
  refuses a log that misses a chunk. It writes each book whole or not at all,
  and a second run skips the books already loaded.

## The question descriptors

`rag describe-questions` asks DeepSeek for 5 descriptors of every kept hand
question, with the question prompt. It needs no database. It refuses to run
until all 40 hand questions are written. From `backend/`:

    uv run python -m app.cli rag describe-questions --hand ../experiment/questions/hand.jsonl --out ../experiment/query-descriptors.jsonl

Each line of the log names the question's `id`, such as `hand-002`. Like
`describe`, it sends up to 8 requests at once (`--workers`) and asks only for
what the log does not hold yet.

After the review, add `--review ../experiment/questions/review.jsonl`: the
drafts you kept or edited are described too, with the question you kept. A
dropped draft is not described.

## Drafting the questions

`rag draft-questions` asks DeepSeek for one question about each of 400 chunks:
10 from each test book, one from each tenth of the book, never a chunk under
100 words and never a hand-set chunk. Each book gets 5 factual and 5
interpretive questions. The chunks, the prompts and the 4-word check are fixed
in protocol section 7, "The drafting procedure". With the same two settings as
in "The database", from `backend/`:

    uv run python -m app.cli rag draft-questions ../experiment/corpus.csv --hand ../experiment/questions/hand.jsonl --out ../experiment/questions/drafts.jsonl

- A question that repeats 4 words of its chunk (names left out) is asked for
  again, with a note that names the copied words: at most 3 requests.
- Up to 8 requests run at once (`--workers`), and a second run asks only for
  the drafts the log does not hold. `--limit N` asks for at most N drafts.
- It refuses to run until all 40 hand questions are written.

## Reviewing the drafts

`rag review` shows each drafted question with its chunk, its kind, its short
answer and its evidence quote, one at a time. Failed drafts are not shown. With
the same two settings as in "The database", from `backend/`:

    uv run python -m app.cli rag review ../experiment/corpus.csv --drafts ../experiment/questions/drafts.jsonl --out ../experiment/questions/review.jsonl

Then it asks `k = keep, e = edit, d = drop, q = quit:`.

- `k` keeps the draft as it is.
- `e` asks for a new question, and refuses one that repeats 4 words of the
  chunk (names left out). Enter keeps the draft's question. Then it asks for
  the kind: Enter keeps the draft's. So `e`, Enter, `i` changes only the kind.
  An edit that changes nothing is saved as a keep.
- `d` asks why. Type a rule's number, or your own words:
  1 not answerable from this chunk alone, 2 no real reader would ask it,
  3 not clear which book it is about, 4 it reuses the chunk's wording,
  5 the kind is wrong.
- `q` stops. The next run starts at the first draft not reviewed.

Keep a draft only if all five rules hold (protocol section 7). Each decision
is saved the moment you finish it. The screen shows how many kept questions
each genre and kind has so far.

As with `hand.jsonl`, run one session at a time, and edit `review.jsonl` only
when the command is not running. Commit it to `dev` after each
session. Do not run `rag evaluate` until the review is done.

## The evaluation

`rag evaluate` ranks every question's source chunk by all six methods of
protocol section 5. It reads only saved data: the database, the question
files and the two descriptor logs. It never calls the API. With the same two
settings as in "The database", from `backend/`:

    uv run python -m app.cli rag evaluate ../experiment/corpus.csv --stats ../experiment/corpus-stats.csv --hand ../experiment/questions/hand.jsonl --drafts ../experiment/questions/drafts.jsonl --review ../experiment/questions/review.jsonl --query-descriptors ../experiment/query-descriptors.jsonl --descriptors ../experiment/descriptors.jsonl --out ../experiment/runs/<run-id>

- It refuses to run until every draft that passed drafting is reviewed.
- It ranks both sets: the 40 hand questions (set `hand`) and the drafts you
  kept or edited (set `drafted`).
- It first checks that the stored chunks match `corpus-stats.csv`.
- It writes a new folder, and refuses one that exists: `ranks.csv` (the rank
  of the source chunk for each question and method, empty past 100),
  `summary.csv` and `summary.md` (recall@5, recall@10 and MRR@10, for each
  set and genre, and over all of each), and `run.json` (the protocol, prompt and
  chunker versions, the git commit, and the sha256 of every input file).
- The statistics and the chart come from `rag report` (below).

**Do not run it on the real questions until the drafted set is reviewed.**
Whoever has seen which method wins could keep or drop drafts in its favour
without noticing. This is the same reason the hand questions came first.

## The report

`rag report` reads a run folder's `ranks.csv` and nothing else. It needs the
`experiment` dependency group (`scipy`, `matplotlib`), which `uv sync
--all-groups` installs. It is not in the app or the Docker image. From
`backend/`:

    uv run python -m app.cli rag report ../experiment/runs/<run-id>

It writes into the run folder, and refuses a folder that has a report:

- `tests.csv`: H1 and H2 in each genre, H3, and H4 (protocol sections 9–10).
  Each has the mean difference in recall@10, a 95% interval and a two-sided
  p-value; the main family of five also has its Holm-corrected p-value.
- `recall.csv`: recall@10 of each method, over all questions and in each
  genre, with a 95% interval.
- `recall.png`: the same as a chart.
- `report.md`: both tables in Markdown, and the chart.

The intervals are percentile bootstrap intervals, 10,000 resamples. The
p-values come from randomisation tests, 10,000 permutations: for H1 and H2 the
two methods are swapped inside each question, and for H3 and H4 the group
labels are shuffled. Every test starts from the seed 20261122, so a report
gives the same numbers every time.

## The checks

`rag checks` writes checks 1, 2 and 4 of protocol section 11 into a run
folder. Checks 3, 5 and 6 need a person's judgement, so they are not here. It
reads the run's `ranks.csv`, the question files, the two descriptor logs and
the source chunks in the database. It never calls the API. With the same two
settings as in "The database", from `backend/`:

    uv run python -m app.cli rag checks ../experiment/corpus.csv --hand ../experiment/questions/hand.jsonl --review ../experiment/questions/review.jsonl --query-descriptors ../experiment/query-descriptors.jsonl --descriptors ../experiment/descriptors.jsonl --run ../experiment/runs/<run-id>

- It refuses an input file whose sha256 differs from the one in the run's
  `run.json`. So the checks always describe the questions the run used.
- `orders.csv` (check 1): each set's methods, from the best recall@10 to the
  worst. A tie keeps the protocol's order of methods.
- `overlap.csv` (check 2): for each question, the share of its distinct words
  that are also in its source chunk. Words are counted as in the 4-word check,
  in lower case, and a curly apostrophe counts as a straight one. Common words
  such as "the" count too.
- `failures.csv` (check 4): for chunks and for questions, by genre, how many
  answers failed the 2-6 word check when they arrived, and how many still fail
  the 1-8 word check of deviation 1.
- `checks.md`: the three tables, and whether both sets order the methods the
  same way.
- It refuses a folder that has checks already.

## The checked sample

Check 3 of protocol section 11. The main scores count only the source chunk
as correct. Another chunk may answer the question too. The checked sample
measures how much the main scores under-count, and whether the order of the
methods changes. It has three steps, all from `backend/`. The first two need
the same two settings as in "The database"; the third needs no database.

**1. The pool** (done once, no judgement):

    uv run python -m app.cli rag judge-pool ../experiment/corpus.csv --hand ../experiment/questions/hand.jsonl --review ../experiment/questions/review.jsonl --query-descriptors ../experiment/query-descriptors.jsonl --descriptors ../experiment/descriptors.jsonl --run ../experiment/runs/2026-11-27-main --out ../experiment/judgements/pool.jsonl

- It picks 50 used questions of both sets at random, with the seed
  `checked-v1`.
- For each question and method, it saves the first 5 chunks, ranked as in the
  run, and marks the source chunk. That is 1,500 lines.
- It refuses input files whose sha256 differs from the run's `run.json`, and a
  pool that exists.

**2. The judging** (the author, in sittings):

    uv run python -m app.cli rag judge ../experiment/corpus.csv --pool ../experiment/judgements/pool.jsonl --out ../experiment/judgements/pool-judgements.jsonl

- For each question, it first shows the chunk the question was written on.
  Press Enter to go on.
- Then it shows each other chunk that some method found, once. The order is
  shuffled with a seed per question, and the method is never named, so the
  judge cannot tell which method found a chunk.
- Answer `y` if this chunk alone lets a reader answer the question, `n` if it
  does not, or `q` to stop. A chunk that answers only part of it is `n`.
- Each answer is saved at once. The next sitting resumes where the last one
  stopped. It stops if the file changes under it.

The pool of `2026-11-27-main` has 806 found chunks to judge, 9 to 22 for each
question.

**3. The results** (once every found chunk is judged):

    uv run python -m app.cli rag judge-report --pool ../experiment/judgements/pool.jsonl --judgements ../experiment/judgements/pool-judgements.jsonl --out-dir ../experiment/judgements

- For each method and genre it gives recall@5 twice: with the source chunk
  only, as in the main scores, and with every chunk judged relevant too. The
  gap is how much the main scores under-count.
- It says whether the order of the methods changes.
- It writes `checked-sample.md` and `checked-sample.csv`, never over earlier
  ones. It refuses to run while a found chunk is not judged yet.

## The failure review

Check 6 of protocol section 11. `rag failure-review` writes a reading sheet,
`failure-review.md`, into a run folder. It takes the same files as `rag
checks`, from `backend/`, with the same two settings as in "The database":

    uv run python -m app.cli rag failure-review ../experiment/corpus.csv --hand ../experiment/questions/hand.jsonl --review ../experiment/questions/review.jsonl --query-descriptors ../experiment/query-descriptors.jsonl --descriptors ../experiment/descriptors.jsonl --run ../experiment/runs/<run-id>

- It picks fiction questions where `descriptors` found the source chunk in the
  first 10 and `dense` did not, and the other way round. Up to 20 of each, at
  random with the seed `failures-v1`. When fewer qualify, it takes all.
- For each question, the sheet shows the question, the rank of every method,
  the question's descriptors, the source chunk's descriptors, the source chunk
  itself, and an empty line under **Cause** for the author.
- The author writes each cause, then groups the causes and describes the
  groups.
- It refuses an input file whose sha256 differs from the run's `run.json`, and
  a sheet that exists.

For `2026-11-27-main` it picks 14 and 20 questions: only 14 fiction questions
were found by `descriptors` and not by `dense` (deviation 2 of the protocol).

## Descriptor accuracy

Check 5 of protocol section 11: how often a descriptor says something the
chunk does not support. With the same two settings as in "The database", from
`backend/`:

    uv run python -m app.cli rag accuracy ../experiment/corpus.csv --descriptors ../experiment/descriptors.jsonl --out ../experiment/judgements/accuracy.jsonl

- It picks 50 chunks of the test books at random, with the seed
  `accuracy-v1`. Only a chunk whose prompt-v1 answer gives 8 valid descriptors
  can be picked, so the 7 failed chunks of check 4 are never in it.
- For each chunk, it shows the text. Press Enter, then answer each of its 8
  descriptors: `y` if the text says or clearly shows it, `n` if it does not,
  `q` to stop. That is 400 answers.
- Each answer is saved at once. The next sitting resumes where the last one
  stopped. It stops if the file changes under it.
- At the end of each sitting it prints how many of the marked descriptors are
  supported, by genre.

With `descriptors.jsonl` as of 2026-11-30, the sample is 27 fiction and 23
non-fiction chunks, from 30 books.

## The experiment page

libra has a page for the experiment: **Experiment** in the sidebar. Every
signed-in user can open it. It shows:

- **Design**: the books, the questions, and the six methods.
- **Settings**: the protocol of the main run: the models, the descriptor
  prompt, the search depth, the measures, and the statistics settings.
- **Results**: the scores of the main run, `runs/2026-11-27-main`, as two
  charts and two tables. A filter picks all questions, the hand-written
  ones, or the drafted ones.
- **Try the search**: any of the six methods, side by side, on a question
  of the run or on your own question.
- **Books**: the 40 test books, with a link to each one this library has.

The page reads its files from `LIBRA_EXPERIMENT_DIR`. `scripts/run.sh`,
`scripts/run.ps1`, `serve.sh` and `serve.ps1` set it to this folder. The
Docker image copies the files it needs (9.5 MB) to `/app/experiment` and
sets it there. The page checks the sha256 of each file against the run's
`run.json`, and shows no results if one differs.

### Searching in a library

The search runs on the library's own copy of the 40 test books. A book
counts only when its sha256 matches `corpus.csv`. To set up a library, for
example the dev environment on Railway:

1. Download the 40 EPUB files of the GitHub release `experiment-corpus-v1`.
2. Upload them in libra.
3. An admin turns the librarian on, and sets the LLM key, on the Librarian
   page of the admin panel.
4. Wait. The librarian indexes each book, then loads the experiment's
   descriptors from `descriptors.jsonl`. It makes no LLM call for them. The
   page shows the progress and updates itself.

Indexing the 40 books is slow on a small CPU: allow a few hours.

Without the librarian, only `bm25` works. The descriptor methods work only
when every indexed test book has its descriptors.

A question of the run uses its stored descriptors, so it makes no LLM call.
The page also shows the source passage, and its rank now and in the run. The
two ranks are the same when the library has all 40 books.

A typed question gets its five descriptors from the LLM in the admin
settings, with the experiment's prompt and model, and one request with a
30-second limit. The server keeps the last 256 answers, so asking the same
question again makes no new call. The call goes through `httpx2`, so the
image still has no `openai`.

## The experiment branch and its build

The experiment's code goes to the branch `dev`, not to `main`.
`main` holds only what stays in libra after the diploma.

A pull request into `dev` runs the same CI as one into `main`.
Each merge into it publishes an experimental build
(`.github/workflows/experimental.yml`):

- the Docker image `ghcr.io/eugene-chekan/libra-experimental`, tagged
  `latest` and `sha-<commit>`. It is a separate package from `libra`.
- the GitHub pre-release `experimental`, which points at the merged commit.
  Each merge replaces it. It is never marked as the latest release.

`/health` in that image reports `build: experimental-<commit>`.

## Browsing the books in libra

`serve.ps1` (PowerShell 7+) and `serve.sh` (bash) start libra on this
database, at http://localhost:8001. From the repository root:

    experiment\serve.ps1
    experiment/serve.sh

Each one builds the client first. `-SkipWeb` or `--skip-web` reuses the last
build, and `-Port 9001` or `PORT=9001` picks another port. Ctrl-C stops it.

It runs the source with `backend/.venv`, not the install in `.run/venv`, so it
can run next to the real install on port 8000. Sign in as `admin`. If the
database has no account yet, it asks for a password for a new `admin` account.

## The freeze

**The chunker is frozen at version 1 since 2026-10-16.** Every question label
names this version. Any change to the chunks raises it, and the labels made
with the old version stop being valid.

Chunk boundaries also depend on the tokenizer. Version 1 was frozen with:

- the model `BAAI/bge-base-en-v1.5`, served by `fastembed` 0.9.0 as
  `Qdrant/bge-base-en-v1.5-onnx-Q`, revision
  `199291fdd1aa89faf9c20b722dc72ad5e17aa0d0`
- `tokenizers` 0.23.3 and `onnxruntime` 1.31.0

A run on another machine should give the same `chunks_sha256` for every
book. If one differs, the tokenizer differs, and the labels do not fit that
run.

The frozen corpus: 9,476 chunks in the 40 test books (10,025 with the pilot
books). The test books hold 1,317,373 words of fiction and 1,199,794 of
non-fiction, a gap of 9.8% (the rule allows 10%). The largest chunk is 450
tokens.

## Writing the hand questions

The hand set is 40 questions: one for each test book, so 20 fiction and 20
non-fiction. You write them yourself, before any search result exists. No
search over these books runs until all 40 are written, so no result can steer
a question.

You need the files in `experiment/files/` (see above). The command does not
use the database. The first run downloads the embedding model (about 210 MB)
for its tokenizer. From `backend/`:

    uv run python -m app.cli rag hand-question ../experiment/corpus.csv ../experiment/files --stats ../experiment/corpus-stats.csv --out ../experiment/questions/hand.jsonl

The command first checks every test book's file against `corpus.csv`. Then it
takes the next book that has no question yet, checks its chunks against
`corpus-stats.csv`, and shows one chunk. The screen shows how many questions
are written, the counts of each kind, the genre, the title, the chapter, and
the chunk's text. Every chunk it shows has at least 100 words.

Then it asks:

1. `Question (s = skip this chunk, q = quit):` — type your question and press
   Enter.
   - `s` skips the chunk. It asks `Why skip?`, and then it shows another chunk
     from the same book. A skipped chunk never comes back.
   - `q` stops the session.
2. `Kind (f = factual, i = interpretive):` — `f` for who, what or where; `i`
   for why, feelings or ideas. It asks again until you type `f` or `i`.

Each answer is saved the moment you finish it: a question once you type its
kind, a skip once you type its reason. `q`, Ctrl-C or a closed window lose only
the answer you have not finished. The next run starts again at the same book,
with the same chunk.

A question must meet these rules (the same rules as the review of the drafts):

- It can be answered from this chunk alone.
- A real reader could ask it.
- It is clear which book it is about.
- Names of people and places are allowed. Use your own words for the rest:
  do not copy other wording from the chunk.
- Its kind is right.

The drafts will be half factual and half interpretive. Aim for about the same
here; the screen shows the counts so far.

You can change `hand.jsonl` with a text editor:

- To fix a typo, edit the `question` value.
- To change a kind, set `kind` to exactly `factual` or `interpretive`.
- To write a question again, delete its line. The next run shows the same
  chunk.

Keep each record on one line. If a line is not a valid record, the command
names it.

Run one session at a time. Edit the file only when the command is not running,
and close it in the editor before you start the command again. If the file
changes while a session is open, the session stops before it writes anything
more, and lists the answers that are not in the file.

Commit `questions/hand.jsonl` to `main` after each session.
