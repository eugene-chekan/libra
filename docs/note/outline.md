# The explanatory note: outline

**Status:** outline, 2026-12-07; updated 2026-12-09. The INTRODUCTION is
written, parts 1 and 2 are moved from the BA block into `note.md`, and parts
3 and 4 are written against `dev` at 70fdd46, then brought up to a24fec0
(`0.3.0.dev7`) later on 9 December: US-4.2 (#261), the method pick list,
`dense+descriptors` and "New chat" (#264), and the vectors read in batches
(#266). Then up to ce0ad38 (`0.3.0.dev9`, `main` 0.2.10): the file cache
dropped on the idle unload (#273), the reader's Librarian button fixed and
hints on its buttons (#279). **Length** (counted in the DOCX from
INTRODUCTION up to REFERENCES; guide 6.1 counts "printed characters with
spaces" and does not say whether footnotes count, so they are counted): on
9 December it was 56,446, over 54,000, and part 3 had 11 pages. The cut the
same day removed repeats, mostly of the introduction and of other sections,
and left **53,563**: body text 39,192, footnotes 6,510, tables 5,132,
captions 2,729; 47,053 without the footnotes. By part: introduction 5,568;
part 1 11,567; part 2 12,170; part 3 18,256; part 4 3,538; conclusion
2,464. The main text is pages 8–34, 27 pages; part 3 is pages 22–31,
part 4 pages 32–33 (since the abbreviations, 10 December). On 10 December
the new captions made it 53,521. On 15 December, after the containerization
review, it is **53,883** (part 3 18,577): 117 characters are left. Keep
any new text inside 54,000: count the DOCX from INTRODUCTION up to
REFERENCES, with the text of the tables, the captions and the footnotes. Since the first version: defects D-1, D-2 and D-3 are fixed and
retested, the Librarian has a measured minimum score, and the back-end,
front-end, database and testing blocks describe `dev` as it is. On 8
December the builder learned the note's form and Chicago footnotes, and
`note.md` has the parts in order, each still empty (see "Form").

The explanatory note (пояснительная записка) is the written part of the
bachelor project. The rules are the department's "Рекомендации по оформлению
пояснительной записки (2026-27)". This page calls it **the guide**, and cites
its points as "guide 4.2". The procedure of EHU (order 01-80) adds only
deadlines and the defense itself.

This page says what goes into each part of the note, where the text comes
from, how long the part may be, and what is still to write.

## Dates

| Date | What | Rule |
|---|---|---|
| Each week until then | Send the supervisor each part as it is done | guide 9.2 |
| **29 December 2026** | The final note goes to the supervisor: 5 working days before the pre-defense, with 1 January a holiday | guide 9.3 |
| 6–9 January 2027 | Pre-defense. Part 2 (the panel shows passages) must work | guide 9.1, 9.4 |
| 3 weeks before the defense | The supervisor admits the project, or not | guide 9.5 |
| 2 weeks before the defense | The note goes to the department, electronic only | guide 9.6 |
| 10 working days before | The reviewer gets the PDF, the repository links and a filled `review-template.docx` | guide 9.8 |
| 1–6 February 2027 | Defense: 15 minutes of talk, 30 minutes in all | guide 9.1, order 3.4 |

## Length

The main text is **20–30 pages, 36,000–54,000 characters with spaces**
(guide 6.1). One page is therefore 1,800 characters, about **300 English
words**. The word budgets below use that number. The title page, the
declaration, the abstract, the résumé, the references and the appendices do
not count.

| Part | Guide, pages | Budget, words | Source today | Words today |
|---|---|---|---|---|
| INTRODUCTION | 1–2 | 450–600 | **written** in `note.md` | 616 |
| 1. ANALYTICAL PART | 5–6 | 1,500–1,800 | **moved** to `note.md` | 1,825 (1,259 of prose) |
| 2. SYSTEM REQUIREMENTS | 6–7 | 1,800–2,100 | **moved** to `note.md` | 2,080 (1,611 of prose) |
| 3. TECHNICAL IMPLEMENTATION | 9–10 | 2,700–3,000 | **written** in `note.md` | 2,765 |
| 4. RETROSPECTIVE | 1.5–2 | 450–600 | **written** in `note.md` | 619 with the table, about 535 of prose |
| CONCLUSION | 1–1.5 | 300–450 | **written** in `note.md` | 432 |
| **Total** | **23.5–28.5** | **7,200–8,550** | | |

Count the characters of the built DOCX in Word, not the words of the
Markdown. Footnotes and captions count; the guide does not say otherwise.

## The parts, in order

Guide 3.1 fixes the order. Headings are exactly these, in capitals, centred,
bold, without "Chapter" or "Section" (guide 3.3, 7.4). INTRODUCTION,
CONCLUSION, REFERENCES and APPENDICES have no number (guide 7.5).

### Title page

From guide, appendix 1. Every line centred, no page number on it.

```
EUROPEAN HUMANITIES UNIVERSITY
Academic Department of Informatics
Informatics

YAUHENI CHEKAN
4th year student

A PASSAGE RETRIEVAL SYSTEM FOR AN E-BOOK LIBRARY USING
LLM-GENERATED SEMANTIC DESCRIPTORS

BACHELOR PROJECT

Supervisor: Assoc. Prof., PhD Sergei Audeychik

Vilnius, 2027
```

- The title must be **exactly** the approved wording.
- **To check:** the spelling of both names as the university writes them in
  English, and the form of the supervisor's title and degree. The BA block
  writes "Assoc. Prof. Audeychik Sergei, Candidate of Technical Sciences
  (PhD)".

### Declaration

Right after the title page, signed (guide 3.2, 10.1). The English text is in
guide appendix 3. It does not count in the length.

**Done** 10 December, page 2. `[[DECLARATION]]` in `note.md` makes the
builder write the form: the template's text with "bachelor" and "project"
chosen, the name and the title from the front matter on lines at the right,
and an empty line for the signature. Sign it by hand on the printed copy.

### Abstract and résumé

Each on its own page, each up to 2,000 characters (guide 2.3, appendix 2).
Not in CONTENTS, not counted.

- **Abstract** in English: name, title, 3–5 keywords (lower case, italic,
  in one line, with commas), then the object, subject, goal, objectives,
  methods and the result with its main numbers.
- **Résumé** in Russian, the same content. The Russian title is the approved
  one: «Система поиска фрагментов в электронной библиотеке с использованием
  семантических дескрипторов, генерируемых большой языковой моделью».
- **Done** 10 December, pages 3 and 4: the abstract is 1,907 characters and
  the résumé 1,988, with the name, the title and the keywords. The heading
  of the résumé is «Резюме», and the name in it is «Евгений Чекан».

### CONTENTS

Automatic, with page numbers. The builder already makes it.

### ABBREVIATIONS

Needed: the text uses more than one abbreviation 3 times or more (guide 3.1).
At least: ADR, API, BM25, CI, CPU, DBMS, EPUB, ER, FTS, HTTP, KPI, LLM, MRR,
RAG, RRF, SQL, UI. Add each term the text cannot explain in one line.

**Done** 10 December, pages 6–7: 52 rows of abbreviations and codes. A scan of the text from INTRODUCTION to the
end, outside code, links and citations, found every word with two or more
capitals. The list keeps the abbreviations, the codes (E, G, H, P, R, UC, US,
NFR) and the units MB/MiB, and leaves out product names (SQLite, DeepSeek)
and SQL keywords. "Terms" explains ten words the text uses in its own sense:
chunk, dense and hybrid search, embedding, the Librarian, MRR@10, recall@k,
semantic descriptor, source passage, Success@3. The builder now keeps a
table of 15 rows or fewer on one page. Check the list again after any new
text.

### INTRODUCTION — 450–600 words

**Written** in `note.md`: 616 words, exactly two pages in the built DOCX. Each
of the six items is a paragraph with a bold label, not a subheading, so
CONTENTS stays short. The goal and the objectives are word for word from the
BA block. Calibre's AI features are left out to fit two pages; section 1.3
covers them. Two sources were added for the methods: Efron (the bootstrap) and
Holm (the correction).

The plan it was written from:

Source: the Introduction of `docs/ba/ba.md`. Guide 4.2 lists six items. Three
are there, three are not.

| Item | State | What to do |
|---|---|---|
| Relevance and problem | there | Keep. Trim to about 200 words |
| Object and subject | **wrong form** | The object must be a process, never the app (guide 4.2). Today it is "the Librarian feature of Libra". A process: *finding the passages of a personal e-book library that answer a reader's question*. The subject: *retrieving those passages with LLM-generated semantic descriptors, compared with keyword, embedding and hybrid search* |
| Goal and objectives | there | Keep the goal and the 5 objectives word for word. The CONCLUSION answers each one |
| Research questions and hypotheses | **missing** | Required for a research project (guide 4.2, 5.3). Take H1–H3 from `experiment/protocol.md` §9 on `dev`, and name H4 as secondary |
| Methods | partly | Add the experiment's methods: a controlled comparison, recall@k and MRR, bootstrap intervals, randomization tests, the Holm correction |
| Scientific and practical significance | **missing** | New. Scientific: the first measurement of LLM-written descriptors for passage search in books, on fiction and non-fiction, with a frozen protocol. Practical: Libra's Librarian uses the winning method; the corpus, questions and code are public for others to repeat it |

### 1. ANALYTICAL PART — 1,500–1,800 words

**Moved on 8 December.** Pages 9–13 of the build, 5 pages. What changed
from Chapter 1 of `docs/ba/ba.md`:

- the analog table filled 0.65 of a page, close to the limit of guide 4.3.
  It is now the appendix "Comparison of analogs", and the text keeps its
  conclusion;
- the summary has the problems table, and the text is in the past tense
  where it tells what was before the project.

The plan was:

- 1.1 Current state; 1.2 Review of sources; 1.3 Analysis of analogs;
  1.4 Summary.
- Guide 4.3: the analog table goes to an appendix if it is longer than two
  thirds of a page. Leave a short conclusion and a reference in the text.
- Rename "Chapter conclusions" to a short summary paragraph (guide 3.4).

### 2. SYSTEM REQUIREMENTS — 1,800–2,100 words

**Moved on 8 December.** Pages 14–20 of the build, 7 pages. What changed
from Chapter 2 of `docs/ba/ba.md`:

- the stakeholder, assumption, non-functional and risk tables are the
  appendix "Stakeholders, constraints, non-functional requirements and
  risks". The text keeps a short summary of each;
- the key stories are US-4.1 and US-3.4. The full backlog is its own
  appendix;
- one picture stays in the text, the panel with passages; the fallback and
  the reader are in Appendix 1. On 10 December all three mockups were
  replaced by screenshots of the built application (six test books; the
  fallback is `dense+descriptors` with no descriptors stored);
- use cases UC-1 and UC-2 are shorter.

**Part 4 must name what changed since.** These parts state what was
specified. UC-1 asks the LLM for descriptors, and US-3.3 has a fallback. The
Librarian that was built uses `bm25+dense`, the cheaper method (see
"Compromises" under part 4).

The plan was:

Keep in the text (guide 4.4):

- vision, goals and KPI, stakeholders, scope and the solution concept — short;
- the list of epics with priorities, and 1–2 key user stories with acceptance
  criteria;
- use cases, non-functional and legal requirements, risks — short, and the
  summary.

Move to appendices: the full backlog (already Appendix A of the BA block), the
stakeholder table, the risk table, the non-functional requirements table,
full-size diagrams.

### 3. TECHNICAL IMPLEMENTATION — 2,700–3,000 words

**Written on 9 December**, against `dev` at 70fdd46. Pages 21–30 of the
build, 10 pages, with six figures and four tables. Each criterion is an ADR
with bold "Context.", "Decision." and "Alternatives." paragraphs. The
numbers in it were counted again that day: 1,041 server tests, 808
component tests in 89 files, 79 browser tests in 13 files, all passing in CI
on 70fdd46. Section 3.3 names the reader's new hooks (#251). Section 3.4
refers to Table 2.2, and does not repeat it.

**Updated later on 9 December** for a24fec0 (`0.3.0.dev7`). The counts again: 1,048
server tests at 95.6% coverage (5,580 lines, 247 not run), 826 component tests
in 89 files, 80 browser tests in 13 files. Image 3.3 is a new picture of the
panel, from a scratch instance with four test books, the same way as the
first. Section 3.5 says that `dense+descriptors` is a choice again, with its
cost per question (about 0.0002 USD: the 415 question calls of the
experiment cost about 0.08 USD). Section 3.6 gives the memory measured in
#266. The block documents (`docs/backend/`, `docs/frontend/`,
`docs/testing/`) still give the counts of 9 December.

**Updated again on 9 December** for ce0ad38 (`0.3.0.dev9`): 1,053 server
tests at 95.6% coverage (5,597 lines, 247 not run), 831 component tests in
89 files, 80 browser tests in 13 files. Section 3.3 says that a chapter link
closes the panel, the reader's button opens it again, and the reader's
buttons show their names on hover (#279; the hover sentence was cut again
for length). Section 3.6 gives the memory after the unload with the file
cache dropped: 106 MB instead of 669 MB (#273). The block documents and the
DB block's DOCX have the new counts.

The plan was:

This is the part with the most new writing. Guide 5.1 wants the architecture
and stack, **one subsection for each claimed criterion, in ADR form** (an ADR,
an architecture decision record, gives the context, the decision and the
alternatives considered), about 2,000 characters each, and the deployment.

Seven criteria are claimed. Business Analysis is covered by parts 1 and 2, so
it gets no ADR here. Its checklist goes to the appendix like the others.

| Subsection | Words | Source | Decision to write up |
|---|---|---|---|
| 3.1 Architecture and stack | ~450 | `docs/architecture.md`, `docs/containers.md` (Architecture, on `dev`) | One service: FastAPI server, React client built into it, SQLite. Why one process and one file |
| 3.2 Back-end | ~330 | `docs/backend/README.md` (2,890 words) | Routers → `library.py` → storage/epub layers; errors as JSON; structured logs; the Librarian's reply streamed from `app/librarian.py`, with indexing in a background thread |
| 3.3 Front-end | ~330 | `docs/frontend/README.md` (5,355 words) | React + TypeScript + Vite + Radix; state per page; the reader; the Librarian as a panel over any page, not a page of its own |
| 3.4 Database | ~330 | `docs/db/database.md` (7,486 words; 16 tables at revision `d80ab505a009` on `dev`) | SQLite with FTS5 and stored vectors, not a server DBMS or a vector database; Alembic migrations; the admin's settings as rows in `setting`, checked by one model |
| 3.5 AI Assistant and the experiment | ~800 | `experiment/protocol.md`, `experiment/runs/2026-11-27-main/report.md` and `summary.md` on `dev`; `experiment/no-answer/README.md` on `dev`; `docs/specs/librarian-search.md`; §9 of `docs/testing/README.md` | Which retrieval the Librarian uses, and why: `bm25+dense`, with `bm25` as the fallback; and when it shows nothing: a minimum score, measured |
| 3.6 Containerization | ~330 | `docs/containers/README.md`, `docs/containers.md` on `dev` | One image for amd64 and arm64, `python:3.12-slim`, the model downloaded at first use |
| 3.7 Testing | ~330 | `docs/testing/README.md` (6,155 words) | The test pyramid: pytest, Vitest, Playwright, 22 manual cases in two rounds, CI gates. The manual round found 3 defects; each was fixed with tests and retested |
| 3.8 Deployment | ~200 | `docs/containers.md`, `release.yml` | Docker Compose at home; Railway: `dev` → dev environment, `main` → production |

**3.5 is longer than the others on purpose.** It carries the research part
that guide 5.3 requires: the research question, the method, the baseline,
the success criteria fixed in advance, the results with metrics, and their
meaning. All of it exists:

- question and hypotheses: protocol §1 and §9;
- method: 40 books (20 fiction, 20 non-fiction), 415 questions (40 by hand,
  375 drafted and reviewed), six methods, recall@5, recall@10, MRR@10;
- baseline: `bm25+dense`, the usual hybrid (H2);
- criteria fixed in advance: the protocol, frozen as the tag
  `experiment-protocol-v1`, with its two recorded deviations (§14);
- results: the six-method recall@10 table, about a third of a page; the rest
  of `summary.md` goes to an appendix;
- meaning: descriptors did not help (H1, p = 1.00 and 0.75 after Holm), and
  lost clearly to the hybrid (H2, p = 0.001 and 0.003). A negative result is
  allowed when the method is correct (guide 5.3).
- a second, smaller measurement: when should the Librarian show nothing? The
  main run had only answerable questions, so manual case TC-19 found that a
  nonsense question got 3 passages (D-3). 40 unanswerable questions were
  written, and the rule was fixed before measuring: the lowest score that
  keeps 95% of a random half of the 415 answerable questions. That gives a
  cosine of 0.529. On the other half it keeps 95.7%; it refuses 37 of the 40;
  recall@10 of `bm25+dense` goes from 0.860 to 0.829. About a third of a
  page. Source: `experiment/no-answer/README.md` on `dev`.

**To decide with the supervisor:** whether this research may be its own
section, since guide 3.5 allows extra sections only with the supervisor's
agreement. If not, it stays inside 3.5 as above.

**Diagrams** (guide 5.2), all original and about this project:

| Diagram | Exists? | Where |
|---|---|---|
| Architecture or components | **done** | `diagrams/architecture.png`, drawn by `diagrams/part3.py` |
| ER diagram | **done** | The logical schema `blocks.png` in 3.4, and `er.png` full size in appendix 1. Both copied from `docs/db/diagrams/` |
| Sequence: a question to the Librarian | **done** | `diagrams/sequence-question.png`, drawn by `part3.py` from `app/librarian.py` on `dev` |
| Deployment | **done** | `diagrams/deployment.png`, drawn by `part3.py` |
| Recall@10 by method | **done** | `diagrams/recall.png`, copied from `experiment/runs/2026-11-27-main/` on `dev` |

All text in diagrams and screenshots must be English (guide 2.1).

Do not copy framework documentation (guide 5.6). Each ADR is about this
project's choice: why this, and what else was weighed.

### 4. RETROSPECTIVE — 450–600 words

**Written on 9 December.** Pages 31–32 of the build, 1.6 pages. It opens
with the four KPIs measured, then what is done, what is partly done and why,
the compromises, and a summary.

**The KPIs were measured on 9 December**, by a scratch script that is not in
the repository. It opened the experiment database read-only, as
`experiment/no-answer/measure.py` does:

- KPI-2: `bm25+dense` with the minimum-score check, 100 questions, on the
  author's computer (AMD, 16 logical CPUs): median 60 ms, p95 86 ms. NFR-01
  names a 4-core CPU; that machine was not used.
- KPI-3: the token counts of `descriptors.jsonl`, `query-descriptors.jsonl`
  and `questions/drafts.jsonl`, at $0.66 and $1.98 per million tokens: about
  $5.11, cached tokens counted at the full price. DeepSeek's own usage report
  is the final check.
- KPI-4: Success@3 from `ranks.csv` of the main run: `bm25+dense` 0.735,
  `bm25` 0.742, difference −0.7 points, percentile bootstrap −4.6 to +3.1
  (10,000 resamples, seed 20261122). **Not met.**

To repeat them, the script belongs in `experiment/` on `dev`, with its
output.

The plan was:

Source: the "What is not done yet" section of each block, and the list
below. Each "Partly" and "No" row of appendix 5 (the checklists) needs a line
here too: the analogs have no screenshots; the book grid has no sort
control; no reference tables and no database roles; no stored procedures,
views or masking; no exploratory sessions with charters; check 3 not judged
yet; the statement on the use of AI not written yet. Guide 5.4: what is done fully, what partly and why, what is left, and
the technical compromises. Any criterion that is not fully met goes here.

Done:

- all seven criteria; the experiment's main family of five tests.
- Part 2: the Librarian shows the passages search finds (#223, #224 on
  `dev`), and shows none when no passage scores 0.529 (#243). The back-end
  and front-end blocks say so since 8 December.
- defects D-1 and D-2 (#235, #236), found by the manual cases, were fixed
  (#242, #241) and retested on 7 December.

Partly done, and why:

- experiment checks 3, 5 and 6 need the author's judgement. Check 3 and 5
  have their tools (#216, #217); check 6 has its reading sheet. Say which
  are finished by 29 December;
- H4 (interpretive against factual questions) is secondary. Say whether it
  ran;
- client test coverage is not measured;
- the 22 manual cases ran in two rounds (3 and 7 December), both by a
  scripted browser, not by a second person;
- defect D-3 (#237) is fixed for the question that found it, and retested.
  But 3 of 40 unanswerable questions still get passages: "???", "aaaaaaa",
  and one about the Harry Potter books;
- ~~"Open in the reader" (US-4.2) is not built~~. Built on 9 December in
  #261 (0bf0591): the chapter, not the passage;
- the diploma work is on `dev` (version `0.3.0.dev4`), not yet released as
  0.3.0. `main`, the product, still gives the canned reply.

Compromises:

- `all` was 2.7 points better than `bm25+dense`, but needs an LLM call for
  every passage of every new book. The Librarian takes the cheaper method;
- SQLite: no roles, no views, no stored procedures (`database.md` 2.10);
- a few routers still query the database directly, against the layering rule;
- `pillow` is pinned with known issues until the experiment freeze ends;
- deviation 1 of the protocol: descriptors of 1 to 8 words.
- the minimum score gives up about 5% of the answerable questions to refuse
  most of the unanswerable ones. The scores of the two kinds overlap, so no
  value does both;
- the LLM API key is stored as plain text in the database, because the
  server must send it to the provider (`database.md` 2.8 and 2.10).

### CONCLUSION — 300–450 words

**Written on 9 December.** Page 33 of the build, just under one page. An
opening that answers the goal, five numbered findings in the order of the
objectives, then the answer to the research question, its limit (the
questions were written from known passages) and the next steps after the
diploma.

The plan was:

New. One finding for each of the five objectives in the introduction, in the
same order (guide 5.5). No repeat of the part summaries or the
retrospective.

1. Analysis: what retrieval the Librarian needs, what the analogs lack.
2. Requirements: the epics and the measured targets.
3. The retrieval module: chunking, BM25, embeddings, descriptors, RRF.
4. The comparison: the numbers, and H1–H3 accepted or rejected.
5. The panel: `bm25+dense` behind the Librarian, `bm25` as the fallback,
   and a measured minimum score below which it shows nothing.

### REFERENCES

**Chicago style, 16th edition, notes and bibliography** (guide 7.7, 7.8):
numbered footnotes in the text, "Ibid." for a repeat, and a list in
alphabetical order, Cyrillic sources first. Hanging indent 1.25 cm.

- Done on 8 December: `docs/note/references.md` holds the 39 sources of the
  BA and DB blocks, merged, as fields. The build writes them in Chicago
  style. The two blocks keep their own IEEE lists.
- Done on 9 December: the sources part 3 needs. Part 3 cites RRF, the
  embedding model's paper, the bootstrap, the significance tests, the Holm
  correction, SQLite FTS5, Alembic, and seven new ones: the ADR form
  (Nygard), FastAPI, TanStack Query, Radix, Docker's multi-stage builds, the
  test pyramid (Vocke) and Railway's environments.
- AI-generated text is cited only in a footnote, never in the list (guide
  appendix 5).
- Checked on 10 December, pages 35–38: 44 sources, every one cited, so the
  build gives no "never cited" warning. Codd, RFC 9106 and two SQLite pages
  came from the DB block and back no claim of the note, so they left
  `references.md`; SQLModel is now cited where part 3 argues from its
  session. Lewis 2020 got its pages and publisher from the NeurIPS
  proceedings' own citation file; Standard Ebooks got an access date. One
  author's sources now go by title, a shorter title first. No Cyrillic
  source, so the "Cyrillic first" rule has nothing to order. Main text with
  the new footnote: 53,652. The same day, at the user's choice, a repeated author
  became Chicago 16's 3-em dash "———." (14.63): eight entries.

### APPENDICES

Each starts on a new page, "APPENDIX 1" top right, with a title. They are
numbered in the order the text first refers to them (guide 7.9). Figures and
tables inside are numbered "П.1.2"; the note is in English, so the build
writes "A.1.2". The build warns if the order is wrong.

Appendices 1–4 are in `note.md` since 8 December, in this order: full-size
diagrams, comparison of analogs, stakeholders and the other large tables of
part 2, the full backlog. Part 3 added two on 9 December: 5, the checklists,
and 6, the experiment results in full. The ER diagram and the layouts for
US-3.3 and US-4.2 went into appendix 1, so the BA maximum "layouts for 3–4
key stories" holds. The rest below are
still to add, after them.

| Appendix | Required? | Source |
|---|---|---|
| 1. Full-size diagrams | **required** | BA Appendix B and the ER diagram (**done**) |
| 2. Comparison of analogs | if > 2/3 page | BA, section 1.3 (**done**) |
| 3. Stakeholders, constraints, non-functional requirements and risks | yes, as large tables | BA, Chapter 2 (**done**) |
| 4. Full backlog | **required** | BA, Appendix A (**done**) |
| Data dictionary (database schema) | optional | `docs/db/data-dictionary.md` |
| API reference | optional | `docs/frontend/api.md`, or a link to the live `/docs` |
| 6. Experiment results in full | optional | `summary.md`, `checks.md` on `dev` (**done**) |
| Manual test cases | optional | `docs/testing/manual-cases.md` |
| **5. Checklists, one per criterion** | **required** | **Done** 9 December: seven tables, from the rubric of each block, checked against `dev` at 70fdd46. Business analysis is checked against the department's BA requirements, and the AI assistant against what the topic application promised, because no rubric of its own was found |
| **7. User Guide** | **required** | **Done** 9 December: install with Docker, the household's accounts, adding books, a book's page and Kindle, the reader, and the Librarian (admin and reader). Six new screenshots from a scratch instance with four test books; the panel is Image 3.3. Part 3's deployment section refers to it. On 10 December the install moved to the published image `ghcr.io/eugene-chekan/libra-experimental`: two files downloaded with `curl`, no `git clone` and no build; checked in an empty folder (`0.3.0.dev9` healthy, `admin` signed in). A section "Set up Send to Kindle" gives the `LIBRA_SMTP_*` lines (Table A.7.1, Gmail as the example), the restart, and the reader's Amazon approval; checked with a local test mail server. The guide is now pages 56–62 |
| **8. Statements** | **required**, last | **Done** 10 December, pages 63–64: one table of AI tools for the whole project (Claude Code for the code, with the co-author counts of `main` and `dev`; Claude for the text, the diagram sources, the mockups and the screenshot scripts; DeepSeek as part of the method; Perplexity; NotebookLM as an analog), how each kind of image was made, the author's responsibility, the project type and the organisation's consent. The three mockups were replaced by real screenshots the same day, so no image needs an AI mark (guide 10.3) |

**The User Guide** (done, appendix 7, pages 56–62). The plan was: for a reader, not an expert: install
with Docker, the first admin, upload a book, read it, send it to a Kindle,
ask the Librarian, the admin's Librarian tab. Use screenshots of the real
app, with English text.

**The Statements** appendix (guide appendix 4) must cover the whole project,
not only the BA block (guide 4.8). The AI table today lists Claude for the
text and diagrams of the BA block only. It must also name what AI was used
for in the code, the tests and the other blocks, and in which parts. The
project is individual, so there is no contributions table. No organisation's
data is used.

## Form

**Decided on 8 December: `docs/build_docx.py` writes the Word footnotes
itself.** python-docx, the library it uses, has no footnotes, so the builder
adds the footnotes part of the DOCX on its own. `docs/chicago.py` writes each
source as a full note, a short note and a list entry. The other way was
pandoc with a Chicago style file. It was not chosen: pandoc is not installed,
it would need a filter for the title page, the figures and the captions, and
the BA and DB blocks would then be built by two different tools.

A header line `style: note` turns on the note's form. The BA and DB blocks
build exactly as before: their DOCX files are the same, byte for byte.

Each rule of guide section 7, and how the build meets it, is in the table in
[README.md](README.md#the-form-against-guide-section-7). Tests:
`docs/test_chicago.py` checks the forms against the guide's own examples
(appendix 5), and `docs/test_build_docx.py` builds a small note.

The text refers to a figure, a table or an appendix by a name, not by its
number: `{#kpi}` names it, `[[ref:kpi]]` writes its number. So the numbers
stay right when a table moves to an appendix. Table column widths come from
the printed text, so no word breaks in the middle. Both are in
[README.md](README.md#what-notemd-understands).

Still to do by hand:

| Rule | Guide | What is left |
|---|---|---|
| Declaration, abstract, résumé pages | 3.1 | The headings are in `note.md`, with `{.unlisted}`. The abstract, the résumé and the declaration are written (10 Dec); the declaration is signed by hand |
| A single figure or table is not numbered | 7.6 | The build numbers it. Check at the end |
| The file opens in Word | 7.1 | Only LibreOffice was tried. Check the first real build in Word |

The source of the note goes in `docs/note/`, in the same form as the BA and
DB blocks: `note.md`, `references.md`, `diagrams/`, built to
`docs/note/out/`. It stays on `docs/diploma`.

## Plan to 29 December

Done on 7–8 December, ahead of the plan: the three defects fixed and
retested, and the four blocks brought up to date with `dev`.

| Week | Work |
|---|---|
| 7–13 Dec | ~~Choose the citation tool and change the builder~~ (done 8 Dec). ~~Write INTRODUCTION~~ (done). ~~Cut parts 1 and 2 from the BA block~~ (done 8 Dec). Send parts 1–2 to the supervisor |
| 14–20 Dec | ~~Part 3: architecture, the six ADRs, the experiment, deployment. The diagrams~~ (done 9 Dec). Send part 3. ~~The checklists appendix~~ (done 9 Dec) |
| 21–27 Dec | ~~Part 4~~ (done 9 Dec), ~~CONCLUSION~~ (done 9 Dec), the appendices with ~~the User Guide~~ (done 9 Dec) and ~~the statements~~ (done 10 Dec), ~~the abstract and résumé~~ (done 10 Dec), ~~REFERENCES~~ (done 10 Dec) |
| 28–29 Dec | Read it through, check the length in characters, check every rule in "Form", send the final version |

## Questions for the supervisor

1. May the experiment be its own section, or does it stay inside 3.5?
2. The exact English form of the names on the title page.
3. Does Business Analysis need its own ADR, or do parts 1 and 2 cover it?
4. Where are `advisors-review.docx` and `review-template.docx`, and the EHU
   "Правила оформления письменных работ" (2025)? The guide names them but does
   not include them.
