---
style: note
title: A Passage Retrieval System for an E-book Library Using LLM-Generated Semantic Descriptors
author: Yauheni Chekan
year: 4th year student
department: Academic Department of Informatics
programme: Informatics
supervisor: Assoc. Prof., PhD Sergei Audeychik
place: Vilnius, 2027
file: Note_Chekan_Yauheni.docx
---

[[DECLARATION]]

# Abstract {.unlisted}

**Yauheni Chekan.** A Passage Retrieval System for an E-book Library Using
LLM-Generated Semantic Descriptors.

**Keywords:** *passage retrieval, semantic descriptors, large language models,
retrieval-augmented generation, e-book library*

The project builds Libra, a self-hosted e-book library, and chooses the
retrieval technique for its AI assistant, the Librarian, by a controlled
experiment. The object is the process of finding, in a personal e-book
library, the passages that answer a reader's question. The subject is
retrieval with semantic descriptors written by a large language model (LLM),
compared with keyword, embedding and hybrid search. The goal is to choose the
Librarian's retrieval technique by experiment. The objectives are to analyze
the domain and the analogs, to specify the requirements, to build the
retrieval module, to compare six retrieval configurations, and to connect the
best one to the Librarian panel.

The methods are analysis of documents and analogs, a literature review,
requirements engineering, automated and manual testing, and a controlled
experiment on 40 public-domain books and 415 questions, each written from one
known passage. BM25, text embeddings, LLM-written descriptors and their
hybrids by Reciprocal Rank Fusion were compared by recall@10, with paired
bootstrap intervals, randomization tests and the Holm correction, under a
protocol fixed in advance.

The descriptors did not help. They did not improve embedding search, and they
lost to the hybrid of BM25 and embeddings by 16.8 points of recall@10 in
fiction and by 11.6 in non-fiction. The hybrid found the source passage in the
first ten for 86.0% of the questions. The Librarian now uses this hybrid by
default: a search takes 86 ms at the 95th percentile, and each passage opens
the book in the reader at its chapter. The limit of the result is that the
test questions share many words with their passages.

# Резюме {.unlisted}

**Евгений Чекан.** Система поиска фрагментов в электронной библиотеке с
использованием семантических дескрипторов, генерируемых большой языковой
моделью.

**Ключевые слова:** *поиск фрагментов, семантические дескрипторы, большие
языковые модели, генерация с дополненным поиском, электронная библиотека*

В проекте создана Libra — электронная библиотека на собственном сервере
владельца, и с помощью контролируемого эксперимента выбран метод поиска для
её ИИ-ассистента, Библиотекаря. Объект — процесс
поиска в личной электронной библиотеке фрагментов, которые отвечают на вопрос
читателя. Предмет — поиск фрагментов с помощью семантических дескрипторов,
написанных большой языковой моделью (LLM), в сравнении с поиском по ключевым
словам, по эмбеддингам и гибридным поиском. Цель — экспериментально выбрать
метод поиска для Библиотекаря. Задачи: проанализировать предметную
область и аналоги, сформулировать требования, построить модуль поиска,
сравнить шесть конфигураций поиска и подключить лучшую к панели
Библиотекаря.

Методы: анализ документов и аналогов, обзор литературы, разработка
требований, автоматическое и ручное тестирование и контролируемый
эксперимент на 40 книгах из общественного достояния и 415 вопросах, каждый
написан по одному известному фрагменту. BM25, текстовые эмбеддинги,
дескрипторы LLM и их гибриды через Reciprocal Rank Fusion сравнивались по
recall@10, с парными бутстрап-интервалами, рандомизационными тестами и
поправкой Холма, по протоколу, зафиксированному заранее.

Дескрипторы не помогли. Они не улучшили поиск по эмбеддингам и уступили
гибриду BM25 и эмбеддингов 16,8 пункта recall@10 в художественной литературе
и 11,6 пункта в нехудожественной. Гибрид нашёл исходный фрагмент среди первых
десяти для 86,0 % вопросов. Теперь Библиотекарь по умолчанию использует этот
гибрид: поиск занимает 86 мс на 95-м процентиле, а каждый фрагмент открывает
книгу в читалке на своей главе. Ограничение результата: тестовые вопросы
имеют много общих слов со своими фрагментами.

[[TOC]]

# Abbreviations {-}

| Abbreviation | Meaning |
|---|---|
| AA | The middle level of conformance in WCAG |
| ADR | Architecture decision record |
| AI | Artificial intelligence |
| API | Application programming interface |
| ARM | A family of processors used in small, low-power computers; `arm64` in Docker |
| AS-IS, TO-BE | A process as it is today, and as it will be |
| BA | Business analysis: the first block of the project |
| BABOK | A Guide to the Business Analysis Body of Knowledge |
| BEIR | A benchmark of retrieval on varied text collections |
| BGE | BAAI General Embedding: a family of text embedding models |
| BM25 | Best Matching 25: a ranking of texts by the question's keywords |
| CC0 | Creative Commons Zero: a dedication of a work to the public domain |
| CI | Continuous integration: the tests that run on every pull request |
| CPU, GPU | Central processing unit, graphics processing unit |
| CSS | Cascading Style Sheets: the rules for how a web page looks |
| DBMS | Database management system |
| DDL | Data definition language: the SQL that creates tables |
| E1–E5 | The epics of the backlog |
| EPUB | Electronic publication: the open format of e-books |
| ER | Entity–relationship |
| FTS5 | Full-text search, version 5: SQLite's keyword index |
| G1–G3 | The business goals |
| GDPR | General Data Protection Regulation of the EU |
| H1–H4 | The hypotheses of the experiment |
| HTTP | Hypertext Transfer Protocol |
| HyDE | Hypothetical Document Embeddings |
| ID | Identifier |
| ISO/IEC | International Organization for Standardization / International Electrotechnical Commission |
| JSON | JavaScript Object Notation: a text format for data |
| KPI | Key performance indicator |
| LLM | Large language model |
| MB, GB | Megabyte, gigabyte: 10⁶ and 10⁹ bytes |
| MiB, GiB | Mebibyte, gibibyte: 2²⁰ and 2³⁰ bytes |
| MIT | The MIT License: a permissive software license |
| MoSCoW | Must have, Should have, Could have, Won't have this time: four levels of priority of a requirement; here, of a user story |
| MRR | Mean reciprocal rank |
| NFR | Non-functional requirement |
| ONNX | Open Neural Network Exchange: a file format of machine-learning models |
| ORM | Object–relational mapping |
| P1–P5 | The problems found in part 1 |
| R1–R6 | The risks of the project |
| RAG | Retrieval-augmented generation |
| RAM | Random-access memory |
| RRF | Reciprocal Rank Fusion |
| SDK | Software development kit |
| SMTP | Simple Mail Transfer Protocol: how mail is sent |
| SOLID | Five principles of object-oriented design |
| UC | Use case |
| UI | User interface |
| US | User story |
| USD | United States dollar |
| WCAG | Web Content Accessibility Guidelines |

## Terms {.unlisted}

| Term | Meaning |
|---|---|
| Chunk | A piece of a chapter of about 250 words; the unit that search returns |
| Dense search | Search by text embeddings; the method `dense` |
| Embedding | A list of numbers that a model computes for a text, so that texts with close meanings get close lists |
| Hybrid search | Search that joins the rankings of two methods by RRF, such as `bm25+dense` |
| Librarian | Libra's AI assistant: a panel that shows the passages of the reader's books that answer a question |
| MRR@10 | The mean of 1/rank of the source passage among the first ten results, with 0 when it is not there |
| Recall@k | The share of questions whose source passage is among the first k results |
| Semantic descriptor | A short phrase that an LLM writes about what a passage is about, such as “moral choice under pressure” |
| Source passage | The chunk that a test question was written from: the question's only correct answer |
| Success@3 | The share of questions whose source passage is among the three passages that the panel shows |

# Introduction {-}

**Relevance and problem.** Readers want to ask questions about their own
e-books, such as “Who is this man the author describes?” or “Which of my books
has a similar idea?” An AI assistant answers them with retrieval-augmented
generation (RAG): the system retrieves the passages that relate to the
question, and a large language model (LLM) writes the answer from them
[@lewis2020]. When retrieval misses, the model answers from memory, and the
reader cannot tell.

The problem: it is not known which retrieval technique finds the right
passage for the questions readers ask about books. RAG tools use text
embeddings by default, not measured on books. Yet two people choose the same
word for the same thing less than 20% of the time [@furnas1987], and fiction
often shows an idea without naming it. A newer technique has an LLM write
short *semantic descriptors* of each passage, such as “moral choice under
pressure.”[@willison2026] It targets this gap, but has not been measured on
books either. The problem matters now for Libra, the author's self-hosted
e-book library: its Librarian must choose its retrieval before it is built.

**Object and subject.** The object is the process of finding, in a personal
e-book library, the passages that answer a reader's question. The subject is
retrieving those passages with LLM-generated semantic descriptors, compared
with keyword, embedding, and hybrid search.

**Goal.** To choose, by a controlled experiment, the retrieval technique for
the RAG pipeline of Libra's Librarian, comparing LLM-generated semantic
descriptors with keyword, embedding and hybrid retrieval.

**Objectives:**

1. Analyze what retrieval the Librarian needs, and review existing AI reading
   assistants and retrieval methods.
2. Specify the requirements for the retrieval module and for showing its
   results in the Librarian panel.
3. Build the retrieval module: chunking of book text, BM25, text-embedding and
   descriptor search, and hybrid ranking with Reciprocal Rank Fusion.
4. Compare six retrieval configurations on 40 public-domain books with
   Recall@5, Recall@10 and MRR@10, separately for fiction and non-fiction and,
   if time allows, for factual and interpretive questions, with paired
   statistical tests.
5. Connect the best configuration to the Librarian panel, which shows the
   passages it retrieves.

**Research question and hypotheses.** Do LLM-written semantic descriptors help
find the passage that answers a reader's question in a library of books? The
hypotheses were fixed before any result existed, and are measured by
recall@10.

- H1. Embedding search with descriptors finds the answer more often than
  embedding search alone.
- H2. Embedding search with descriptors beats the usual hybrid of keyword and
  embedding search.
- H3. Descriptors help with fiction more than with non-fiction.
- H4, secondary. Descriptors help with interpretive questions (why, feelings,
  ideas) more than with factual ones.

**Methods.** Requirements: analysis of documents (the EPUB 3.3 specification
[@epub33], Standard eBooks files [@standardebooks]) and of Libra's code,
benchmarking of analogs, a literature review, and consultations with the
supervisor. Checking the solution: automated tests and manual test cases. The
experiment is a controlled comparison of six methods on 40 public-domain
books: BM25 [@robertson2009], text embeddings, descriptors, and their hybrids
by Reciprocal Rank Fusion [@cormack2009]. Each of the 415 questions comes from
one known passage, its only correct answer. Each comparison is paired, with a
bootstrap confidence interval [@efron1993], a randomization test
[@smucker2007], and the Holm correction over the five main tests [@holm1979].
The protocol was frozen before the first test question was run.

**Scientific and practical significance.** Scientific: a measurement of
LLM-written descriptors for passage search in books, on fiction and
non-fiction separately, under a protocol fixed in advance; the review in
section 1.2 found none before. Practical: Libra's Librarian searches with the
method chosen from the results, and the books, questions, code and results are
public for others to repeat the experiment.

# Analytical part

## Current state {#current}

### The existing system

Libra (versions 0.1.0 and 0.2.0) is a self-hosted web application for a
household's e-book library, with EPUB upload, shelves, tags and notes, an
in-browser reader, Kindle delivery and accounts. **These functions are not
part of the diploma's new work.** They are the platform the retrieval module
plugs into, and they set its limits: one server, no GPU, one SQLite database,
one Docker image for `amd64` and `arm64`.

Before the project, the Librarian had its chat panel, but its replies were
fixed text: nothing in Libra read the text of a book. The planned Librarian is
an agent with three tools [@libraarch], and each depends on the step the
diploma builds: given a question, find the right passages (Table [[ref:tools]]).

[[TABLE: The Librarian's planned tools and what each needs from retrieval {#tools}]]

| Tool | What it does | What it needs from retrieval |
|---|---|---|
| `search_library` | Finds books and passages for a question | Passages from the whole library |
| `answer_about_book` | Answers a question about one book | Passages from that book |
| `recommend_similar` | Suggests books like the current one | Passages or books similar in idea or style |

### Who is involved

Table [[ref:roles]] lists the people in the process and their part in it
before the project.

[[TABLE: Roles in the process before the project {#roles}]]

| Role | Part in the process |
|---|---|
| Reader | Has a question about a book; finds the answer alone, or not at all |
| Kindle owner | A reader on a Kindle, where search covers only the open book |
| Household administrator | Runs the server; will have to index the books and pay for the LLM |
| Author as developer of the Librarian | Must choose the retrieval technique before building the Librarian on it |

### How a question is answered without the Librarian

A reader guesses which book holds the answer, opens it in a reader app that
searches one book by keyword (Libra's reader cannot), and guesses the author's
words. If nothing is found, they try other words and other books, then give up
or ask a general chatbot, which answers from memory (Image [[ref:as-is]]; full
size in Appendix [[ref:diagrams]]).

[[FIGURE: as-is.png | AS-IS process: a reader looks for the answer to a question about a book (UML activity) {#as-is} | 9]]

### Where time and quality are lost

1. **The reader must know the author's words and the book.** Keyword search
   in one book at a time fails on questions about ideas [@furnas1987].
2. **AI tools answer from memory.** A general chatbot cannot see the reader's
   books, and Calibre's AI sees only metadata or the selected text, so their
   answers cannot be checked against the text [@calibrewhatsnew; @calibrellm].
3. **A Librarian built on an unmeasured retriever inherits its misses**, and
   the reader cannot see them.

### TO-BE process

The reader asks the Librarian in their own words. The retrieval module ranks
every passage of every book with the configuration that the experiment chose.
**In the diploma**, the panel shows these passages, with book and chapter, so
retrieval can be checked on its own. **After the diploma**, an LLM writes the
answer from the same passages, and every agent tool uses the same retrieval.

## Review of sources {#sources}

The review covers keyword retrieval, dense retrieval, LLM-based expansion,
and the evaluation of retrieval.

**Keyword retrieval.** BM25 ranks documents by how often the query words
appear in them, weighted by how rare each word is [@robertson2009]. It needs
no training, and on the BEIR benchmark it beats many neural models on
unfamiliar data [@thakur2021], but a passage that says the same thing in other
words gets nothing [@furnas1987]. *Conclusion:* BM25 is a baseline that every
new method must beat.

**Dense retrieval.** Dense retrievers encode the question and each passage as
vectors and rank by similarity; Karpukhin et al. showed that this beats BM25
on open-domain question answering [@karpukhin2020]. RAG puts an LLM on top of
such a retriever, so a passage the retriever misses cannot be used at all
[@lewis2020]. Small embedding models, such as the BGE family [@xiao2023], now
run on a CPU. *Conclusion:* embeddings are the second baseline, the model runs
locally on a CPU (NFR-01), and retrieval is measured on its own, before any
answer is generated.

**LLM-based expansion.** Doc2query generates likely questions for each
document before indexing [@nogueira2019]; HyDE asks an LLM for a hypothetical
answer and searches with its embedding [@gao2023]. Semantic descriptors combine
both ideas: an LLM describes each passage and each question with short
phrases, and search compares the phrases [@willison2026]. Matching a set of
query phrases against a set of passage phrases follows the late-interaction
idea of ColBERT [@khattab2020], and rankings are merged with Reciprocal Rank
Fusion (RRF), which needs no tuning [@cormack2009]. *Conclusion:* descriptors
are tested alone and merged with embeddings; because merging almost any two
rankings helps, the descriptor hybrid must also beat the usual BM25 +
embeddings hybrid (KPI-1).

**Where the sources stop.** Doc2query and HyDE were tested on web and
Wikipedia text, not books, and results on one kind of text do not carry over
to another [@thakur2021]. No source tests descriptors on fiction.
*Conclusion:* the experiment uses less famous books, keeps the title out of
the prompt (US-2.2), and reports results by genre and by question kind:
*factual* (“who is this man?”) and *interpretive* (“which chapter has a
similar idea?”).

**Evaluation.** Recall@k and mean reciprocal rank (MRR) are the standard
measures when each question has one known correct passage [@thakur2021]. For
two systems on the same questions, Smucker et al. recommend paired
randomization tests and bootstrap intervals [@smucker2007]. *Conclusion:* the
experiment uses these measures and tests (Epic E5).

Part 2 follows the BABOK Guide for stakeholder analysis and traceability
[@babok], and writes user stories in Cohn's form [@cohn2004].

## Analysis of analogs {#analogs-section}

No existing product is both a personal e-book library and an AI assistant over
the reader's own books, so the analogs come from two groups:

- **A. Personal e-book library managers:** **Calibre** [@calibre], the
  standard desktop manager, with optional AI features since 2025
  [@calibrewhatsnew]; **Calibre-Web** [@calibreweb], a self-hosted web
  interface over a Calibre library, named in the topic application; and
  **Kavita** [@kavita], a self-hosted reading server.
- **B. AI assistants over the user's own documents:** **AnythingLLM**
  [@anythingllm], open source and self-hosted; and **NotebookLM**
  [@notebooklm], a commercial Google service that answers only from uploaded
  documents, with citations.

Store-centered products, such as Google Play Books and Kindle features like
X-Ray [@kindlexray], were left out: they are built around books bought in the
store, not around a library of the reader's own files. Table [[ref:analogs]]
in Appendix [[ref:analogs-appendix]] compares the five analogs with Libra on
eight criteria.

**What is missing.** Group A manages the reader's books, but Calibre-Web and
Kavita cannot answer questions, and Calibre's AI never sees the text: it
answers from memory and shows no source. Group B answers, but it is not a
library: the books must be uploaded again into a separate tool, and
NotebookLM keeps them in Google's cloud. Neither group uses a retrieval
technique measured on books. No product offers **an assistant inside the
reader's own library whose retrieval was chosen by measurement on books**; the
diploma builds and measures that retrieval.

**What Libra takes from the analogs.** From NotebookLM: answers come only
from the reader's own sources, and each passage is shown as a citation that
opens its source (US-4.1, US-4.2). From AnythingLLM: one pool of all the books,
searched together on the reader's own server, with embeddings as the baseline
method. From Calibre: the LLM is optional, and search still works without it
(NFR-07). From Calibre-Web and Kavita: a self-hosted web library that the
household already uses, so the books are never uploaded again.

## Summary {#summary-1}

The analysis found five problems. Table [[ref:problems]] links each one to
the epic of part 2 that solves it and to the KPI that measures it.

[[TABLE: The problems found, and where part 2 answers them {#problems}]]

| ID | Problem | Epic | KPI |
|---|---|---|---|
| P1 | The Librarian's answers will depend on a retrieval technique that nobody has measured on books | E5 Retrieval experiment | KPI-1 |
| P2 | Interpretive questions do not share words with the text (the vocabulary problem), most of all in fiction | E2 Descriptors, E3 Retrieval | KPI-1 |
| P3 | Libra cannot read the text of its books; there is no retrieval layer for the Librarian to call | E1 Text indexing, E3 Retrieval | KPI-2 |
| P4 | An answer whose passages are not shown cannot be checked by the reader | E4 Librarian panel | KPI-4 |
| P5 | Retrieval must run on a home server without a GPU, at a low LLM cost | E1, E2 | KPI-2, KPI-3 |

**What the new solution must be able to do:** rank every passage of the
library for a question in the reader's own words, with the technique the
experiment shows to be best; return the passages through one call for the
Librarian's tools; and show them in the panel, on a CPU-only home server.

# System requirements

## Vision and goals {#vision}

**Vision statement.** For readers who keep their own e-book library, the Libra
Librarian answers questions about their books from the books' own text. Unlike
Calibre's AI, which answers from the model's memory, or assistants with a
default retriever, it finds its passages with a technique measured on books.

**Business goals.**

- **G1.** Choose the Librarian's retrieval technique by a reproducible
  experiment on books, by genre and, if time allows, by question kind.
- **G2.** Give the future Librarian one retrieval call that all its tools can
  use.
- **G3.** Make retrieval visible to readers now, within Libra's limits: one
  server, no GPU, low cost.

Table [[ref:kpi]] gives the four KPIs that measure these goals.

[[TABLE: Key performance indicators {#kpi}]]

| KPI | Measure | Baseline | Target | How it is measured |
|---|---|---|---|---|
| KPI-1 | Recall@10 of the panel's method on the test questions | Recall@10 of BM25 + embeddings, measured on the same questions in the same run | Higher than the baseline: the 95% paired bootstrap interval of the difference lies above 0 | `rag evaluate` and `rag report` on the frozen protocol |
| KPI-2 | Retrieval response time, 95th percentile | None: Libra cannot read book text | ≤ 2 s on the 40-book library | Timer around `rag.search`, 100 questions |
| KPI-3 | LLM cost to index the 40-book library | 0 USD: BM25 + embeddings run locally and need no LLM | ≤ 10 USD in total, ≤ 0.25 USD per book | Token usage saved with every LLM response |
| KPI-4 | Share of test questions where one of the three passages the panel shows is the source passage (Success@3) | Success@3 of BM25 alone, the keyword search a reader uses today, on the same questions in the same run | Higher than the baseline: the 95% paired bootstrap interval of the difference lies above 0 | `rag evaluate` with k = 3; shown live at the pre-defense on 10 test questions chosen before it |

## Stakeholders and users {#stakeholders-section}

Nine stakeholders were found. Table [[ref:stakeholders]] in Appendix
[[ref:requirements]] gives the interest and influence of each, and Image
[[ref:matrix]] in Appendix [[ref:diagrams]] places them on an
influence/interest matrix. High influence: the household administrator, the
author, the supervisor and the committee. The reader has medium
influence. The Kindle owner, DeepSeek and Standard eBooks have low influence.

**System users (actors):** Reader, Household administrator, Researcher, and,
after the diploma, the Librarian agent. External systems: the DeepSeek API,
and the embedding model, which runs inside the server.

**Persona 1: Mark, 52, a reader.** He reads long novels over weeks, forgets
who a character is, and remembers ideas but not their book. He wants the
book's own text as proof, not a summary that may be made up.

**Persona 2: Anna, 38, the household administrator.** She runs Libra on a
home server with 600 books, and will turn the search on only if it runs on her
CPU, costs a known one-time amount (about 0.1–0.2 USD a book), and keeps her
family's questions at home by default.

## Project scope {#scope}

**In scope (new in the diploma):**

- Chunking each EPUB into passages of 250–300 words, indexed by BM25, text
  vectors and LLM-written descriptors.
- Six search configurations (BM25, embeddings, descriptors, three RRF hybrids)
  behind one call, `search(question, method, k)`.
- The retrieval experiment on 40 public-domain books, with a report.
- The panel shows the top three passages of the best configuration, each
  opening the book at its chapter; search also works in the Docker image.

**Out of scope:**

- Libra's existing functions, except where the panel links to the reader.
- The rest of the Librarian, after the diploma: LLM-written answers, the
  tool-calling agent, and recommendations by style.
- Other chunk sizes and models, a local LLM, approximate vector indexes.

The main constraints are the deadline of the pre-defense on 6–9 January 2027,
one developer, a CPU-only server, an LLM budget of about 10 USD, and one
FastAPI server with one SQLite database. All assumptions and constraints are
in Table [[ref:assumptions]].

## Solution concept {#concept}

The retrieval module, the `rag` package of Libra's server, stores each book's
chunks in the same SQLite database as the books, each with a BM25 entry
(FTS5), a text vector from the local model `bge-base-en-v1.5`, and eight
descriptors written once by an external LLM. Each method ranks every chunk,
and RRF merges the rankings of a hybrid. One call, `search(question, method,
k)`, serves the panel now and the agent's tools later; the experiment runs the
same code, so its numbers describe the system in the demo (Image
[[ref:context]]). Table [[ref:index-alternatives]] compares the two places the
search index could live.

[[FIGURE: context.png | Context diagram {#context}]]

[[TABLE: Alternatives considered for the search index {#index-alternatives}]]

| Criterion | A. Separate vector database (Chroma) | B. Everything in Libra's SQLite (chosen) |
|---|---|---|
| Deleting a book | Two stores; a failed second delete leaves passages of a deleted book | One transaction removes the book and its chunks |
| BM25 | Needs a second library that rebuilds its index at every start | Built in (FTS5) |
| Search accuracy | Approximate index can miss true neighbors | Exact search: every chunk is scored |
| Dependencies | Extra service and dependency tree | None beyond the embedding library |
| Scale | Millions of vectors | About 1 million vectors (≈ 500 books) |

**Rationale.** B is simpler and safer for a household library, and exact
search removes approximate-index misses as a second cause of differences
between the methods. Its limit of about 500 books is recorded for after the
diploma.

## Functional requirements {#functional}

The work is split into five epics (Table [[ref:epics]]).

[[TABLE: Epics {#epics}]]

| ID | Epic | Goal | Priority |
|---|---|---|---|
| E1 | Book text indexing | G2, G3 | Must |
| E2 | Semantic descriptors | G1 | Must |
| E3 | Retrieval (configurations and the retrieval call) | G1, G2 | Must |
| E4 | Librarian panel shows passages | G3 | Must |
| E5 | Retrieval experiment | G1 | Must |

Every epic is Must, because each holds a part that the topic application
promises; priorities differ at the level of stories. The full backlog of 22
user stories (17 Must, 4 Should, 1 Could), with acceptance criteria in
Given/When/Then form and the order in which work is postponed, is in Appendix
[[ref:backlog]]. The two key stories:

**US-4.1 (Must).** As a reader, I want to ask the Librarian a question in my
own words, so that I see the passages of my books that answer it.

- *Given* the library is indexed, *when* I send a question, *then* I see up to
  three passages, each with the book title, the chapter title and an excerpt,
  within 2 seconds (NFR-01).
- *Given* no passage matches, *when* the search ends, *then* the panel says
  so, and shows no invented text.

**US-3.4 (Must).** As the developer of the Librarian, I want one retrieval
call, so that every future tool of the agent uses the same, measured
retrieval.

- *Given* an indexed library, *when* `search(question, method, k)` is called
  with any of the six configurations, *then* it returns at most `k` passages,
  each with the book, the chapter, the text and the score, best first.

Image [[ref:mockup]] shows US-4.1 in the built application, with six of the
test books. Images [[ref:mockup-fallback]] and [[ref:mockup-reader]] in
Appendix [[ref:diagrams]] show US-3.3 and US-4.2 in the same way. Table [[ref:trace]] traces each goal to its KPI, epics and
stories.

[[FIGURE: librarian-passages.png | US-4.1 in the application: three passages for a question {#mockup} | 9]]

[[TABLE: Traceability from goals to stories {#trace}]]

| Goal | KPI | Epic | Stories |
|---|---|---|---|
| G1 Choose retrieval by experiment | KPI-1 | E2, E3, E5 | US-2.1 – US-2.4, US-3.1 – US-3.2, US-5.1 – US-5.5 |
| G2 One retrieval call for the Librarian | KPI-2 | E1, E3 | US-1.1 – US-1.4, US-3.3, US-3.4 |
| G3 Retrieval visible in the panel | KPI-2, KPI-3, KPI-4 | E4 | US-4.1 – US-4.5 |

## Use case scenarios {#use-case-section}

The use case diagram (Image [[ref:use-cases]]) and the system sequence diagram
for UC-1 (Image [[ref:sequence]]) are in Appendix [[ref:diagrams]].

**UC-1. Find a passage by question.** *Actor:* reader. *Precondition:* the
reader is logged in, and the books are indexed with descriptors.
*Postcondition:* the question and the passages are saved in the reader's
conversation.

*Main flow:*

1. The reader types a question in the Librarian panel and sends it.
2. The system saves the question in the reader's conversation.
3. The system asks the LLM for five descriptors of the question.
4. The system ranks all chunks with the configured method and takes the top
   three.
5. The system streams the reply: three passages, each with the book, the
   chapter and an excerpt.
6. The reader selects a passage, and the reader opens the book at that
   chapter.

*Alternative flows:* **3a.** The LLM does not answer within 10 seconds: the
system ranks with BM25 + embeddings, which need no LLM, says so, and continues
at step 5. **4a.** Nothing matches: the system says that no passage was found
and suggests other words.

**UC-2. Index the library.** *Actor:* the household administrator (or the
researcher, for the test corpus). *Precondition:* the books are in Libra, and
the LLM API key is set. *Postcondition:* every chunk has a BM25 entry, a text
vector and 8 descriptors. *Main flow:* (1) the administrator runs `rag index`;
(2) the system stores each book's chunks, BM25 entries and vectors in one
transaction; (3) the administrator runs `rag describe`; (4) the system gets 8
descriptors per chunk from the LLM and saves each response; (5) it reports the
failures and the cost. *Alternative flows:* **4a.** A wrong key or an empty
balance stops the run at once. **4b.** After a crash, the next run skips
described chunks, so nothing is paid twice.

## Non-functional requirements {#nfr-section}

Ten non-functional requirements, each with a measure, are in Table
[[ref:nfr]]. The ones that shape the design are: search answers in 2 seconds
or less on a 4-core CPU (NFR-01); all vectors fit in 1 GB of memory (NFR-03);
the descriptors of the 40 books cost 10 USD or less (NFR-04); search works
without the LLM, with BM25 and embeddings (NFR-07); the Docker image runs on
`amd64` and `arm64` (NFR-08); and two evaluations of the same inputs give
identical result files (NFR-10). Their categories follow the ISO/IEC 25010
model [@iso25010].

## Legal and ethical requirements {#legal}

**Personal data.** The module adds one kind of personal data: the reader's
questions. A household running Libra for its own members is a purely personal
activity, outside the GDPR (Art. 2(2)(c)) [@gdpr], but the module follows its
principles: each conversation is private. Questions sent to the DeepSeek API
for descriptors leave the EU and may contain personal data, so the
administrator can turn the LLM off (search then uses BM25 + embeddings), and
the panel says that questions go to an external service.

**Consent of participants.** No interviews or surveys with other people were
conducted; the test questions were written by the author, or drafted by an
LLM and reviewed by the author or by Claude.

**Licenses and standards.** The test books are CC0 [@standardebooks]; the
embedding model `bge-base-en-v1.5` and Libra are MIT; `fastembed` is
Apache 2.0; the DeepSeek API is used under the provider's terms. The panel
follows WCAG 2.1 level AA [@wcag21] (NFR-09).

## Risks {#risks-section}

Six risks, with their probability, impact and mitigation, are in Table
[[ref:risks]]. Two are rated high. The schedule may slip (R2), because the
experiment, the panel and the text all fall between the BA defense and the
pre-defense; a fixed order of postponement (Appendix [[ref:backlog]]) decides
what moves first, and nothing promised in the topic application moves. And
the LLM may know famous books and describe the answer from memory (R4); the
test books are less famous, and the prompt holds no title and no author. A
negative result of the experiment (R1) is a valid result.

## Summary {#summary-2}

The specification fixes three goals and four KPIs, nine stakeholders, a scope
limited to the retrieval layer, the experiment and the panel, five epics and
22 user stories, two use cases, ten measurable non-functional requirements,
the legal basis for the new personal data, and six risks.

The result is checked against the KPIs of Table [[ref:kpi]], and the
acceptance criteria of the Must stories by automated tests and the
pre-defense demo.

# Technical implementation

Sections [[ref:backend]]
to [[ref:testing]] take one claimed criterion each, in the form of an
architecture decision record (ADR): the context, the decision, and the
alternatives that were weighed [@nygard2011]. Business analysis, the seventh
criterion, is parts 1 and 2. Appendix [[ref:checklists]] checks the requirements of each
criterion one by one.

The code is in a public repository [@librarepo]. The diploma's work is on
the branch `dev`, version `0.3.0.dev9`. The branch `main` is the released
product, version 0.2.10.

## Architecture and stack {#arch}

Libra is one service (Image [[ref:architecture]]). A FastAPI server answers
the API under `/api` and also sends the built web client, so the browser
talks to one address [@fastapi]. The data is one SQLite file and one folder
of EPUB files, both on one volume. The Librarian's indexer is a thread inside
the same server, not a second service.

[[FIGURE: architecture.png | The architecture: the client in the browser, and the layers of the server in one container {#architecture}]]

**Why one process and one file.** Libra runs in a household, on one
computer, for a few readers. A person installs it with one command, and a
backup is a copy of one folder. A database server, a search service or a
task queue would each be one more thing to install, secure and back up, and
none of them is needed at this size. The cost is scale: one transaction
writes at a time, and exact vector search stays fast up to about 500 books
(section [[ref:database]]).

Table [[ref:stack]] lists the main tools. All of them are free and open
source.

[[TABLE: The technology stack {#stack}]]

| Layer | Tools |
|---|---|
| Server | Python 3.12, FastAPI, uvicorn, SQLModel and SQLAlchemy, Alembic, argon2-cffi |
| Retrieval | SQLite FTS5 for BM25, fastembed with `bge-base-en-v1.5` on the CPU, NumPy |
| Experiment only | The DeepSeek API through the `openai` SDK, SciPy |
| Client | TypeScript, React 19, Vite, React Router, TanStack Query, Radix UI, epub.js |
| Tests | pytest, Vitest and Testing Library, Playwright |
| Delivery | Docker, GitHub Actions, GitHub Container Registry, Railway |

## Back-end {#backend}

**Context.** The server existed before the diploma (section
[[ref:current]]). The diploma adds the
retrieval layer and the Librarian's reply. The reply must find passages in a
few seconds, also while new books are being indexed, and it must not block
other requests.

**Decision.** Three layers (Image [[ref:architecture]]). The routers in
`app/routers/` read a request and turn named exceptions into HTTP status
codes. `app/library.py` and `app/librarian.py` hold the rules and know
nothing about HTTP. SQLModel sessions [@sqlmodel] and `app/storage.py` reach the data. An
error that no route handles becomes status 500 with a fixed sentence, and it
is logged with its traceback; every log line is one JSON object.

The Librarian's reply is a stream of server-sent events (Image
[[ref:sequence-question]]): a “searching” status, a “done” status that names
the method and the number of books searched, the text, and one citation for
each passage. The question is saved before the search starts, so a failed
reply loses nothing. Indexing runs in a background thread: an upload answers
at once, and search covers the books that are ready. When the embedding model
cannot be loaded, search falls back to BM25, and the status says so.

[[FIGURE: sequence-question.png | A question to the Librarian, as the server on `dev` answers it {#sequence-question} | 14]]

**Alternatives.** A task queue such as Celery was rejected for indexing. It
needs a broker and a second process for a job that one thread does.
WebSockets were rejected for the reply: the reply goes one way, and
server-sent events need only one HTTP response. A repository layer over
SQLModel was not added, because a session already is one. A few older
routers still query the database directly; part 4 names them.

## Front-end {#frontend}

**Context.** Readers use the library in a browser, on a laptop or a tablet.
The Librarian must be reachable from any page, and a citation must open the
book without losing the conversation.

**Decision.** A single-page application in React and TypeScript, built by
Vite. A page never calls the network itself. It calls a hook, and the hook
calls one of three services: `LibraApi`, `LibrarianService` or
`BookReader`. Each service is an interface with a real and a fake version.
The fake follows the server's rules, so every component test runs with no
server. Server data lives in the TanStack Query cache [@tanstackquery]. Only
the session and the Librarian's conversation are global client state, in two
React contexts. The reading page keeps its logic in two hooks,
`useOpenBook` and `useReadingPlace`, and only draws. The base components come from Radix UI, which gives correct
keyboard and screen reader behavior, restyled with Libra's own CSS
[@radix].

The Librarian is a panel over any page, not a page of its own (Image
[[ref:panel]]). The book's title opens the book's page under the panel, and
the panel stays open. The chapter opens the reader at that chapter (US-4.2).
The reader keeps the place where the reader stopped as its way back. The
click on the chapter closes the panel, because the reader fills the window;
the speech bubble in the reader's bar opens it again over the book. A “Search” list at the top of
the panel picks the method for the reader's own questions. It starts at the
admin's method, and the browser remembers the pick in its own storage
(`localStorage`). “New chat” starts an empty conversation; the old ones stay
saved.

[[FIGURE: librarian-panel.png | The Librarian panel: the “Search” list and “New chat” at the top; a nonsense question gets no passage, a real one gets passages with their book and chapter {#panel} | 15]]

**Alternatives.** Redux and Zustand were rejected. Almost all state is
server data, which the query cache already keeps and refreshes, and a store
would hold a second copy that could disagree with it. A Librarian page was
rejected, because the reader would leave the book or the shelf they were
looking at. The browser's `EventSource` was not used: it cannot send a
question in a POST request, so `HttpLibrarianService` reads the stream
itself.

## Database {#database}

**Context.** The database keeps the shared catalogue, each reader's own
rows, the accounts and sessions, the Librarian's conversations, and the
search index. A household installs it with no administrator.

**Decision.** SQLite, with 16 tables in six groups (Image
[[ref:logical-schema]]; the ER diagram is Image [[ref:er]] in Appendix
[[ref:diagrams]]). The search index lives in the same file as the books
(Table [[ref:index-alternatives]]). `chunk` holds the text, `chunk_fts` is
the FTS5 index that triggers keep in step with it [@sqlitefts5], and
`chunk_vector` holds one vector of 768 numbers for each chunk. So one
transaction deletes a book and everything that points at it. A chunk's
identity includes `chunker_version`, so chunks cut by old and new code never
mix, and search refuses to run on an incomplete index. Only Alembic
migrations, kept in Git, create the schema [@alembic]; `dev` is at revision
`d80ab505a009`. The Librarian's settings are rows in `setting`, read and
checked by one model, so an admin changes them while the server runs.

[[FIGURE: blocks.png | The logical schema: 16 tables in six groups {#logical-schema}]]

**Alternatives.** PostgreSQL was rejected: it is a second service, with a
port and a password, for a household of a few readers [@sqliteuse]. A vector
database next to SQLite was rejected for the reasons in Table
[[ref:index-alternatives]]. The limits are recorded: SQLite has no roles, no
views and no stored procedures, and the LLM key is plain text in the file.
Only the server opens the file, and that is its only protection.

## AI assistant: search and the experiment {#ai}

**Context.** The plan was to search with LLM-written semantic descriptors:
eight short phrases for each passage, matched with five phrases for the
question. A reader's question and the passage that answers it often share no
words [@furnas1987], and descriptors could bridge that gap. But they cost an
LLM call for every passage of every book, so the method had to beat cheaper
ones.

**Research question.** The four hypotheses of the introduction were tested on
recall@10, the share of questions whose source passage is in the first 10
results (Table [[ref:hypotheses]]).

**Method.** 40 public-domain books from Standard eBooks, 20 fiction and 20
non-fiction, were cut into 9,476 chunks of about 250 words. Each of the 415
questions was written from one known chunk: 40 by hand, and 375 drafted by
an LLM and then reviewed. Of the 386 drafts, the author reviewed 51 and
Claude 335. Six methods scored every chunk exactly:
`bm25`, `dense`, `descriptors`, and three fusions by reciprocal rank fusion
[@cormack2009]. `dense+descriptors` was the method under test, and
`bm25+dense` the baseline; `all` fuses all three. The embedding model was
`bge-base-en-v1.5` [@xiao2023], and DeepSeek wrote the descriptors at
temperature 0. Recall@5, recall@10 and MRR@10 were measured, with the paired
statistics named in the introduction.

**Criteria fixed in advance.** A protocol fixed the books, the chunks, the
prompts, the methods, the hypotheses and the statistics before any result
existed. It was frozen as the git tag `experiment-protocol-v1` on
22 November 2026. Five later changes are recorded as dated deviations.

**Results.** Table [[ref:hypotheses]] and Image [[ref:recall]] give the main
results. The full tables are in Appendix [[ref:results]].

[[TABLE: The hypotheses: differences of recall@10, in points {#hypotheses}]]

| Test | Comparison | Difference | 95% interval | p, Holm |
|---|---|---|---|---|
| H1 fiction | `dense+descriptors` vs `dense` | −1.4 | −8.2 to +5.3 | 1.00 |
| H1 non-fiction | the same | −4.3 | −11.1 to +1.9 | 0.75 |
| H2 fiction | `dense+descriptors` vs `bm25+dense` | −16.8 | −23.1 to −10.6 | 0.001 |
| H2 non-fiction | the same | −11.6 | −18.4 to −5.3 | 0.003 |
| H3 | H1 gain, fiction vs non-fiction | +2.9 | −6.3 to +12.1 | 1.00 |
| H4, secondary | H1 gain, interpretive vs factual | +7.8 | −1.4 to +17.0 | 0.12, not corrected |

[[FIGURE: recall.png | Recall@10 by method and genre, with 95% intervals, 415 questions {#recall} | 9]]

**Meaning.** Descriptors did not help: added to dense search, they changed
recall@10 by −1.4 and −4.3 points, and both intervals include zero (H1).
The method lost clearly to the usual hybrid in both genres (H2), and no
difference between the genres was found (H3). `bm25+dense` found the source
passage in the first 10 for 86.0% of the questions, and descriptors alone for
41.4%. One
reason for the strong BM25 is in the data: on average, 60% of a question's
words are in its source chunk. A real reader's questions may share fewer
words. The result is negative, but it is valid, because the method was fixed
before the data was seen.

**Why descriptors did not help.** Two checks help to explain the result, but
they do not prove its cause. First, the descriptors are mostly true: in 50
random chunks, the text supports 386 of the 400 descriptors, or 96.5% (205 of
216 in fiction, 181 of 184 in non-fiction). Second, 34 fiction questions were
reviewed that only one of two methods found: embeddings alone or descriptors
alone. Only embeddings found 20: in 13, names were lost and the rest was too
general, and in 7, the descriptors left out the detail. The prompts tell the
model not to use names. Only descriptors found 14: in 8, a descriptor named
the action or event, and in 6, the idea or feeling. BM25 had already found 12
of these 14. Claude made most of these judgements (deviations 4 and 5), and no
second person repeated them.

**Decision.** The Librarian searches with `bm25+dense` by default. It calls
no LLM, so it has no API cost and does not wait for one. `bm25` is the
fallback when the model is not loaded. An admin can set `bm25`, `dense` or,
while an LLM key is stored, `dense+descriptors`, and a reader can pick any of
them in the panel, so the method under test can be shown at the defense. A
new question then costs one LLM call, of about 0.0002 USD and up to 30 s; a
repeated one costs nothing. Only the 40 test books have chunk descriptors; any
other book is found by the `dense` half alone. When the LLM gives no
descriptors, the search falls back to `dense`, and the reply says why.

**When to show nothing.** Dense search always returns its nearest passages,
even for a question no book is about. A manual test case found this: a
nonsense question got three passages (section [[ref:testing]]). So a minimum
score was measured, with the rule fixed before measuring: the lowest cosine
that keeps 95% of a random half of the 415 answerable questions. That cosine
is 0.529. Table [[ref:no-answer]] checks it on the other half and on 40 new
questions that no book answers.

[[TABLE: The minimum score 0.529, checked {#no-answer}]]

| Questions | Result | Recall@10 of `bm25+dense` |
|---|---|---|
| Half a, 207, chose the score | 197 kept, 95.2% | 0.845 → 0.816 |
| Half b, 208, checks it | 199 kept, 95.7% | 0.875 → 0.841 |
| No answer in the books, 40 | 37 refused | — |

The scores of the two kinds of question overlap, so no minimum refuses every
question with no answer and keeps every other one.

**Alternatives.** `dense+descriptors` was the plan, and the data rejected
it. `all` was 2.7 points better than `bm25+dense`, but no hypothesis tested
that difference, and it needs an LLM call for every passage of every new
book. An LLM that writes the answer in its own words is left for after the
diploma. The panel shows the passages themselves, so the reader can check
them.

## Containerization {#containers}

**Context.** Libra must install with one command on a home computer, on
`x86_64` or `arm64`, and run on Railway. The image holds a Python server, a
built React client and the library that runs the embedding model.

**Decision.** One image, built from `backend/Dockerfile` in four stages
[@dockermultistage]. The first builds the client with Node. The second
builds a wheel with the client inside. The third installs the dependencies
from `uv.lock`. The fourth, the image itself, has no Node, no uv and no
source code. The base is `python:3.12-slim`. The image is 561 MB on disk and
133 MB to download. A rebuild after a server code change takes 3.4–4.5 s and
adds a layer of 2.5 MB. The container runs as the user `libra`, not `root`;
only on Railway, which mounts volumes as root, does a start script hand the
volume to `libra` first. The base images are pinned by digest, the compose
file requires a version tag, and CI scans the image with Trivy.
It has a health check on `/health` and a memory limit of 2 GiB in
`docker-compose.yml`, and it keeps the database, the books and the model on
one volume. Idle, the server uses 79 MiB; while it indexes books, up to
719 MiB. On Railway, one Experiment search over the 40 test books went past
the 2 GiB limit, to 2.29 GB, because the vectors were read as about 150,000
small objects at once; reading 1,000 rows at a time brought it to 1,020 MB.
The model, 0.21 GB, is downloaded at first use and unloaded after 5 idle
minutes, together with its file cache: after one Experiment search and the
unload, the container uses 106 MB instead of 669 MB. Secrets live only in `.env`, which Git ignores.

**Alternatives.** Alpine was rejected: `onnxruntime`, which runs the model,
has no package for Alpine's C library. The full `python:3.12` image is
1,602 MB, against 177 MB for the slim one, and nothing needs its compilers. A
one-stage build on the full image, kept only to be measured, gave 3,017 MB.
Separate containers for the client and the database were rejected for the
reasons in section [[ref:arch]]. A model built into the image would add
0.21 GB to every download, also for users who never turn the Librarian on.

## Testing {#testing}

**Context.** Libra accepts untrusted files and passwords. Its main feature
returns answers whose quality no pass/fail test can judge. So risk decides
the depth: the upload, the sign-in and the search get the most tests.

**Decision.** Five kinds of test (Table [[ref:tests]]), in the shape of the
test pyramid: many fast tests at the bottom, few slow ones at the top
[@vocke2018]. The three automated levels run in CI on every pull request. On
`main`, GitHub refuses a merge until all three pass. Server tests have a coverage gate of 90%.
Component tests run against the fake services. Browser tests run against a
real server, and on `dev` with the real embedding model. Each new rule is
checked by hand: break it, and see a test fail.

[[TABLE: The tests on `dev`, version `0.3.0.dev9`, 9 December 2026 {#tests}]]

| Kind | Tool | Tests | Result |
|---|---|---|---|
| Server unit and API | pytest | 1,053 | 95.6% coverage |
| Client components | Vitest, Testing Library | 831 in 89 files | All pass |
| Browser, with a real server | Playwright, Chromium | 80 in 13 files | All pass in CI |
| Manual cases | A written script, screenshots | 22 | 3 defects, fixed and retested |
| Search quality | The experiment | 415 questions | Section [[ref:ai]] |

The manual round on 3 December found three defects that the automated tests
had missed: the same book uploaded twice, a year such as 99999, and a
nonsense question that got “matching” passages. Each input is valid in form
but wrong in meaning. Each defect was fixed with a test first, and the retest
round on 7 December passed all 22 cases. The third defect led to the minimum
score of section [[ref:ai]].

**Alternatives.** Page objects were not used in the browser tests: shared
fixtures (`conftest.py`, `auth.setup.ts`, `epub_factory.py`) keep the tests
short at this size. Binary EPUB files were rejected as fixtures:
`epub_factory.py` builds each book in code, so a broken variant is one
argument away. The client's coverage is not measured yet (part 4).

## Deployment {#deploy}

Image [[ref:deployment]] shows where the code goes after a push. Every pull
request runs CI. Railway has two environments [@railway]. Each builds
`backend/Dockerfile` from its branch only after the branch's CI passes, and
each has a volume at `/app/data`. `production` builds `main`. `dev` builds
`dev` and runs the pre-defense demo. A merge into `main` that raises the
version publishes a release: a tag, a GitHub Release, and the image
`ghcr.io/eugene-chekan/libra` for `amd64` and `arm64`. A merge into `dev`
publishes `libra-experimental`. At home, `docker compose up -d` pulls the
version that `.env` names and starts one container. The two branches never share a database,
because `dev` has migrations that `main` does not. Appendix [[ref:guide]] is
the User Guide.

[[FIGURE: deployment.png | Deployment: CI, the images, the two Railway environments and a home computer {#deployment}]]

## Summary

Libra is one service: a FastAPI server that also sends the React client, one
SQLite file that holds the search index next to the books, and a background
thread that indexes new books. Each decision above chose fewer moving parts
for a household of a few readers, and each one names its limit.

The experiment gave a negative result, so the Librarian searches with
`bm25+dense` and shows nothing below a measured minimum score. Part 4 says what is done fully, what partly, and how
the built system differs from the requirements of part 2.

# Retrospective

This part compares what part 2 planned with what was built and measured on
`dev` at commit 70fdd46, and again after the changes up to ce0ad38
(`0.3.0.dev9`).

## Results against the KPIs {#kpi-results}

Table [[ref:kpi-table]] gives the four KPIs of Table [[ref:kpi]]. The last
three were measured on 9 December: KPI-2 on the author's computer, with 16
logical CPUs; KPI-3 from the token counts in the logs, at DeepSeek's
off-peak prices; KPI-4 from the ranks of the main run, with a paired
bootstrap.

[[TABLE: The KPIs, measured {#kpi-table}]]

| KPI | Target | Result | Met |
|---|---|---|---|
| KPI-1 | Recall@10 above `bm25+dense` | The method under test: −16.8 and −11.6 points (H2) | No |
| KPI-2 | ≤ 2 s at the 95th percentile | 86 ms, over 100 questions | Yes |
| KPI-3 | ≤ 10 USD; ≤ 0.25 USD per book | About 5.1 USD; 0.13 USD per book | Yes |
| KPI-4 | Success@3 above `bm25` | 0.735 against 0.742: −0.7 points, interval −4.6 to +3.1 | No |

Both quality KPIs were missed. KPI-1 was missed because descriptors did not
help (section [[ref:ai]]), so the panel uses the baseline itself. KPI-4
shows that in the first three results, the hybrid finds no more source
passages than word search alone. The hybrid is a little ahead at ten results
(0.860 against 0.843), but the panel shows three. An admin can switch the
method to `bm25`; a larger set of real questions should decide the default.
KPI-2 is for the default method; `dense+descriptors` adds an LLM call.

## What is done

- All seven criteria: each requirement is met, or its gap is named.
- The experiment, as frozen, with five recorded deviations. Check 3: all 806
  passages found for 50 random questions are judged, 780 by Claude (deviation
  3). Recall@5 is under-counted by up to 6 points; the order of the methods
  holds. Check 5: the text supports 386 of 400 descriptors, 96.5%; Claude
  marked 373 of them (deviation 5). Check 6: the causes of 34 failed searches
  are grouped; Claude suggested them and the author accepted them (deviation
  4).
- The Librarian shows the passages search finds, and none below a measured
  minimum score.
- The three defects of the manual cases: fixed with a test first, and
  retested.
- US-4.2: a passage opens the reader at its chapter, and the place where the
  reader stopped is kept.

## What is partly done, and why

- **The judgements of checks 3, 5 and 6** are complete, but most of them are
  Claude's, not the author's. No second person repeated them.
- **The minimum score** refuses 37 of the 40 questions with no answer. The
  scores of the two kinds overlap, so “???”, “aaaaaaa” and a question about
  the Harry Potter books still get passages.
- **Testing.** The client's coverage is not measured. The manual cases ran
  twice, by a scripted browser, not by a second person.
- **The `arm64` image** is built by CI, but CI does not run it.
- **Changed from part 2.** UC-1 asks the LLM only when `dense+descriptors` is
  picked. A failed call then falls back to `dense` after up to 30 s, not to
  BM25 + embeddings after 10 s (US-3.3). A passage opens at the start of its
  chapter (Image [[ref:mockup-reader]]), not at the passage itself as the
  first layout of US-4.2 did: the chunker keeps no place inside a chapter.
- **Not released.** The work is on `dev` (`0.3.0.dev9`); `main` still gives a
  fixed reply.

## Technical compromises

- The choice of `bm25+dense` over `all`, and the minimum score, are the
  trade-offs of section [[ref:ai]].
- SQLite has no database roles, views or stored procedures. The LLM key is
  plain text in the file, because the server must send it to the provider.
- The older routers that list users and edit a book still query the
  database directly, against the layering rule.
- `pillow` stays at a version with known issues while the experiment's
  `fastembed` 0.9.0 is frozen. Libra never passes it an image.

## Summary

The search is fast and cheap: 86 ms for a search, and about 5 USD for the
descriptors of 40 books. Both quality KPIs were missed for one reason: an
LLM's description of a passage did not find it better than its own words.
All six checks of the protocol are done; Claude made most of the judgements
in checks 3, 5 and 6.

# Conclusion {-}

The goal of the work is reached. The retrieval technique for the Librarian
was chosen by a controlled experiment, and it is the hybrid of BM25 and text
embeddings, not LLM-written descriptors. Each objective gave one result.

1. **Analysis.** No analog combines a personal e-book library with an
   assistant that answers from the reader's own books and shows the passage.
   Library managers search titles and keywords, and document assistants use
   embeddings that were never measured on books. The vocabulary problem,
   strongest in fiction, made semantic descriptors the candidate worth a
   test.
2. **Requirements.** Five epics and 22 user stories, 17 of them Must, and four
   KPIs, each with a baseline and a target: recall@10 above the hybrid, a
   search in 2 s or less, and an LLM cost of 10 USD or less for 40 books.
3. **The retrieval module** is built into Libra. It cuts each chapter into
   chunks of about 250 words, and searches them by BM25 in SQLite FTS5, by
   text embeddings on the CPU, and by eight LLM-written descriptors per
   chunk. Reciprocal Rank Fusion joins any of these lists. The 75,752
   descriptors of 9,476 chunks cost about 5 USD.
4. **The comparison** on 415 questions rejected the method under test.
   Descriptors did not improve dense search (H1: −1.4 and −4.3 points of
   recall@10, both intervals include zero). They lost to the hybrid by 16.8
   points in fiction and 11.6 in non-fiction (H2), and helped neither genre
   more (H3). The hybrid found the source passage in the first ten for 86.0%
   of the questions. The secondary gain for interpretive questions (H4,
   +7.8 points, p = 0.12) is not significant.
5. **The Librarian panel** searches with `bm25+dense` by default, falls back
   to `bm25` when the model is not loaded, and shows nothing when no passage
   reaches the measured score 0.529. A search takes 86 ms at the 95th
   percentile. Each passage opens the reader at its chapter, and a reader can
   still pick the tested method to compare it.

So the answer to the research question is no. On these books and questions,
descriptors written by an LLM did not help to find the passage that answers
a question, and the cheaper hybrid was the right choice. The limit of this
answer is the questions: each was written from a known passage and shares
many words with it, and a real reader's question may share fewer. The next
steps, after the diploma, are to measure the methods on questions from real
readers, and then to let an LLM write answers from the passages the Librarian
finds.

# References {-}

[[REFERENCES]]

# Appendices {-}

# Appendix: Full-size diagrams {#diagrams}

[[FIGURE: as-is.png | AS-IS process: a reader looks for the answer to a question about a book (UML activity), full size]]

[[FIGURE: stakeholder-matrix.png | Influence/interest matrix of the stakeholders {#matrix} | 11]]

[[FIGURE: context.png | Context diagram, full size]]

[[FIGURE: use-cases.png | Use case diagram, full size {#use-cases}]]

[[FIGURE: sequence-uc1.png | System sequence diagram for UC-1, full size {#sequence}]]

[[FIGURE: librarian-fallback.png | US-3.3 in the application: `dense+descriptors` was picked, no book has descriptors, so the line above the reply says that `dense` ran {#mockup-fallback} | 9]]

[[FIGURE: librarian-reader.png | US-4.2 in the application: the link of the first passage in Image [[ref:mockup]] opened its chapter {#mockup-reader} | 9]]

[[FIGURE: er.png | ER diagram of the database on `dev`, revision `d80ab505a009` {#er}]]

# Appendix: Comparison of analogs {#analogs-appendix}

[[TABLE: Five analogs and Libra, by criterion {#analogs}]]

| Criterion | Calibre (A) | Calibre-Web (A) | Kavita (A) | AnythingLLM (B) | NotebookLM (B) | Libra |
|---|---|---|---|---|---|---|
| Keeps and manages the reader's own EPUB files | Yes | Yes | Yes | No | No | Yes |
| Accepts EPUB files as a source for questions | No: the AI gets only metadata or the selected text | — | — | Yes [@anythingllmtypes] | Yes | Yes |
| Answers questions about the content of books | Yes, from the LLM's memory of the book, or about selected text | No | No | Yes | Yes, only from the uploaded sources | Passages now; answers after the diploma |
| Works across the whole library | Keyword search; the AI discusses only selected books, by metadata | Yes, metadata search only | Yes, metadata, bookmarks and the reader's own highlights only [@kavitasearch] | Yes, one workspace | One notebook, limited number of sources | Yes |
| Retrieval by meaning, not only by keywords | No: the AI does no retrieval | No | No | Yes (embeddings) | Yes (method not published) | Yes (embeddings + descriptors) |
| Shows the source passages | Keyword hits; AI answers show none | No | No: only passages the reader highlighted | As citations | As citations | Yes, with book and chapter |
| Retrieval technique measured on books | No | No | No | No | Not published | Yes (the experiment) |
| Self-hosted; books and questions stay at home | Yes; local LLMs possible | Yes | Yes | Yes | No | Yes (LLM optional) |

# Appendix: Stakeholders, constraints, non-functional requirements and risks {#requirements}

[[TABLE: Stakeholders {#stakeholders}]]

| Stakeholder | Interest | Influence |
|---|---|---|
| Reader | Answers about their own books that can be checked against the text | M |
| Kindle owner | Ask about the book they read on the device, which gives no such help | L |
| Household administrator | Index the library once; low cost; no reader data leaves home without consent | H |
| Author as developer of the Librarian | A retrieval layer chosen on evidence, behind one stable call | H |
| Author as researcher | A valid, repeatable comparison of the techniques | H |
| Diploma supervisor | A sound experiment and a working demo; agrees the scope | H |
| Diploma committee and experts | The criteria of the topic application are met | H |
| DeepSeek (LLM provider) | API usage under its terms | L |
| Standard eBooks (book source) | Correct use of its CC0 books | L |

[[TABLE: Assumptions and constraints {#assumptions}]]

| Type | Statement |
|---|---|
| Constraint (deadline) | The experiment's results are ready for its expert assessment, which must happen before the pre-defense; the panel works for the pre-defense on 6–9 Jan 2027 |
| Constraint (resources) | One developer; a CPU-only server; an LLM budget of about 10 USD |
| Constraint (platform) | The module lives inside Libra: one FastAPI server, one SQLite database, one Docker image |
| Assumption (data) | Standard eBooks files are CC0 and stay available; the exact 42 files are kept on a GitHub release with their `sha256` |
| Assumption (API) | The DeepSeek API stays available at about the September 2026 price; every response is saved, so the evaluation never calls it again |

[[TABLE: Non-functional requirements {#nfr}]]

| ID | Category | Requirement and measure | Linked to |
|---|---|---|---|
| NFR-01 | Performance | Search answers in ≤ 2 s at the 95th percentile on the 40-book library (9,476 chunks, about 76,000 descriptor vectors), on a 4-core CPU | KPI-2, US-4.1 |
| NFR-02 | Performance | Text indexing of the 40 books takes ≤ 30 min on the same CPU | US-1.2 |
| NFR-03 | Capacity | All vectors of the 40-book library fit in ≤ 1 GB of memory | KPI-2 |
| NFR-04 | Cost | Descriptors for the 40-book library cost ≤ 10 USD | KPI-3, US-2.1 |
| NFR-05 | Security | The LLM API key never appears in a log line or an error message (checked by a test) | US-2.3 |
| NFR-06 | Privacy | Each reader sees only their own conversation (another's returns 404) | US-4.1 |
| NFR-07 | Availability | Search works without the LLM API, with BM25 + embeddings | US-3.3 |
| NFR-08 | Portability | The Docker image runs search on `linux/amd64` and `linux/arm64` | US-4.4, US-4.5 |
| NFR-09 | Usability | The panel meets WCAG 2.1 level AA and works at a width of 360 px | US-4.1, US-4.2 |
| NFR-10 | Reproducibility | Two evaluations of the same saved inputs give byte-identical result files | KPI-1, US-5.4 |

[[TABLE: Project risks {#risks}]]

| ID | Risk | Probability | Impact | Mitigation | Dependency |
|---|---|---|---|---|---|
| R1 | Descriptors do not beat the baselines | M | M | A negative result is valid; every hypothesis is answered with an interval; the panel uses the best method found | Experiment results |
| R2 | The schedule slips: the experiment, the panel and the thesis text all fall between the BA defense and the pre-defense | H | H | A fixed order of work to postpone first (Appendix [[ref:backlog]]): Could and Should stories, then optional analyses; nothing promised in the topic application is dropped | University deadlines |
| R3 | The LLM provider changes the model, the price or the JSON output | M | M | A pilot checks both before the full run; every response is saved; the protocol records the model version | DeepSeek API |
| R4 | The LLM knows famous books and describes the answer from memory | M | H | Less famous books; no title or author in the prompt; named in the report | Book choice |
| R5 | One correct chunk per question under-counts correct results | H | M | A 50-question sample where every relevant chunk is judged by hand | Test questions |
| R6 | The embedding model does not run, or runs too slowly, on `arm64` | L | M | `arm64` test build on every dependency change | Docker, ONNX Runtime |

# Appendix: Full backlog {#backlog}

[[TABLE: User stories, with acceptance criteria and priority]]

| ID | Epic | User story | Acceptance criteria | MoSCoW |
|---|---|---|---|---|
| US-1.1 | E1 | As the researcher, I want each book split into chunks of whole paragraphs, so that each chunk is one passage that a question can be answered from | Given an EPUB, when it is chunked, then only body chapters are used, no chunk crosses a chapter, no chunks overlap, and none is over 450 tokens. | Must |
| US-1.2 | E1 | As an administrator, I want one command to index the library, so that its text can be searched | Given books without chunks, when I run `rag index`, then each book's chunks, BM25 entries and vectors are stored in one transaction, and indexed books are skipped. | Must |
| US-1.3 | E1 | As an administrator, I want a deleted book's chunks removed with it, so that search never shows a book that is gone | Given an indexed book, when it is deleted, then its chunks, vectors and descriptors are removed, also when a new book later reuses its id. | Should |
| US-1.4 | E1 | As an administrator, I want new uploads indexed for search, so that every book can be found | Given a new upload, when indexing finishes, then its passages are found by BM25 and by embeddings. | Could |
| US-2.1 | E2 | As an administrator, I want descriptors written for every chunk, so that search by descriptors works | Given chunks without descriptors, when I run `rag describe`, then each gets exactly 8 descriptors, and failures are counted after 3 retries. | Must |
| US-2.2 | E2 | As the researcher, I want descriptors written from the passage text only, so that the LLM describes the passage, not a book it remembers | Given a chunk, when descriptors are requested, then the prompt holds no title and no author, and exactly 8 descriptors of 2–6 words are saved. | Must |
| US-2.3 | E2 | As an administrator, I want every LLM response saved, so that a crash or a rerun never pays twice | Given a crash during `rag describe`, when I run it again, then finished chunks are skipped and no saved response is lost; the API key appears in no log. | Must |
| US-2.4 | E2 | As the researcher, I want the descriptor prompt tuned on books outside the test set, so that the prompt is not fitted to the test | Given the 2 pilot books, when the prompt is tuned, then no test book is used, and the final prompt is recorded in the protocol. | Must |
| US-3.1 | E3 | As the researcher, I want passages ranked by BM25, by embeddings and by descriptors, so that each method can be compared on the same questions | Given a question, when it is searched with each single method, then every chunk is scored and the top k are returned. | Must |
| US-3.2 | E3 | As the researcher, I want rankings merged with RRF, so that the hybrids can be compared with the single methods | Given two or three rankings, when they are merged, then each chunk scores Σ 1/(60 + rank) over each list's top 100. | Must |
| US-3.3 | E3 | As a reader, I want search to work when the LLM is unavailable, so that I can still find passages | Given the LLM API does not answer within 10 seconds, when I ask a question, then the search uses BM25 + embeddings, and the panel says that a simpler search was used. | Should |
| US-3.4 | E3 | As the developer of the Librarian, I want one retrieval call with the method and the number of passages as arguments, so that every future agent tool uses the same, measured retrieval | See section [[ref:functional]]. | Must |
| US-4.1 | E4 | As a reader, I want to ask the Librarian a question in my own words, so that I see the passages of my books that answer it | See section [[ref:functional]]. | Must |
| US-4.2 | E4 | As a reader, I want to open a found passage in the book, so that I can read it in context | Given a passage in the results, when I select it, then Libra's reader opens that book at that chapter. | Must |
| US-4.3 | E4 | As an administrator, I want to choose the search method in the settings, so that the panel uses the experiment's winner | Given a method set in the settings, when a reader asks, then that method ranks the chunks. | Should |
| US-4.4 | E4 | As an administrator, I want search to work in the Docker image, so that I can run it on my server | Given the image on `amd64`, when a reader asks a question, then passages are returned. | Must |
| US-4.5 | E4 | As an administrator with an ARM server, such as a Raspberry Pi, I want search to work in the `arm64` image, so that I can run it on that server | Given the image on `arm64`, when a reader asks a question, then passages are returned. | Should |
| US-5.1 | E5 | As the researcher, I want to write hand questions before any result exists, so that the questions do not favour one method | Given the frozen chunker, when I run `rag hand-question`, then I see a random chunk and record a question and its kind. | Must |
| US-5.2 | E5 | As the researcher, I want LLM-drafted questions reviewed one by one, so that only valid questions are used | Given a draft, when I review it, then I keep, edit or drop it, and a drop records its reason. | Must |
| US-5.3 | E5 | As the researcher, I want the protocol frozen and tagged before the full run, so that the analysis cannot follow the results | Given the protocol, when it is committed, then it is tagged `experiment-protocol-v1` before any final result exists. | Must |
| US-5.4 | E5 | As the researcher, I want one command to evaluate every configuration, so that the results can be repeated | Given the frozen protocol and the saved descriptors, when I run `rag evaluate`, then the rank of the source chunk is written for every question and configuration, and a second run gives byte-identical files. | Must |
| US-5.5 | E5 | As the researcher, I want intervals and tests for each hypothesis, so that the conclusions are sound | Given a run, when I run `rag report`, then each hypothesis has a 95% bootstrap interval and a Holm-corrected p-value, per genre. | Must |

**Order of postponement (risk R2).** If the schedule slips, work moves after
the pre-defense in this order: the Could story (US-1.4); the Should stories
(US-1.3, US-3.3, US-4.3, US-4.5); then three optional analyses: the check of
descriptor accuracy, the review of failed questions, and the analysis by
question kind. Nothing promised in the topic application moves.

# Appendix: Checklists, one per criterion {#checklists}

Each table checks one of the seven claimed criteria, one requirement at a
time. The requirements are the department's rubric for the criterion. The
AI assistant table checks what the topic application promised for it.
“Yes” means the requirement is met and described. “Partly” and “No” say
what is missing, and part 4 says why. The state was checked against `dev` at
commit 70fdd46, on 9 December 2026, and again later that day, after the
changes up to ce0ad38 (`0.3.0.dev9`). The code is on the branch `dev`. The
folders `docs/db/` and `docs/testing/` are on the branch `docs/diploma`.

[[TABLE: Business analysis {#check-ba}]]

| Requirement | Where | State |
|---|---|---|
| Relevance and problem; the goal and 3–5 objectives; object and subject; methods | Introduction | Yes |
| How the task is solved today, who takes part, where time is lost; an AS-IS diagram and a short TO-BE | Section [[ref:current]], Table [[ref:roles]], Image [[ref:as-is]] | Yes |
| 10 or more sources, 3 or more scientific, one citation style; recent sources and standards | Section [[ref:sources]]; the list of references, in Chicago style | Yes |
| 3 or more analogs, a table of 5 or more criteria, and what is missing | Section [[ref:analogs-section]], Table [[ref:analogs]] | Yes |
| The analogs tried out, with screenshots | Section [[ref:analogs-section]] | Partly. Compared from their documentation and code; no screenshots |
| The problems found, each linked to an epic or a KPI | Table [[ref:problems]] | Yes |
| Vision and business goals; 2–4 KPIs with a baseline and a target | Section [[ref:vision]], Table [[ref:kpi]] | Yes |
| Stakeholders with interest and influence; the users; 1–2 personas | Section [[ref:stakeholders-section]], Table [[ref:stakeholders]], Image [[ref:matrix]] | Yes |
| In scope and out of scope; 3–5 assumptions and constraints | Section [[ref:scope]], Table [[ref:assumptions]] | Yes |
| The solution and a context diagram; two alternatives with a reason | Section [[ref:concept]], Image [[ref:context]], Table [[ref:index-alternatives]] | Yes |
| Epics, user stories, MoSCoW, Given/When/Then criteria for every Must story | Section [[ref:functional]], Table [[ref:epics]], Appendix [[ref:backlog]] | Yes |
| Layouts for 3–4 key stories; traceability from goal to epic to story | Images [[ref:mockup]], [[ref:mockup-fallback]] and [[ref:mockup-reader]], screenshots of the built application; Table [[ref:trace]] | Yes |
| Two use cases with actor, precondition, main and other flows; a sequence diagram | Section [[ref:use-case-section]], Images [[ref:use-cases]] and [[ref:sequence]] | Yes |
| Measurable non-functional requirements, linked to KPIs and stories | Section [[ref:nfr-section]], Table [[ref:nfr]] | Yes |
| Personal data and its legal basis, licenses; WCAG 2.1 AA | Section [[ref:legal]] | Yes |
| 5 or more risks with probability, impact, mitigation and dependency | Section [[ref:risks-section]], Table [[ref:risks]] | Yes |
| What the requirements fix, and how the result is checked against the KPIs | Section [[ref:summary-2]] | Yes |
| The full backlog; the diagrams at full size | Appendices [[ref:backlog]] and [[ref:diagrams]] | Yes |
| A statement on the use of AI | Appendix [[ref:statements]], Table [[ref:ai-tools]] | Yes |

[[TABLE: Back-end {#check-backend}]]

| Requirement | Where | State |
|---|---|---|
| A modern framework | FastAPI on uvicorn, section [[ref:arch]] | Yes |
| A database and an ORM | SQLite; SQLModel on SQLAlchemy; Alembic migrations | Yes |
| Layered architecture | Section [[ref:backend]], Image [[ref:architecture]] | Yes. A few older routers still query the database directly |
| SOLID | `storage.py` and `epub.py` (single responsibility); `rrf()` in `rag/search.py` (open/closed); `FakeEmbedder` (Liskov); the `Embedder` protocol (interface segregation); FastAPI `Depends` (dependency inversion) | Yes |
| API description | The OpenAPI page `/docs` and `/openapi.json`, made from the code | Yes |
| Global error handling | One handler: status 500 with a fixed sentence, logged with its traceback; named exceptions become 404, 409 and others | Yes |
| Logging | One JSON object per line, with named events; no passwords, tokens or questions in the log | Yes |
| Production deployment | Railway, section [[ref:deploy]] | Yes |
| Test coverage of at least 70% | 95.6% on `dev`, 96.8% on `main`, by `pytest-cov`; CI fails below 90% | Yes |

[[TABLE: Front-end {#check-frontend}]]

| Requirement | Where | State |
|---|---|---|
| Architecture diagram, approach, and why this stack | Section [[ref:frontend]], Image [[ref:architecture]], Table [[ref:stack]] | Yes |
| API documentation; user flows | The OpenAPI page `/docs`; the Librarian's flow in Image [[ref:sequence-question]] | Yes |
| Components, pages, services and hooks | `web/src/`: 73 component files in 15 folders; three services, each with a real and a fake version | Yes |
| Routing with 3–4 routes or more | React Router: ten pages, two redirects and two guards that check the session and the admin role | Yes |
| Local and global state | TanStack Query for server data; two React contexts; the Librarian's method pick in `localStorage` | Yes |
| A real API, data types, one place for requests | `request()` in `HttpLibraApi.ts` for every call; `api/types.ts`; TypeScript in strict mode | Yes |
| A bundler; reusable and layout components; a UI kit | Vite; `widgets/`; `AppShell` and `AdminLayout`; Radix UI with Libra's own styles | Yes |
| Controlled forms and validation | The question box and the “Search” list; `BookEditForm` with `checkBookFields` | Yes |
| Lists, search, filters and sorting | The message list and the book grid; search by title or author; filters by shelf and tag | Partly. No sort control: the grid is sorted by title |
| Responsive layout | Below 768 px the sidebar is a drawer and the panel fills the screen; `e2e/shell.spec.ts` | Yes |
| ESLint, Prettier, basic logging | CI fails on a lint error or a bad format; failed requests and crashes go to the console | Yes |
| A global error handler, clear messages, 401, 403, 404 and 500 | `request()`, `ErrorBoundary`, `messageFor()`, `ErrorBlock` | Yes |
| A loading state for every action | `Skeleton`; the streamed reply | Yes |
| Unit tests of 3 or more key components | `LibrarianPanel`, `LoginScreen`, `BookEditForm`, `AddBookModal`; 831 tests in 89 files | Yes |
| 1–2 end-to-end tests | `librarian.spec.ts`, `auth.spec.ts`; 80 tests in 13 files | Yes |
| Forms, states and API logic tested | `BookEditForm.test.tsx`, `LibrarianPanel.test.tsx`, `HttpLibrarianService.test.ts` | Yes |
| No inline styles without a reason; a CSS architecture | One CSS Module per component, shared values in `tokens.css`; 15 inline styles, each a value computed at run time | Yes |
| No secrets in the code, no `any`, no unhandled API errors, no static pages | The session is an `HttpOnly` cookie; ESLint forbids `any`; every request goes through `request()` | Yes |

[[TABLE: AI assistant {#check-ai}]]

| Promised in the topic application | Where | State |
|---|---|---|
| Book text cut into chunks | `rag/chunking.py`: whole paragraphs, about 250 words, never across a chapter | Yes |
| BM25 full-text search with stemming | SQLite FTS5 with the `porter` tokenizer, section [[ref:database]] | Yes |
| Text embeddings | `bge-base-en-v1.5` through fastembed, on the CPU | Yes |
| Semantic descriptors written by an LLM | `rag/descriptors.py`: 75,752 descriptors for the 40 test books, by DeepSeek | Yes. The Librarian uses them with `dense+descriptors`, for the 40 test books (section [[ref:ai]]) |
| Hybrid ranking by reciprocal rank fusion | `rrf()` in `rag/search.py`; three hybrid methods | Yes |
| The best method in the interface | `bm25+dense` by default, the best method that needs no LLM; a reader can pick the others in the panel | Yes |
| The panel answers a question with the passages found | Image [[ref:panel]], Image [[ref:sequence-question]]; no passage below the score 0.529; each passage opens the reader at its chapter | Yes |
| The embedding model works in the Docker image, on `amd64` and `arm64` | Section [[ref:containers]]; CI's browser tests on `dev` use the real model | Yes |

[[TABLE: Database {#check-database}]]

| Requirement | Where | State |
|---|---|---|
| Data dictionary; ER diagram; a clear logical schema | Image [[ref:logical-schema]], Image [[ref:er]]; `docs/db/data-dictionary.md` | Yes |
| A DDL script; the structure made by migrations, kept in Git | `docs/db/schema.sql`; Alembic, `backend/alembic/versions/`, run at start-up | Yes |
| A modern relational DBMS, with the choice argued | SQLite 3, section [[ref:database]] and Table [[ref:index-alternatives]] | Yes |
| Third normal form; enough tables and kinds of relationship | 16 tables: one to many, many to many, optional, one to one | Yes |
| Primary and foreign keys; NOT NULL, UNIQUE, CHECK; meaningful types | Six CHECK constraints, four unique indexes, two unique constraints | Yes |
| How integrity and transactions are kept | One transaction deletes a book with its chunks; foreign keys on every connection | Yes |
| Test data with edge cases; scripts for reference tables | `docs/db/test-data.sql`, the tests, the 40 experiment books | Partly. Libra has no reference tables |
| Roles `app_read`, `app_write`, `admin` | Roles exist in the application | Partly. SQLite has no database roles |
| No superuser; rights kept up to date; hashed passwords | The server runs as the user `libra`; a test fails if an API route is left open; Argon2id | Yes |
| No plain-text passwords; no loose JSON without a model | The JSON columns each have a model | Yes. The LLM key is plain text in the file |
| Several DBMS or data layers, if needed, with reasons | Not needed: Table [[ref:index-alternatives]] | Yes |
| Indexes, triggers and user-defined functions | Indexes with reasons; three triggers keep the FTS5 index in step; a replaced `lower()` | Yes |
| Stored procedures, views, masking of personal data | — | No. SQLite has no stored procedures; views and masking are not done |

[[TABLE: Containerization {#check-containers}]]

| Requirement | Where | State |
|---|---|---|
| A Dockerfile for each service | `backend/Dockerfile`: Libra is one service, section [[ref:arch]] | Yes |
| `.dockerignore`, `docker-compose.yml`, `.env.example` | The repository root | Yes |
| No keys or passwords in the repository | `.env` is ignored by Git; every secret in `.env.example` is empty | Yes |
| Each image: purpose, base and why, size, optimizations | Section [[ref:containers]]: `python:3.12-slim`, 561 MB, four build stages | Yes |
| Each container: role, ports, volumes, variables, health check, limits | Section [[ref:containers]]; `docs/containers.md` lists every variable | Yes |
| Health check; resource limits; not running as root | `HEALTHCHECK` on `/health`; 2 GiB memory limit; `USER libra`, also for `docker exec` | Yes |
| Pinned versions | Base images by digest; `uv.lock`; a required image tag, set to the version in `.env.example` | Yes |
| A clean stop | The indexer stops after the book in hand; `stop_grace_period: 30s` | Yes |
| Known vulnerabilities | Trivy in CI fails on a fixable critical one | Yes |

The containerization rows were checked again at commit 30f3a94
(`0.3.0.dev11`), on 15 December 2026, after an expert review of this block.
| An architecture scheme | Images [[ref:architecture]] and [[ref:deployment]] | Yes |
| Minimum RAM and CPU | 1 CPU core and 1 GB of RAM; 2 cores and 2 GB recommended | Yes |
| Metrics: build time, size before and after, cold start | Section [[ref:containers]]: 561 MB, against 3,017 MB for a one-stage build; a cold start of 1.52–2.04 s | Yes |
| The image checked on every pull request | The `docker` job in `.github/workflows/ci.yml` | Yes |

[[TABLE: Testing {#check-testing}]]

| Requirement | Where | State |
|---|---|---|
| A structured workflow, qualitative and quantitative | Section [[ref:testing]], Table [[ref:tests]]; CI on every pull request | Yes |
| Scope, goals, entry and exit criteria, from risk | The test plan, `docs/testing/README.md` section 3 | Yes |
| A breakdown of the system into testable parts | The same, section 2 | Yes |
| Manual cases with preconditions, steps, expected results, priority | 22 cases in `docs/testing/manual-cases.md` | Yes |
| Several metrics, measured; qualitative findings | Coverage, pass rate, run time, test counts, recall; defects D-1 to D-3 with screenshots | Yes |
| An execution report: defects, environment, retests | The round of 3 December and the retest of 7 December | Yes |
| A professional tool, its setup and purpose; a repository to reproduce | pytest, Vitest, Playwright, GitHub Actions | Yes |
| A combined strategy; test design techniques; risk-based priority | Equivalence classes, boundary values, a decision table, a state diagram, error guessing | Yes |
| Metrics shown, collected by a script, compared over cycles | `docs/testing/collect_metrics.py`; CI by month; two manual rounds; six search methods | Yes |
| Exploratory sessions with charters | — | No. Three cases were exploratory, but not run as timed sessions |
| Automated checks with CI, logs and artifacts | Three test levels, ruff, ESLint, tsc; four CI jobs | Yes |
| Comparing the methods, with recommendations | `docs/testing/README.md` section 10 | Yes |
| Promised: the experiment with six methods, recall@5, recall@10, MRR@10, bootstrap intervals, the randomization test with the Holm correction | Section [[ref:ai]], Appendix [[ref:results]] | Yes |
| Promised: on a random sample, every relevant passage marked by hand | Check 3 of the protocol: the 806 passages found for 50 random questions are judged | Partly. The author judged 26 of them and Claude 780 (deviation 3 of the protocol) |

# Appendix: Experiment results in full {#results}

The main run `2026-11-27-main`, on 415 questions: 208 in fiction and 207 in
non-fiction. Recall@k is the share of questions whose source chunk is in the
first k results. MRR@10 is the mean of 1 / rank, where a rank past 10 counts
0.

[[TABLE: Recall@5, recall@10 and MRR@10, by method and genre {#results-table}]]

| Method | Genre | Recall@5 | Recall@10 | MRR@10 |
|---|---|---|---|---|
| `bm25` | all | 0.781 | 0.843 | 0.681 |
| | fiction | 0.793 | 0.865 | 0.684 |
| | non-fiction | 0.768 | 0.821 | 0.677 |
| `dense` | all | 0.651 | 0.747 | 0.537 |
| | fiction | 0.582 | 0.688 | 0.448 |
| | non-fiction | 0.720 | 0.807 | 0.627 |
| `bm25+dense` | all | 0.788 | 0.860 | 0.664 |
| | fiction | 0.745 | 0.841 | 0.611 |
| | non-fiction | 0.831 | 0.879 | 0.718 |
| `descriptors` | all | 0.345 | 0.414 | 0.249 |
| | fiction | 0.293 | 0.346 | 0.201 |
| | non-fiction | 0.396 | 0.483 | 0.297 |
| `dense+descriptors` | all | 0.627 | 0.718 | 0.486 |
| | fiction | 0.611 | 0.673 | 0.461 |
| | non-fiction | 0.643 | 0.763 | 0.511 |
| `all` | all | 0.802 | 0.887 | 0.649 |
| | fiction | 0.793 | 0.875 | 0.629 |
| | non-fiction | 0.812 | 0.899 | 0.669 |

The 40 hand-written questions and the 375 drafted ones order the methods
differently (Table [[ref:sets]]). `bm25` leads the hand set and `all` the
drafted set, and `dense` and `dense+descriptors` change places. On both
sets, `descriptors` is last, and `dense+descriptors` is below `bm25+dense`. On average, 66%
of the words of a hand-written question are in its source chunk, and 59% of
a drafted one.

[[TABLE: The methods by recall@10, on the hand set and the drafted set {#sets}]]

| Place | Hand set, 40 | Recall@10 | Drafted set, 375 | Recall@10 |
|---|---|---|---|---|
| 1 | `bm25` | 0.975 | `all` | 0.877 |
| 2 | `all` | 0.975 | `bm25+dense` | 0.853 |
| 3 | `bm25+dense` | 0.925 | `bm25` | 0.829 |
| 4 | `dense+descriptors` | 0.825 | `dense` | 0.763 |
| 5 | `dense` | 0.600 | `dense+descriptors` | 0.707 |
| 6 | `descriptors` | 0.425 | `descriptors` | 0.413 |

# Appendix: User Guide {#guide}

This guide is for the people who run Libra at home and read with it. It
follows `dev`, version `0.3.0.dev11` (commit 30f3a94). The rest of this note
describes `0.3.0.dev9`; the two versions differ in how the container is run,
not in the screens. The pictures
come from a fresh installation of `0.3.0.dev7` with four books from Standard
eBooks; the screens in them have not changed since.

## Install Libra

Libra runs in Docker, a program that starts other programs in a closed box
called a container. One container holds the whole of Libra. The image, the
ready-made program for that container, is built from `dev` on every merge,
for `x86_64` and `arm64`. It is published on the GitHub Container Registry
as:

```
ghcr.io/eugene-chekan/libra-experimental
```

No source code and no build are needed, only two small files.

**What you need.** A computer with Docker and Docker Compose, on `x86_64` or
`arm64` (for example, a Raspberry Pi 5). At least 1 CPU core and 1 GB of
memory; 2 cores and 2 GB are better. No graphics card is needed.

**Steps.**

1. Make a folder for Libra and go into it:

   ```
   mkdir libra
   cd libra
   ```

2. Download the file that describes the container and the example
   settings. Then copy the example to your own settings file, `.env`. On
   Windows, type `curl.exe` instead of `curl` in PowerShell.

   ```
   curl -fsSLO https://raw.githubusercontent.com/eugene-chekan/libra/30f3a94/docker-compose.yml
   curl -fsSLO https://raw.githubusercontent.com/eugene-chekan/libra/30f3a94/.env.example
   cp .env.example .env
   ```

3. Open `.env` in a text editor. Write a password after
   `LIBRA_ADMIN_PASSWORD=`. The first start makes an administrator called
   `admin` with this password. To send books to a Kindle, also fill in the
   `LIBRA_SMTP_` lines, as “Set up Send to Kindle” below says. `LIBRA_PORT`
   changes the port, 8000 by default. Leave `LIBRA_IMAGE_TAG` as it is: it
   names the version to run, `0.3.0.dev11`.
4. Download the image, about 133 MB, and start Libra:

   ```
   docker compose pull
   docker compose up -d
   ```

5. Wait until `docker compose ps` shows `healthy`, a few seconds. Then open
   `http://localhost:8000` in a web browser on the same computer. On a phone
   or another computer at home, use the computer's address in the home
   network instead of `localhost`, for example `http://192.168.1.6:8000`.

**Your data.** The database, the books and the search model are kept in one
Docker volume, shown as `libra_libra_data` by `docker volume ls`, so they
stay when the container is replaced. A copy of this volume is a backup of
everything.

**A newer version.** Set `LIBRA_IMAGE_TAG` in `.env` to the newer version,
then run `docker compose pull` and `docker compose up -d`. The database is
brought up to date when the server starts. A version's tag always names the
same build, so Libra changes only when you change this line.

These steps were checked on 15 December 2026 in an empty folder: the image
of `0.3.0.dev11` became healthy, and `admin` signed in. The released product,
without the Librarian, is `ghcr.io/eugene-chekan/libra`; this guide uses the
diploma build.

## Set up Send to Kindle

Libra sends a book to a Kindle as an e-mail, with the EPUB file attached.
It sends the mail through an ordinary mail account, by SMTP, the protocol
that mail programs use to send mail. The setup has two halves: the
administrator sets up the mail account once, and each reader approves its
address in Amazon once.

**1. The mail account (administrator, once).** Use a mailbox made only for
Libra, not a personal one. Every reader must approve its address, and its
password can be changed without touching anything else. Fill in these lines
of `.env` (Table [[ref:guide-smtp]]).

[[TABLE: The mail settings in `.env`, with Gmail as the example {#guide-smtp}]]

| Line | What to write | Gmail |
|---|---|---|
| `LIBRA_SMTP_HOST` | The provider's server for sending mail | `smtp.gmail.com` |
| `LIBRA_SMTP_PORT` | `587`. Libra starts the encryption on this port with STARTTLS; port 465 does not work | `587` |
| `LIBRA_SMTP_USERNAME` | The name the mailbox signs in with | The full address |
| `LIBRA_SMTP_PASSWORD` | A password for this program only, if the provider has them, not the account's own password | An app password: Google Account, Security, 2-Step Verification on, then App passwords |
| `LIBRA_SMTP_FROM` | The sender address. Readers approve this address | The same address |
| `LIBRA_SMTP_STARTTLS` | `true`. Write `false` only for a server with no encryption | `true` |

Send to Kindle stays off while `LIBRA_SMTP_HOST` or `LIBRA_SMTP_FROM` is
empty. Libra reads `.env` only when the container starts, so after a change
run:

```
docker compose up -d --force-recreate
```

Then give every reader the address in `LIBRA_SMTP_FROM`.

**2. The approved address (each reader, once).** Sign in to Amazon and open
**Account & Lists**, **Manage Your Content and Devices**, **Preferences**,
**Personal Document Settings**. Amazon moves this page from time to time.

- Under **Approved Personal Document E-mail List**, add the address in
  `LIBRA_SMTP_FROM`.
- On the same page, find your Kindle's own address, which ends in
  `@kindle.com`. In Libra, press your name at the bottom of the left menu,
  choose **Kindle Email…**, and save that address.

Amazon throws away mail from an address that is not approved, and it sends
no error back. Libra can see only that the mail server accepted the
message. So if a book never arrives, check the approved list first. A book
larger than about 37 MB cannot be sent: Amazon takes at most 50 MB, and the
attachment of an e-mail is about a third larger than the file.

These settings were checked on 10 December 2026 with a local test mail
server: the message came from the address in `LIBRA_SMTP_FROM`, went to the
reader's `@kindle.com` address, had the book's title as its subject, and had
the EPUB attached.

## Sign in, and add the household

Sign in with the name `admin` and the password from `.env`. Nobody can make
an account from the sign-in page: an administrator adds each person.

Open **Admin** in the left menu, then **Users**, and press **+ Add User**
(Image [[ref:guide-users]]). Each person gets a name and a password. A
**reader** can read, upload books, and keep their own shelves, tags, notes and
progress. An **admin** can also edit and delete books, manage users, and set
up the Librarian.

[[FIGURE: guide-admin-users.png | Admin, Users: the accounts of the household, and the button that adds one {#guide-users} | 6]]

## Add books

Press **Add Book** at the bottom of the left menu. Drag an EPUB file into the
window, or click it to choose a file (Image [[ref:guide-add-book]]). Libra
reads the title, the author and the cover from the file itself. A file that is
already in the library is refused. An admin can fix a wrong title or author
with **Edit Book** on the book's page.

[[FIGURE: guide-add-book.png | Add Book: drag an EPUB file here, or click to choose one {#guide-add-book} | 8]]

The **Library** page shows every book (Image [[ref:guide-library]]). The
search box finds a book by its title or author; `#name` finds the books with
a tag. The left menu has the shelves and the tags.

[[FIGURE: guide-library.png | The Library page with four books {#guide-library} | 8]]

## A book's page

Click a book to open its page (Image [[ref:guide-book]]). From here you can:

- **Start Reading**, or **Continue Reading** where you stopped;
- **Download** the EPUB file;
- **Send to Kindle**: Libra emails the book to your Kindle. It works once
  the mail account is set up and your Kindle address is saved, as “Set up
  Send to Kindle” says;
- rate the book, add tags, **Move to Shelf**, and write notes. Your rating,
  progress, shelves and notes are yours alone; nobody else sees them.

[[FIGURE: guide-book.png | A book's page: reading, download, Kindle, shelf and notes {#guide-book} | 8]]

## Read a book

The reader fills the window (Image [[ref:guide-reader]]). Turn pages with the
arrows at the sides, with the arrow keys, or, on a phone, by tapping the left
or right third of the page. The top bar shows the chapter, the page and how
much of the book is read. Its buttons open the **Contents**, change the
**Text size and width**, and **Ask the librarian**. Hold the mouse pointer
over a button to see its name. Libra saves your place a
second after each page turn, so the book opens there the next time, on any
device. **Back** returns to the book's page.

[[FIGURE: guide-reader.png | The reader: the chapter and page at the top, the arrows at the sides {#guide-reader} | 8]]

## Ask the Librarian

**Turn it on (admin).** Open **Admin**, then **Librarian**
(Image [[ref:guide-librarian-admin]]). Tick **The librarian is on**, and save
an LLM API key, for example from DeepSeek. The key is never shown again.
Libra then downloads its search model, about 0.2 GB, once, and indexes every
book in the background. The **Indexing** boxes count the books done. A new
book is indexed after its upload. **Search method** chooses how the
Librarian finds passages; `bm25+dense`, the best in the experiment, is the
default. **Passages per reply** is 3 unless you change it.

[[FIGURE: guide-admin-librarian.png | Admin, Librarian: on or off, the LLM key, the passages per reply, the search method and the indexing progress {#guide-librarian-admin} | 13]]

**Ask a question.** Press **Librarian** in the left menu, or the speech
bubble in the reader. The panel opens at the right (Image [[ref:panel]] in
part 3). Type a question about your books, such as “What does Forster mean by
flat and round characters?”, and press Enter. The Librarian answers with the
passages that match best, each with its book and chapter:

- the book's title opens the book's page;
- the chapter opens the reader at that chapter. **Back to where you were**
  returns to the page you were reading before;
- “I couldn't find anything in your library about that” means that no
  passage is close enough to the question. Try other words.

The Librarian shows passages from your books; it does not write an answer of
its own. **Search** at the top of the panel changes the method for your own
questions, and your browser remembers it. **New chat** starts an empty
conversation. Each person's conversations are private.

# Appendix: Statements {#statements}

## Use of AI tools

Table [[ref:ai-tools]] lists every AI tool used in the project, from its
start on 29 July 2026 to this note, and what each was used for.

[[TABLE: The AI tools used in the project {#ai-tools}]]

| Tool | Purpose | Parts of the project |
|---|---|---|
| Claude Code (Anthropic; the models Claude Opus 5, 5.5 and 5.6, Sonnet 5 and 5.5, Fable 5.2) | Code generation and changes to code, on the author's instructions; tests; reviews of code before a merge; commit messages and pull request descriptions; judging 780 of the 806 found chunks of check 3, questions 3 to 50, marking 373 of the 400 descriptors of check 5, suggesting the causes of check 6, and reviewing 335 of the 386 drafted test questions, on the author's instruction | The server (`app/`, `rag/`), the client (`web/`), the experiment's code (`experiment/`), the tests, the Docker and CI files; `experiment/judgements/pool-judgements.jsonl`, `experiment/judgements/accuracy.jsonl`, `experiment/runs/2026-11-27-main/failure-review.md`. 159 of the 168 commits on `main` and 216 of the 225 on `dev` name Claude as co-author |
| Claude (Anthropic) | A first version of the structure and the text, from the project's own code and documents; checking the text against the code; language editing into simple English; the sources of the diagrams and the scripts that draw them; the scripts that take the screenshots | This note, all parts and appendices; the BA, database, back-end, front-end and testing blocks; the specifications in `docs/` |
| DeepSeek API | Part of the method under study: it wrote the 75,752 semantic descriptors of the 9,476 chunks, and drafted 375 of the 415 test questions, each reviewed by the author or by Claude. In the Librarian, it describes a question when a reader picks `dense+descriptors` | The experiment (section [[ref:ai]], Appendix [[ref:results]]) and the Librarian. It wrote no text of this note |
| Perplexity | Finding sources and checking facts | Section [[ref:sources]] and the list of references |
| NotebookLM | Compared as one of the analogs only | Section [[ref:analogs-section]]. It wrote no text of this note |

The embedding model `bge-base-en-v1.5` is a part of the system under study,
not a tool that wrote any part of the project.

**The images.** No image was made by an image-generating model. The
diagrams were drawn by PlantUML and by Python scripts, from sources that
Claude drafted and the author checked against the code. The recall chart
was drawn by the experiment's own report code from the measured results.
The other images are screenshots of the running application, taken by
scripts in a test instance.

The author gave every instruction, reviewed and corrected the AI output
before using it, except the judgements and reviews that this note names as
Claude's, ran and checked the tests and the experiment, and is responsible for the whole content of the project and of this note.

## Project type

This is an individual project, so it has no table of contributions.

## Consent of an organization

The project is not done for an organization and uses no organization's
data. The test books are public-domain texts from Standard eBooks. No
interviews or surveys were done, so no personal data of participants was
used: the test questions were written by the author or drafted by an LLM.
