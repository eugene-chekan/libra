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

# Declaration {.unlisted}

[TODO: the English text of guide appendix 3. Signed. See "Declaration" in outline.md.]

# Abstract {.unlisted}

[TODO: write last. See "Abstract and résumé" in outline.md.]

# Résumé {.unlisted}

[TODO: write last, in Russian.]

[[TOC]]

# Abbreviations {-}

[TODO: see "ABBREVIATIONS" in outline.md.]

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
with keyword, embedding and hybrid search.

**Goal.** To choose, by a controlled experiment, the retrieval technique for
the RAG pipeline of Libra's Librarian, comparing LLM-generated semantic
descriptors with keyword, embedding and hybrid retrieval.

**Objectives:**

1. Analyse what retrieval the Librarian needs, and review existing AI reading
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
[@epub33], Standard Ebooks files [@standardebooks]) and of Libra's code,
benchmarking of analogs, a literature review, and consultations with the
supervisor. Checking the solution: automated tests and manual test cases. The
experiment is a controlled comparison of six methods on 40 public-domain
books: BM25 [@robertson2009], text embeddings, descriptors, and their hybrids
by Reciprocal Rank Fusion [@cormack2009]. Each of the 415 questions comes from
one known passage, its only correct answer. Each comparison is paired, with a
bootstrap confidence interval [@efron1993], a randomisation test
[@smucker2007], and the Holm correction over the five main tests [@holm1979].
The protocol was frozen before the first test question was run.

**Scientific and practical significance.** Scientific: a measurement of
LLM-written descriptors for passage search in books, on fiction and
non-fiction separately, under a protocol fixed in advance; the review in
section 1.2 found none before. Practical: Libra's Librarian searches with the
method chosen from the results, and the books, questions, code and results are
public for others to repeat the experiment.

# Analytical part

[TODO: cut from docs/ba/ba.md, Chapter 1. See "1. ANALYTICAL PART" in outline.md.]

# System requirements

[TODO: cut from docs/ba/ba.md, Chapter 2. See "2. SYSTEM REQUIREMENTS" in outline.md.]

# Technical implementation

[TODO: see "3. TECHNICAL IMPLEMENTATION" in outline.md.]

# Retrospective

[TODO: see "4. RETROSPECTIVE" in outline.md.]

# Conclusion {-}

[TODO: see "CONCLUSION" in outline.md.]

# References {-}

[[REFERENCES]]

# Appendices {-}

[TODO: one "# Appendix: Title" heading for each appendix. See "APPENDICES" in outline.md.]
