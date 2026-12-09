# Libra: the testing block

This page is for the expert who checks the testing part of the diploma project
"A Passage Retrieval System for an E-book Library Using LLM-Generated Semantic
Descriptors". It is the technical report, the test plan and the execution
report in one place. The last section is the table "requirement → where it is
→ how to check".

| | |
|---|---|
| Repository | https://github.com/eugene-chekan/libra (public, read access for everybody, full commit history) |
| The tested code | the branch [`dev`](https://github.com/eugene-chekan/libra/tree/dev), commit `cdc9964` (version `0.3.0.dev2`) |
| Since then | `dev` at `a24fec0` (version `0.3.0.dev7`), 9 December 2026: 1,048 server tests (1,045 passed, 3 skipped, 95.6% coverage), 826 client component tests in 89 files, 80 browser tests in 13 files, all passing. The report below keeps the numbers of its own run |
| Deployed copy | https://libra-dev.up.railway.app, built from `dev` after CI passes |
| CI | [GitHub Actions, workflow "CI"](https://github.com/eugene-chekan/libra/actions/workflows/ci.yml): 329 runs since 29 July 2026 |
| This page | the folder `docs/testing/` on the branch `docs/diploma` |
| Files next to it | [`manual-cases.md`](manual-cases.md) (the 22 manual test cases), [`screenshots/`](screenshots/), [`metrics/`](metrics/), [`collect_metrics.py`](collect_metrics.py), [`manual/`](manual/) |

**Kind of testing: both, with the weight on quantitative.** Most of the
evidence is numbers: test counts, pass rates, coverage, run times, and the
recall of the search. A smaller qualitative part is the manual test cases and
what they found, each with a screenshot.

## 1. The technical report, in short

**The tested system.** Libra is a self-hosted e-book library: accounts,
books (EPUB upload, metadata, covers), shelves, tags, notes, reading progress,
an in-browser reader, Kindle e-mail delivery, admin tools, and the Librarian.
The Librarian is the diploma's part: a reader asks a question, and the server
finds the 3 passages in the books that answer it best. The server is Python
(FastAPI, SQLite). The web client is TypeScript and React. It ships as one
Docker image.

**The strategy.** Three levels of automated tests, run by CI on every pull
request, plus manual test cases for what a person sees, plus a separate
quantitative test of the search quality (the diploma experiment). Risk decides
the depth: the upload of untrusted files, the sign-in, and the search get the
most tests. Section 3 has the plan.

**The work done.**

- 1,006 server tests (pytest), 764 client component tests (Vitest), 77
  browser tests (Playwright). All pass on `cdc9964`.
- 22 manual test cases, run on 3 December 2026 against a fresh installation,
  with 36 screenshots. They found 3 defects. After the fixes, a retest round
  on 7 December passed all 22.
- A search-quality test: 415 questions, 6 search methods, recall@10 with
  confidence intervals and significance tests.
- A script that collects the CI history and draws the charts.

**The main numbers.**

| Metric | Value |
|---|---|
| Server tests | 1,003 passed, 3 skipped, 0 failed; 151 s |
| Server code coverage (lines and branches) | **95.1 %** (CI fails below 90 %) |
| Client component tests | 764 passed, 0 failed; 46 s |
| Browser tests | 77, all passed in CI; 153 s median in December |
| Manual test cases | 22 run: 19 as expected, **3 found defects**. All 3 fixed; the retest on 7 December passed all 22 |
| CI runs | 329; 313 passed, 16 failed: a **95.1 %** pass rate |
| Search quality (the Librarian's method) | recall@10 = **0.860** on 415 questions |

**The conclusions.**

1. The automated tests are wide and they work. Coverage is 95.1 %. In 16 CI
   runs they caught a broken change, and each one was fixed.
2. The manual cases found 3 defects that the automated tests miss. Each is
   input that is valid in form but wrong in meaning: the same book uploaded
   twice, a year like 99999, and a nonsense question that still gets
   "matching" passages. Section 7 has them. All 3 are now fixed, each with
   automated tests, and the retest round passed.
3. The search test chose the Librarian's method on data, not on opinion:
   `bm25+dense` finds the right passage in its first 10 for 86 % of the
   questions. LLM-written descriptors did not help.

## 2. The system, broken into testable parts

Each part has a risk, the automated tests that cover it, and the manual cases.
"Risk" is how bad a failure would be times how likely it is, judged by the
author.

| Part | What can go wrong | Risk | Automated tests ([server](https://github.com/eugene-chekan/libra/tree/dev/backend/tests), [client](https://github.com/eugene-chekan/libra/tree/dev/web/src), [browser](https://github.com/eugene-chekan/libra/tree/dev/web/e2e)) | Manual cases |
|---|---|---|---|---|
| Sign-in and sessions | A stranger reads the library; a password leaks | **High** | `test_auth.py` (12), `test_permissions.py` (8), `test_users.py` (17), `auth.spec.ts` | TC-01, 02, 03, 20, 21 |
| EPUB upload and parsing | An untrusted file breaks the server or the disk (XML entity bombs, a path outside the library, a huge cover) | **High** | `test_upload.py` (14), `test_epub.py` (33), `test_epub_spine.py` (11), `test_storage.py` (10), `add-book.spec.ts` | TC-04, 05, 06, 07 |
| Book catalog: edit, covers, delete | Wrong data is saved; a file is left behind | Medium | `test_books.py`, `test_update.py`, `test_covers.py` (44), `test_covers_from_url.py` (18), `book.spec.ts` | TC-08, 09 |
| Library search and filters | A book cannot be found | Medium | `test_search.py` (21), `library.spec.ts` | TC-10 |
| Shelves and tags | A reader sees another's private shelf; a filter gets stuck | Medium | `test_shelves.py` (33), `test_tags.py` (35), `shelves.spec.ts`, `tags.spec.ts` | TC-11, 12, 13 |
| Reader and reading state | Progress is lost | Medium | `test_reading_state.py` (22), `test_download.py`, `reader.spec.ts` | TC-08 |
| Kindle delivery | A mail goes to a wrong address; the SMTP password leaks | Medium | `test_kindle.py` (15) | TC-14 |
| **The Librarian: indexing** | The server runs out of memory; a book is never indexed | **High** | `test_indexer.py` (19), `test_rag_index.py` (14), `test_chunking.py` (20), `admin-librarian.spec.ts` | TC-15, 16 |
| **The Librarian: answers** | The passages do not answer the question | **High** | `test_librarian.py` (16), `test_rag_search.py` (28), `librarian.spec.ts`, **the search test (section 9)** | TC-17, 18, 19 |
| Admin and settings | A reader changes a setting; the LLM key is shown | High | `test_instance_settings.py` (13), `test_maintenance.py` (13), `admin-users.spec.ts`, `admin-maintenance.spec.ts` | TC-16, 20 |
| Database migrations | An upgrade loses data | High | `test_migrations.py` (12), `test_check_constraints.py` | — |
| Logs and errors | A secret in a log; an error page leaks a stack trace | Medium | `test_logging.py` (24), `test_errors.py` | — |
| Layout on a phone | The app is unusable on a narrow screen | Low | `shell.spec.ts`, `reader.spec.ts` | TC-22 |
| The Docker image | The image does not start, or runs as root | Medium | the `docker` CI job: starts the image, checks `/health`, the user, the logs | — |

The numbers in brackets are test functions in that file. Some run more than
once with different inputs (`@pytest.mark.parametrize`, 50 uses).

## 3. The test plan

### Goals

1. Show that every feature in section 2 works as the specs in `docs/specs/`
   say, on the server, in the client, and in a real browser.
2. Keep that true after every change: CI runs everything on each pull request,
   and a red run blocks the merge.
3. Measure the quality of the Librarian's search, and choose its method by
   the numbers.

### Scope

**In scope:** everything in section 2, on the branch `dev`.

**Out of scope, and why:**

| Not tested | Why |
|---|---|
| Browsers other than Chromium | The app is used on a home network by a few people. Three engines would triple the CI time for a small risk ([`playwright.config.ts`](https://github.com/eugene-chekan/libra/blob/dev/web/playwright.config.ts)) |
| Load and stress | One process serves one household. A load test would measure a use the app does not have |
| A real SMTP server | Tests use a fake mailer. Kindle delivery was checked once by hand on a real device (#15) |
| The real embedding model in the unit tests | It is 0.21 GB. The 3 tests that load it are skipped unless `LIBRA_TEST_MODELS=1`; a fake model with the same interface is used. The browser tests in CI use the real model |
| Client code coverage | Not measured: the coverage plugin for Vitest is not installed. The client has the most tests (764), but no coverage figure |

### Entry criteria: when testing starts

- The change builds: `uv sync` and `npm ci` succeed.
- Lint and type checks pass: `ruff check`, `ruff format --check`,
  `npm run lint`, `npm run typecheck`, `npm run format:check`.
- For the manual cases: a fresh installation (`scripts/run.sh --scratch`)
  answers `GET /health`, and the test EPUBs are at hand.

### Exit criteria: when a change may be merged

- Every CI job is green: `lint-and-test`, `client`, `e2e`, `docker`.
- Server coverage is at least 90 % (`fail_under = 90` in
  [`backend/pyproject.toml`](https://github.com/eugene-chekan/libra/blob/dev/backend/pyproject.toml)).
- No test is skipped to get green, and no test is retried: Playwright runs
  with `retries: 0`.
- A fixed defect has a test that failed before the fix.

### Risks, and how the plan answers them

| Risk | Answer |
|---|---|
| A malicious EPUB (XML entity bomb, a path outside the folder, a cover that is too large or is HTML) | `epub_factory.build_epub()` makes each bad file from one keyword argument; each attack has its own test in `test_epub.py`, `test_storage.py` or `test_covers.py` |
| A slow or flaky browser test that people learn to ignore | `retries: 0`, 4 workers at most, so a flaky test fails loudly and gets fixed |
| A fake that is kinder than the real server | The client's fake API (`FakeLibraApi.ts`) has its own tests that it keeps the server's rules |
| Memory: the embedding model is large | Measured, then fixed and tested: batch size 4, and the model unloads after 5 idle minutes (`test_indexer.py`) |
| The search gives poor passages | The search test (section 9) measures it on 415 questions |

## 4. Tools, and how they are set up

| Tool | Purpose | Configuration |
|---|---|---|
| **pytest** 9.1, with pytest-cov | Server unit and API tests; coverage | `[tool.pytest]` and `[tool.coverage]` in [`backend/pyproject.toml`](https://github.com/eugene-chekan/libra/blob/dev/backend/pyproject.toml); fixtures in [`tests/conftest.py`](https://github.com/eugene-chekan/libra/blob/dev/backend/tests/conftest.py) |
| **Vitest** 4.1, with Testing Library | Client component tests: each screen with a fake API | [`web/vite.config.ts`](https://github.com/eugene-chekan/libra/blob/dev/web/vite.config.ts) |
| **Playwright** 1.62 | Browser tests against a real server; also ran the manual cases | [`web/playwright.config.ts`](https://github.com/eugene-chekan/libra/blob/dev/web/playwright.config.ts) |
| **GitHub Actions** | Runs every check on each pull request; keeps the logs | [`.github/workflows/ci.yml`](https://github.com/eugene-chekan/libra/blob/dev/.github/workflows/ci.yml) |
| **GitHub Issues** | The defect tracker: the `bug` label | [issues](https://github.com/eugene-chekan/libra/issues?q=label%3Abug) |
| ruff, ESLint (with `jsx-a11y`), tsc, Prettier | Static analysis: style, accessibility rules, types | `[tool.ruff]` in `pyproject.toml`; [`web/eslint.config.js`](https://github.com/eugene-chekan/libra/blob/dev/web/eslint.config.js) |
| pre-commit | Runs ruff on each commit and pytest on each push, before CI | [`.pre-commit-config.yaml`](https://github.com/eugene-chekan/libra/blob/dev/.pre-commit-config.yaml) |
| `rag evaluate`, `rag report` | The search test: runs the questions, computes recall, the intervals and the p-values | [`backend/rag/`](https://github.com/eugene-chekan/libra/tree/dev/backend/rag) |

No Postman or JMeter. The API tests run in-process through FastAPI's
`TestClient`, which covers the same ground as a Postman collection and runs in
CI with the rest. Load testing is out of scope (section 3).

**How the browser tests are built.** They do not use page-object classes.
They use Playwright's role and label locators, such as
`getByRole('button', { name: 'Sign In' })`, which are the names a screen reader
reads. Shared steps are reusable pieces: `auth.setup.ts` signs in once and
saves the cookie for every other file, and `epubFixture.ts` builds the test
books.

## 5. Test design techniques

| Technique | Where | What it gave |
|---|---|---|
| **Equivalence classes** | The upload: a valid EPUB, a file that is not an EPUB, a broken EPUB, an EPUB with a bad inside (`test_upload.py`, `test_epub.py`, TC-04 to TC-06) | One test for each class of input, not one for each file |
| **Boundary values** | The upload limit: one file exactly at the limit is accepted, one byte over is refused (`test_upload_size_limit_admits_normal_books_and_rejects_larger_ones`). The passage count: 0 and `MAX_PASSAGES + 1` are refused, 5 is kept (`test_an_admin_sets_the_number_of_passages_within_its_range`). The year: `19x5`, `-500`, `99999`, `1885` (TC-09); after the fix, `-3001` and `-3000`, next year and the year after (`test_update.py`) | The limit is set from the real file's size, so the test cannot pass for the wrong reason. TC-09 found defect D-2 |
| **Decision table** | The Librarian's state, below | Six rules; each has a test in `test_indexer.py` |
| **State transitions** | The Librarian's states, below | Each arrow has a test: off → no key → getting ready → indexing → ready, and back |
| **Error guessing** | Security inputs: XML entity bombs (also in UTF-16, #158), a cover declared as HTML or too large, a path that leaves the library folder | Each guess is a test: `test_rejects_entity_declarations_in_utf16`, `test_a_cover_declared_as_html_is_refused`, `test_resolve_rejects_an_absolute_path_outside_the_library` |

**The decision table: what state the Librarian is in.** The order of the
rules is the order of the checks in `Indexer.status`
([`rag/indexer.py`](https://github.com/eugene-chekan/libra/blob/dev/backend/rag/indexer.py)).

| Turned on | Key set | Model failed | Model loaded once | Books waiting | State | Test |
|---|---|---|---|---|---|---|
| no | – | – | – | – | `off` | `test_nothing_is_loaded_or_indexed_while_the_librarian_is_off_or_has_no_llm` |
| yes | no | – | – | – | `no_llm` | the same test |
| yes | yes | yes | – | – | `model_failed` | `test_a_model_that_fails_to_load_is_reported_and_tried_again_only_on_retry` |
| yes | yes | no | no | – | `downloading` | `test_the_model_is_loaded_once_and_every_book_is_indexed` |
| yes | yes | no | yes | yes | `indexing` | `test_a_new_book_makes_the_state_indexing_until_it_is_done` |
| yes | yes | no | yes | no | `ready` | `test_the_model_is_loaded_once_and_every_book_is_indexed` |

**The state diagram.** GitHub draws it.

```mermaid
stateDiagram-v2
    [*] --> off
    off --> no_llm: an admin turns it on
    no_llm --> downloading: an admin saves a key
    downloading --> indexing: the model is loaded
    downloading --> model_failed: the model cannot load
    model_failed --> downloading: an admin presses Retry
    indexing --> ready: every book is done
    ready --> indexing: a book is uploaded
    ready --> off: an admin turns it off
    indexing --> off: an admin turns it off
```

## 6. The manual test cases

22 cases, in [`manual-cases.md`](manual-cases.md). Each has an id, a
priority, preconditions, steps, the expected result, the actual result, and
screenshots. The steps are written for a person, and a person can run them in
any browser.

**Priority.** *Smoke*: if it fails, nothing else is worth testing.
*Critical*: a main feature or a security rule. *Normal*: the rest.

| Priority | Cases |
|---|---|
| Smoke | TC-01, TC-04, TC-08, TC-17 |
| Critical | TC-02, TC-03, TC-05, TC-06, TC-15, TC-16, TC-20, TC-21 |
| Normal | TC-07, TC-09, TC-10, TC-11, TC-12, TC-13, TC-14, TC-18, TC-19, TC-22 |

**How this round was run.** On 3 December 2026 the steps were driven in a real
Chromium browser by [`manual/manual-cases.spec.ts`](manual/manual-cases.spec.ts),
one case after another, against a fresh installation. A screenshot was taken at
each expected result. So the round is repeatable, and every result has a
picture.

The first full run had 2 errors in the script itself, not in the app: in
TC-17 it looked for the book's heading in a way that the open panel hides, and
in TC-19 it read the reply to the previous question. Both were fixed, and the
2 cases were run again on the same installation.

## 7. The execution report

### Environment

| | |
|---|---|
| Code | branch `dev`, commit `cdc9964`, version `0.3.0.dev2` |
| Machine | Linux 6.18, 4 CPUs (`x86_64`), 15 GB RAM |
| Server | Python 3.13.18, installed from the wheel by `scripts/run.sh --scratch` (a fresh database) |
| Client | built by Vite; served by the server on port 8800 |
| Browser | Chromium (Playwright 1.62.1), 1280 × 720; 390 × 844 for the phone case |
| Node | 22.23.5 |
| Test books | 4 public-domain EPUBs from Standard Ebooks, in `experiment/files/` on `dev` |
| Date | 3 December 2026 |

### Results

| Run | Tests | Passed | Failed | Skipped | Time |
|---|---|---|---|---|---|
| Server, pytest with coverage | 1,006 | 1,003 | 0 | 3 | 151 s |
| Client, Vitest | 764 | 764 | 0 | 0 | 46 s |
| Browser, Playwright (CI, run [47219818736](https://github.com/eugene-chekan/libra/actions/runs/47219818736)) | 77 | 77 | 0 | 0 | 153 s median |
| Manual cases | 22 | 19 as expected | **3 defects** | 0 | see [`manual-cases.md`](manual-cases.md) |

The 3 skipped server tests load the real embedding model; they run with
`LIBRA_TEST_MODELS=1`.

### Defects found in this round

| Id | Found by | What happens | Expected | Severity | State |
|---|---|---|---|---|---|
| **D-1** ([#235](https://github.com/eugene-chekan/libra/issues/235)) | TC-07 | The same EPUB can be uploaded twice. The library then holds 2 copies of the book, with no warning. The server already stores each file's SHA-256 hash, but does not check it ([screenshot](screenshots/TC-07.png)) | The second upload is refused, or the reader is warned and asked | Medium: a confusing library, wasted disk; no data lost | **Fixed** in [#242](https://github.com/eugene-chekan/libra/pull/242), 7 December. Retest passed |
| **D-2** ([#236](https://github.com/eugene-chekan/libra/issues/236)) | TC-09 | The year field accepts any whole number: `-500` and `99999` are saved and shown ([screenshot](screenshots/TC-09-99999.png)). Text like `19x5` is refused, as it should be | A year in a sensible range, for example 0 to the current year, or a clear message | Low: wrong data only by mistake | **Fixed** in [#241](https://github.com/eugene-chekan/libra/pull/241), 7 December: -3000 to next year. Retest passed |
| **D-3** ([#237](https://github.com/eugene-chekan/libra/issues/237)) | TC-19 | A nonsense question (`qwzx flarb snorkel 7731`) gets 3 passages from *Huntingtower* that have nothing to do with it, under "Here are the passages in your library that match your question." Embedding search always returns the nearest passages, and the reply has no minimum score ([screenshot](screenshots/TC-19.png)) | No passages, or a reply that says they are only the closest found, not a match | Medium: the reader can be misled | **Fixed** in [#243](https://github.com/eugene-chekan/libra/pull/243), 7 December: a measured minimum score. Retest passed |

D-1 and D-2 are in the library platform. D-3 is in the diploma's part, the
Librarian. The experiment measured how often the right passage is in the first
10. It did not measure what happens when no passage is right, because every
test question had an answer in the books. D-3 shows that gap.

### The fixes, and the retest round on 7 December

Each fix came with automated tests that fail without it. Then the 22 manual
cases ran again, by the same script, against a fresh installation of `dev` at
commit `d020793` (version `0.3.0.dev4`). All 22 passed.

| Defect | Fix | What changed | Automated tests added | Retest |
|---|---|---|---|---|
| D-1 | [#242](https://github.com/eugene-chekan/libra/pull/242) | The server refuses a file whose SHA-256 is already in the library: status 409, with the id of the book that has it. The upload window says `"Prince Otto" is already in the library` and links to the book | `test_the_same_file_twice_is_refused_and_names_the_book_it_has`, `test_a_different_file_of_the_same_book_is_still_added` (`test_upload.py`); a test in `AddBookModal.test.tsx` | TC-07 passed: the book was not added again ([screenshot](screenshots/TC-07-retest.png)) |
| D-2 | [#241](https://github.com/eugene-chekan/libra/pull/241) | A year must be from -3000 to next year, on the server and in the form. The low end is -3000, not 0, so that ancient works keep their real year: Plato wrote in about -380 | `test_patch_refuses_a_year_outside_the_range`, `test_patch_accepts_a_year_inside_the_range_or_none`, `test_creating_a_book_with_a_year_outside_the_range_is_refused` (`test_update.py`); the range in `BookFields.test.tsx` | TC-09 passed: `-3001` and `99999` refused, `-500` and `1885` saved ([screenshot](screenshots/TC-09-retest--3001.png)) |
| D-3 | [#243](https://github.com/eugene-chekan/libra/pull/243) | When the best passage's cosine to the question is below 0.529, the Librarian shows no passage and says "I couldn't find anything in your library about that." The score was measured on 40 new questions that no book answers, next to the 415 answerable ones, in [`experiment/no-answer/`](https://github.com/eugene-chekan/libra/tree/dev/experiment/no-answer) | `test_a_best_passage_at_the_minimum_score_is_shown`, `test_below_the_minimum_score_nothing_is_shown_though_dense_search_finds_passages`, `test_word_search_without_the_model_has_no_score_so_it_shows_what_it_finds` (`test_librarian.py`) | TC-19 passed: no passage ([screenshot](screenshots/TC-19-retest.png)). TC-17 still finds its 3 passages ([screenshot](screenshots/TC-17-retest.png)) |

**What the minimum score costs.** It keeps 95.7 % of the answerable questions
in the half that did not choose it, and refuses 37 of the 40 unanswerable
ones. Recall@10 of `bm25+dense` on all 415 questions goes from 0.860 to 0.829.
Three unanswerable questions still get passages: "???", "aaaaaaa", and one
about the Harry Potter books. So D-3 is fixed for the question in TC-19, and
much less likely for others, but not gone.

**The retest changed one expected result.** TC-09 first expected `-500` to be
refused. The fix allows it, for the reason above, so the case now tests
`-3001` as the value just outside the range.

**The script now checks the results.** In the first round, TC-07, TC-09 and
TC-19 only took screenshots. Now each one fails if its defect comes back.
The retest also found 2 problems in the script itself, not in the app: TC-07
expected exactly 1 book, and TC-19 counted the replies before the panel had
loaded the earlier ones. Both were fixed, and the 4 cases (TC-07, TC-09, TC-17,
TC-19) ran again on the same installation.

### Defects found earlier, and how each was retested

Before this round, the tracker held 5 closed `bug` issues. The rule is that a fix comes with a
test that fails without the fix. That test is the retest, and CI runs it on
every change after.

| Issue | Defect | Retest |
|---|---|---|
| [#80](https://github.com/eugene-chekan/libra/issues/80) | Deleting the tag the library is filtered by left the URL filtering by a tag that no longer exists | Fixed in #81 with a test in `web/src/tags/TagManager.test.tsx`, and the browser test in `tags.spec.ts` "deleting the tag being filtered by clears the filter, not just the tag". Run again by hand as TC-12: passed |
| [#47](https://github.com/eugene-chekan/libra/issues/47) | The search box lost focus in the middle of typing | Fixed in #48 with `client/test/library/search_field_test.dart` |
| [#49](https://github.com/eugene-chekan/libra/issues/49), [#51](https://github.com/eugene-chekan/libra/issues/51) | The client fetched its renderer and a font from Google, so it could not start offline | Fixed in #52 |
| [#50](https://github.com/eugene-chekan/libra/issues/50) | The sidebar was invisible to screen readers | Closed with the client it was in |

#47 to #51 were in the first client, written in Flutter. It was replaced by
the TypeScript client in August 2026, and its tests went with it. The new
client was built against the same lessons: its tests find elements by role and
label, as a screen reader does, so a hidden sidebar fails them, and it loads
nothing from outside the server.

### Defects that CI stopped before a merge

16 of 329 CI runs failed. On a pull request, a failed run blocks the merge.
A failure on `main` itself (a run after a push) was fixed at once. Some of
them:

| Date | Change | Failed job and test | Cause |
|---|---|---|---|
| 2026-12-02 | "give the server libra's own HOME" | `docker`: "Check the server runs as libra, with libra's home" | The image check found the wrong home folder; fixed in the same PR |
| 2026-12-02 | "the librarian answers with the passages" | `e2e`: `tags.spec.ts` "a tag renamed here keeps the books" | A browser test broken by the change to the shared layout |
| 2026-12-02 | "index the library in the background" | `docker`: "Check the logs are JSON on stdout" | A new log line was not JSON |
| 2026-09-03 | "the in-browser EPUB reader" (4 runs) | `e2e`: `reader.spec.ts` "progress moves while the reader stays inside one chapter" | The progress did not move inside a chapter |
| 2026-08-25 to 26 | `main`, after #77 (shared tags), 3 runs | `e2e`: `tags.spec.ts` "deleting the tag being filtered by clears the filter" | Defect #80: the new browser test found it. Reported as #80 and fixed by #81 on 26 August |
| 2026-08-23 | "cover saving a Kindle address" | `client`: "Object is possibly 'undefined'" | A type error caught by the type check |

Every failed run is in [`metrics/ci-runs.csv`](metrics/ci-runs.csv), with its
link id.

## 8. Metrics

All numbers in this section come from
[`collect_metrics.py`](collect_metrics.py), which reads the CI history from
GitHub and counts the tests in `git`. Run it again to refresh them (section 11).

### Coverage of the server code

| Package | Lines covered | Coverage |
|---|---|---|
| `app/` (the library platform) | 2,223 of 2,401 | 92.6 % |
| `app/routers/` (the HTTP API) | 503 of 527 | 95.4 % |
| `rag/` (search, indexing, the experiment) | 2,061 of 2,092 | 98.5 % |
| **Total, lines and branches** | 4,787 of 5,020 lines; 1,042 of 1,112 branches | **95.1 %** |

The least covered files are `app/cli.py` (80.3 %) and `app/mailer.py`
(81.4 %): the command line and the SMTP code. Both are thin wrappers, and the
logic under them is tested.

### CI runs, month by month

![CI runs per month, and the share that passed](metrics/ci-runs.png)

| Month | Runs | Failed | Pass rate | Median time: lint-and-test / client / e2e / docker |
|---|---|---|---|---|
| 2026-07 | 9 | 1 | 88.9 % | 12 s / – / – / – |
| 2026-08 | 105 | 4 | 96.2 % | 51 s / 61 s / 63 s / – |
| 2026-09 | 104 | 6 | 94.2 % | 72 s / 90 s / 93 s / 103 s |
| 2026-10 | 16 | 0 | 100 % | 92 s / 89 s / 101 s / 72 s |
| 2026-11 | 70 | 0 | 100 % | 116 s / 116 s / 134 s / 76 s |
| 2026-12 | 25 | 5 | 80.0 % | 161 s / 120 s / 153 s / 82 s |

**What it says.**

- The pass rate is high and steady, 94–100 %, in the months of normal work.
- The failures come in groups, when a large feature lands: the reader in
  September, the background indexing and the Librarian's answers in December.
  That is CI doing its job: each group was fixed straight away.
- October has few runs because the experiment's work then went to a branch
  without CI.

### Run time of each CI job

![Median time of a passing CI job, per month](metrics/ci-job-time.png)

The server job grew from 12 s to 161 s as the tests grew. The browser job
grew from 63 s to 153 s. Both still finish in under 3 minutes, and the 4 jobs
run at the same time, so a pull request waits about 3 minutes.

### Number of tests

![Test functions on the dev branch](metrics/test-trend.png)

| Date | pytest | Vitest | Playwright |
|---|---|---|---|
| 2026-09-15 | 428 | 703 | 74 |
| 2026-11-01 | 507 | 703 | 74 |
| 2026-12-01 | 608 | 728 | 75 |
| 2026-12-04 | 827 | 750 | 77 |

These count test functions in the source. A parametrized test runs several
times, so the runs are higher: 1,006 and 764. The server tests almost doubled
in the diploma months: the search, the indexer, and the experiment's tools
each came with their tests.

## 9. The search-quality test: the diploma experiment

This is the quantitative test of the Librarian's search, and the diploma's
main result. The full protocol is
[`experiment/protocol.md`](https://github.com/eugene-chekan/libra/blob/dev/experiment/protocol.md)
(frozen as the tag `experiment-protocol-v1`), and the report is
[`experiment/runs/2026-11-27-main/report.md`](https://github.com/eugene-chekan/libra/blob/dev/experiment/runs/2026-11-27-main/report.md).

- **Test data:** 40 public-domain books (20 fiction, 20 non-fiction), split
  into passages. 415 questions: 40 written by hand, 375 drafted by an LLM and
  each reviewed by the author (375 kept of 386).
- **Test oracle:** each question has one known source passage.
- **Metric:** recall@10, the share of questions whose source passage is in the
  method's first 10 results. With 95 % bootstrap intervals (10,000 resamples)
  and two-sided randomization tests, Holm-corrected.
- **Six methods compared:**

| Method | recall@10, all | fiction | non-fiction |
|---|---|---|---|
| `all` (BM25 + dense + descriptors) | 0.887 | 0.875 | 0.899 |
| **`bm25+dense`** (the Librarian's method) | **0.860** | 0.841 | 0.879 |
| `bm25` (word search) | 0.843 | 0.865 | 0.821 |
| `dense` (embeddings) | 0.747 | 0.688 | 0.807 |
| `dense+descriptors` | 0.718 | 0.673 | 0.763 |
| `descriptors` (LLM-written) | 0.414 | 0.346 | 0.483 |

![recall@10 by method](https://raw.githubusercontent.com/eugene-chekan/libra/dev/experiment/runs/2026-11-27-main/recall.png)

**Conclusions, with the evidence.**

1. Descriptors did not improve embedding search: −1.4 points on fiction and
   −4.3 on non-fiction, neither significant (H1, p = 1.00 and 0.75 after Holm).
2. Descriptor search lost clearly to `bm25+dense`: −16.8 and −11.6 points
   (H2, p = 0.001 and 0.003 after Holm).
3. `all` is 2.7 points better than `bm25+dense`, but it needs an LLM
   description of every passage of every book, which costs API calls for each
   new book. So the Librarian uses `bm25+dense`, and keeps `bm25` as the
   fallback when the model cannot load.
4. The hand-written questions agree: `bm25` 0.975, `bm25+dense` 0.925, `dense`
   0.600, `descriptors` 0.425. The two question sets order the methods almost
   the same way (check 1 in
   [`checks.md`](https://github.com/eugene-chekan/libra/blob/dev/experiment/runs/2026-11-27-main/checks.md)).

**Not done yet:** checks 3, 5 and 6 of the protocol need the author's own
judgement, and are not filled in. They check the result; they do not change it.

## 10. Comparing the testing methods

| Method | What it found here | Cost | Strong at | Weak at |
|---|---|---|---|---|
| Server unit and API tests | Most regressions; every security guess | Low: 151 s, in CI | Rules, edge cases, security inputs | What the screen shows |
| Client component tests | Type and state errors (for example 2026-08-23) | Low: 46 s | Each screen alone, with a fake API | Rules only the real server has |
| Browser tests | Defect #80; the reader's progress; layout breaks | Medium: 153 s, needs a server | Whole flows, as a person does them | Many inputs: each case is slow |
| Manual cases | D-1, D-2, D-3 | High: a person's time | Inputs that are valid in form but wrong in meaning | Repeating after each change |
| The search test | The best method; that descriptors do not help | High once, then a script | The quality of results, which no pass/fail test can check | Needs a labelled question set |

**Conclusion.** No single method was enough. The automated tests catch
regressions cheaply, and CI makes them run every time. The manual cases found
the 3 defects the automated tests did not think to check. The search test
answered a question that pass/fail tests cannot: how good the answers are.

**Recommendations.**

1. Fix D-1 and D-2, each with a test first, as the earlier fixes were.
   **Done** on 7 December (section 7).
2. For D-3, add questions with no answer in the books to the search test, and
   choose a minimum score from them. Below it, the Librarian says it found
   nothing that matches. **Done** on 7 December (section 7).
3. Measure the client's coverage: add `@vitest/coverage-v8` and a CI gate like
   the server's.
4. Turn TC-07, TC-09 and TC-19 into automated tests, so the defects cannot
   come back. **Done** at two levels: server and component tests for each
   fix, and checks in the manual-case script.
5. Run the search test again when the chunker or the model changes, and
   compare with this run.
6. Add a second browser engine before the app is used outside a household.

## 11. How to reproduce

You need Git, Python 3.12+ with [uv](https://docs.astral.sh/uv/), Node 22,
and, for the metrics, the [GitHub CLI](https://cli.github.com/) signed in. No
key or password is needed: the repository holds none, and the tests make their
own.

```bash
git clone https://github.com/eugene-chekan/libra.git
```

```bash
cd libra
```

```bash
git checkout dev
```

**Server tests, with coverage** (from `backend/`):

```bash
uv sync --all-groups
```

```bash
uv run pytest --cov
```

**Client tests** (from `web/`):

```bash
npm ci
```

```bash
npm test
```

**Browser tests:** they need a running server. `web/README.md` has the steps,
and the `e2e` job in `.github/workflows/ci.yml` does the same.

**The manual cases, in a browser.** Start a throwaway installation, with a
password you choose:

```bash
LIBRA_ADMIN_PASSWORD=choose-one PORT=8800 scripts/run.sh --scratch
```

Then copy the folder `docs/testing/manual/` from the branch `docs/diploma`
into `web/`, and run it from `web/`:

```bash
LIBRA_MT_PASSWORD=choose-one LIBRA_MT_BOOKS=../experiment/files npx playwright test -c manual/manual.config.ts
```

**The metrics and charts** (from the repository root, on `docs/diploma`):

```bash
uv run --no-project --with matplotlib python docs/testing/collect_metrics.py
```

## 12. The requirements, one by one

### Minimum

| Requirement | Where it is | How to check |
|---|---|---|
| 1. A structured workflow; qualitative, quantitative, or both | Section 3 (plan), section 4 (tools), CI. Both, mostly quantitative ([top of this page](#libra-the-testing-block)) | Open any pull request's checks, for example [run 47219818736](https://github.com/eugene-chekan/libra/actions/runs/47219818736) |
| 2. Scope, goals, entry and exit criteria, justified by risk | [Section 3](#3-the-test-plan) | Read the exit criteria, then `fail_under = 90` in `backend/pyproject.toml` and `retries: 0` in `web/playwright.config.ts` |
| 3. A feature breakdown that the testing is based on | [Section 2](#2-the-system-broken-into-testable-parts) | Each row names its test files; open them on `dev` |
| 4. Manual test cases with preconditions, steps, expected results, priority | [`manual-cases.md`](manual-cases.md), [section 6](#6-the-manual-test-cases) | Run any case by hand on https://libra-dev.up.railway.app |
| 5. Several testing metrics, measured | [Section 8](#8-metrics): pass rate, coverage, run time, test counts; [section 9](#9-the-search-quality-test-the-diploma-experiment): recall | `uv run pytest --cov` prints the coverage |
| 6. Qualitative findings | D-1, D-2 and D-3 in [section 7](#7-the-execution-report), with screenshots before and after the fix | Open `screenshots/TC-07.png`, `TC-09-99999.png` and `TC-19.png`, then the same names with `-retest` |
| 7. An execution report: defects, environment, retests, artifacts | [Section 7](#7-the-execution-report), with the retest round of 7 December | The run ids link to GitHub Actions logs; the fix PRs link their tests |
| 8. A professional testing tool, its setup and purpose | [Section 4](#4-tools-and-how-they-are-set-up): pytest, Playwright, Vitest, GitHub Actions | The configuration files linked in the table |
| 9. A Git repository with history and docs to reproduce | The repository; [section 11](#11-how-to-reproduce) | Follow section 11 |
| 10. A short technical report | [Section 1](#1-the-technical-report-in-short) | — |

### Maximum

| Requirement | Where it is | How to check |
|---|---|---|
| 1. A combined strategy (functional, non-functional, exploratory, regression), justified by risk | Section 3. Functional: all levels. Non-functional: security inputs, accessibility (`jsx-a11y`, role-based locators), memory (`test_indexer.py`), the Docker image checks. Regression: CI on every PR. Exploratory: TC-07, TC-09, TC-19 | The risk column of section 2 |
| 2. Test design techniques, and what they gave | [Section 5](#5-test-design-techniques): equivalence classes, boundary values, a decision table, a state diagram, error guessing | The named tests in `test_upload.py`, `test_librarian.py`, `test_indexer.py` |
| 3. Prioritization or risk-based testing, with measurable impact | Risk per part (section 2), priority per case (section 6). The high-risk parts have the most tests and the highest coverage: `rag/` 98.5 %, the routers 95.4 % | The coverage table in section 8 |
| 4a. Metrics collected, shown and explained | [Section 8](#8-metrics): 3 charts, with "what it says" | The PNG files in [`metrics/`](metrics/) |
| 4b. Metric collection automated | [`collect_metrics.py`](collect_metrics.py); `rag evaluate` and `rag report` for the search test | Run it (section 11) |
| 4c. Comparison of several test cycles, with conclusions | CI by month (section 8); 6 search methods and 2 question sets (section 9); the manual round of 3 December against its retest of 7 December (section 7) | `metrics/ci-monthly.csv`; `checks.md` on `dev` |
| 6. Automated checks (UI, API, static) with a sound structure | 1,006 server tests, 764 component tests, 77 browser tests, ruff, ESLint, tsc. Shared fixtures (`conftest.py`, `auth.setup.ts`, `epub_factory.py`) instead of page objects (section 4) | `uv run pytest`, `npm test` |
| 7. CI/CD runs the tests and keeps logs and artifacts | [`.github/workflows/ci.yml`](https://github.com/eugene-chekan/libra/blob/dev/.github/workflows/ci.yml): 4 jobs on every PR; a push to `dev` also publishes the image and Railway deploys it | [The Actions page](https://github.com/eugene-chekan/libra/actions/workflows/ci.yml) |
| 8. Charts and a summary | Section 8 (3 charts), section 9 (the recall chart), the summary table in section 1 | — |
| 9. Comparing methods, conclusions, recommendations | [Section 10](#10-comparing-the-testing-methods) | — |

Item 5 of the maximum (qualitative: exploratory sessions with charters,
heuristic evaluation) is not claimed. TC-07, TC-09 and TC-19 were exploratory, but
they were not run as timed sessions with charters.

## 13. What is not done yet

- **D-1, D-2 and D-3 are fixed** ([#235](https://github.com/eugene-chekan/libra/issues/235),
  [#236](https://github.com/eugene-chekan/libra/issues/236), [#237](https://github.com/eugene-chekan/libra/issues/237)), and the retest
  passed on 7 December. D-3 is fixed for TC-19, but 3 of 40 unanswerable
  questions still get passages (section 7).
- **Client coverage is not measured** (section 3).
- **Checks 3, 5 and 6 of the experiment** wait for the author's judgement.
- **The manual cases ran in two rounds** (3 and 7 December), both through a
  scripted browser. They have not been run by a second person.
