# References

The sources of the explanatory note. `docs/build_docx.py` turns each one into
Chicago footnotes and into the list of sources (`docs/chicago.py`). It leaves
out any source the text never cites, and prints a warning for each one.

Each source starts with an `@key` line. The `field: value` lines follow it, and
a blank line ends it.

| Field | What it holds |
|---|---|
| `type` | `book`, `article`, `paper` (in proceedings), `web`, `preprint` or `report` |
| `author` | `Last, First`, separated by `;`. An organisation has no comma: `SQLite` |
| `title` | In headline capitals. `*...*` is italic |
| `short` | The title of the short note. Without it: the title before its colon |
| `container` | The journal, the proceedings, or the website |
| `volume`, `issue`, `pages` | For an article or a paper |
| `place`, `publisher`, `year`, `edition`, `number` | For a book or a report |
| `date` | When it was published: `2026-08-14`, or as written: `May 2023` |
| `accessed` | When a web page with no date was read: `2026-10-29` |
| `url`, `doi` | The link. A `doi` is shown instead of the `url` |

@furnas1987
type: article
author: Furnas, George W.; Landauer, Thomas K.; Gomez, Louis M.; Dumais, Susan T.
title: The Vocabulary Problem in Human-System Communication
short: Vocabulary Problem
container: Communications of the ACM
volume: 30
issue: 11
year: 1987
pages: 964–971

@willison2026
type: web
author: Willison, Simon
title: Don’t Classify. Hallucinate!
container: Simon Willison’s Weblog
date: 2026-08-14
url: https://simonwillison.net/2026/Aug/14/dont-classify-hallucinate/

@libraarch
type: web
author: Chekan, Yauheni
title: libra — Architecture
container: GitHub
accessed: 2026-10-29
url: https://github.com/eugene-chekan/libra/blob/main/docs/architecture.md

@librarepo
type: web
author: Chekan, Yauheni
title: libra
container: GitHub
accessed: 2026-11-15
url: https://github.com/eugene-chekan/libra

@calibreweb
type: web
author: Calibre-Web contributors
title: Calibre-Web
container: GitHub
accessed: 2026-10-29
url: https://github.com/janeczku/calibre-web

@calibre
type: web
author: Goyal, Kovid
title: calibre — E-book Management
accessed: 2026-10-29
url: https://calibre-ebook.com

@calibrewhatsnew
type: web
author: Goyal, Kovid
title: calibre — What’s New: Release Notes for Versions 8.11 to 9.17
short: calibre — What’s New
accessed: 2026-10-27
url: https://calibre-ebook.com/whats-new

@calibrellm
type: web
author: Goyal, Kovid
title: src/calibre/gui2/dialogs/llm_book.py
container: calibre source code, GitHub
accessed: 2026-10-27
url: https://github.com/kovidgoyal/calibre/blob/master/src/calibre/gui2/dialogs/llm_book.py

@kavita
type: web
author: Kavita contributors
title: Kavita
accessed: 2026-10-29
url: https://www.kavitareader.com

@kavitasearch
type: web
author: Kavita contributors
title: Kavita.Models/DTOs/Search/SearchResultGroupDto.cs
container: Kavita source code, GitHub
accessed: 2026-10-29
url: https://github.com/Kareadita/Kavita/blob/develop/Kavita.Models/DTOs/Search/SearchResultGroupDto.cs

@kindlexray
type: web
author: Johnson, D.
title: How to Use a Kindle Paperwhite
container: About Amazon
accessed: 2026-10-29
url: https://www.aboutamazon.com/news/devices/how-to-use-kindle-paperwhite

@anythingllm
type: web
author: Mintplex Labs
title: AnythingLLM
container: GitHub
accessed: 2026-10-29
url: https://github.com/Mintplex-Labs/anything-llm

@anythingllmtypes
type: web
author: Mintplex Labs
title: collector/utils/constants.js
container: AnythingLLM source code, GitHub
accessed: 2026-10-29
url: https://github.com/Mintplex-Labs/anything-llm/blob/master/collector/utils/constants.js

@notebooklm
type: web
author: Google
title: NotebookLM
accessed: 2026-10-29
url: https://notebooklm.google

@standardebooks
type: web
author: Standard Ebooks
title: Standard Ebooks: Free and Liberated Ebooks, Carefully Produced for the True Book Lover
date: 2026
url: https://standardebooks.org

@robertson2009
type: article
author: Robertson, Stephen; Zaragoza, Hugo
title: The Probabilistic Relevance Framework: BM25 and Beyond
short: Probabilistic Relevance Framework
container: Foundations and Trends in Information Retrieval
volume: 3
issue: 4
year: 2009
pages: 333–389

@codd1970
type: article
author: Codd, E. F.
title: A Relational Model of Data for Large Shared Data Banks
short: Relational Model of Data
container: Communications of the ACM
volume: 13
issue: 6
year: 1970
pages: 377–387

@karpukhin2020
type: paper
author: Karpukhin, Vladimir; Oğuz, Barlas; Min, Sewon; Lewis, Patrick; Wu, Ledell; Edunov, Sergey; Chen, Danqi; Yih, Wen-tau
title: Dense Passage Retrieval for Open-Domain Question Answering
short: Dense Passage Retrieval
container: Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)
publisher: Association for Computational Linguistics
year: 2020
pages: 6769–6781

@lewis2020
type: paper
author: Lewis, Patrick; Perez, Ethan; Piktus, Aleksandra; Petroni, Fabio; Karpukhin, Vladimir; Goyal, Naman; Küttler, Heinrich; Lewis, Mike; Yih, Wen-tau; Rocktäschel, Tim; Riedel, Sebastian; Kiela, Douwe
title: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks
short: Retrieval-Augmented Generation
container: Advances in Neural Information Processing Systems 33 (NeurIPS 2020)
year: 2020

@nogueira2019
type: preprint
author: Nogueira, Rodrigo; Yang, Wei; Lin, Jimmy; Cho, Kyunghyun
title: Document Expansion by Query Prediction
short: Document Expansion
publisher: arXiv:1904.08375
year: 2019
url: https://arxiv.org/abs/1904.08375

@gao2023
type: paper
author: Gao, Luyu; Ma, Xueguang; Lin, Jimmy; Callan, Jamie
title: Precise Zero-Shot Dense Retrieval without Relevance Labels
short: Precise Zero-Shot Dense Retrieval
container: Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)
publisher: Association for Computational Linguistics
year: 2023
pages: 1762–1777

@khattab2020
type: paper
author: Khattab, Omar; Zaharia, Matei
title: ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT
container: Proceedings of the 43rd International ACM SIGIR Conference on Research and Development in Information Retrieval
place: New York
publisher: ACM
year: 2020
pages: 39–48

@cormack2009
type: paper
author: Cormack, Gordon V.; Clarke, Charles L. A.; Büttcher, Stefan
title: Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods
short: Reciprocal Rank Fusion
container: Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval
place: New York
publisher: ACM
year: 2009
pages: 758–759

@thakur2021
type: paper
author: Thakur, Nandan; Reimers, Nils; Rücklé, Andreas; Srivastava, Abhishek; Gurevych, Iryna
title: BEIR: A Heterogeneous Benchmark for Zero-Shot Evaluation of Information Retrieval Models
container: Proceedings of the Neural Information Processing Systems Track on Datasets and Benchmarks
year: 2021

@xiao2023
type: preprint
author: Xiao, Shitao; Liu, Zheng; Zhang, Peitian; Muennighoff, Niklas
title: C-Pack: Packaged Resources to Advance General Chinese Embedding
publisher: arXiv:2309.07597
year: 2023
url: https://arxiv.org/abs/2309.07597

@smucker2007
type: paper
author: Smucker, Mark D.; Allan, James; Carterette, Ben
title: A Comparison of Statistical Significance Tests for Information Retrieval Evaluation
short: Statistical Significance Tests
container: Proceedings of the Sixteenth ACM Conference on Information and Knowledge Management (CIKM ’07)
place: New York
publisher: ACM
year: 2007
pages: 623–632

@babok
type: book
author: International Institute of Business Analysis
title: A Guide to the Business Analysis Body of Knowledge (BABOK Guide)
short: BABOK Guide
edition: Version 3
place: Toronto
publisher: IIBA
year: 2015

@cohn2004
type: book
author: Cohn, Mike
title: User Stories Applied: For Agile Software Development
place: Boston
publisher: Addison-Wesley
year: 2004

@iso25010
type: report
author: International Organization for Standardization
title: Systems and Software Engineering — Systems and Software Quality Requirements and Evaluation (SQuaRE) — Product Quality Model
short: Product Quality Model
number: ISO/IEC 25010:2023
place: Geneva
publisher: ISO
year: 2023

@gdpr
type: article
title: Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 (General Data Protection Regulation)
short: General Data Protection Regulation
container: Official Journal of the European Union
volume: L 119
year: 2016
pages: 1–88

@wcag21
type: web
author: W3C
title: Web Content Accessibility Guidelines (WCAG) 2.1
short: WCAG 2.1
container: W3C Recommendation
date: June 2018
url: https://www.w3.org/TR/WCAG21/

@epub33
type: web
author: W3C
title: EPUB 3.3
container: W3C Recommendation
date: May 2023
url: https://www.w3.org/TR/epub-33/

@rfc9106
type: report
author: Biryukov, Alex; Dinu, Daniel; Khovratovich, Dmitry; Josefsson, Simon
title: Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications
short: Argon2
number: RFC 9106
publisher: Internet Engineering Task Force
date: September 2021
url: https://www.rfc-editor.org/rfc/rfc9106

@sqliteuse
type: web
author: SQLite
title: Appropriate Uses for SQLite
accessed: 2026-11-15
url: https://www.sqlite.org/whentouse.html

@sqlitefk
type: web
author: SQLite
title: SQLite Foreign Key Support
accessed: 2026-11-15
url: https://www.sqlite.org/foreignkeys.html

@sqlitefts5
type: web
author: SQLite
title: SQLite FTS5 Extension
accessed: 2026-11-15
url: https://www.sqlite.org/fts5.html

@sqlitefunc
type: web
author: SQLite
title: Built-In Scalar SQL Functions
accessed: 2026-11-15
url: https://www.sqlite.org/lang_corefunc.html

@sqlmodel
type: web
author: Ramírez, Sebastián
title: SQLModel
accessed: 2026-11-15
url: https://sqlmodel.tiangolo.com/

@alembic
type: web
author: Bayer, Mike
title: Alembic Documentation
accessed: 2026-11-15
url: https://alembic.sqlalchemy.org/en/latest/

@efron1993
type: book
author: Efron, Bradley; Tibshirani, Robert J.
title: An Introduction to the Bootstrap
place: New York
publisher: Chapman & Hall
year: 1993

@holm1979
type: article
author: Holm, Sture
title: A Simple Sequentially Rejective Multiple Test Procedure
short: Sequentially Rejective Multiple Test
container: Scandinavian Journal of Statistics
volume: 6
issue: 2
year: 1979
pages: 65–70

@nygard2011
type: web
author: Nygard, Michael
title: Documenting Architecture Decisions
container: Cognitect Blog
date: 2011-11-15
url: https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions

@fastapi
type: web
author: Ramírez, Sebastián
title: FastAPI
accessed: 2026-12-09
url: https://fastapi.tiangolo.com/

@tanstackquery
type: web
author: TanStack
title: TanStack Query: Overview
accessed: 2026-12-09
url: https://tanstack.com/query/latest/docs/framework/react/overview

@radix
type: web
author: WorkOS
title: Radix Primitives: Introduction
accessed: 2026-12-09
url: https://www.radix-ui.com/primitives/docs/overview/introduction

@dockermultistage
type: web
author: Docker
title: Multi-Stage Builds
accessed: 2026-12-09
url: https://docs.docker.com/build/building/multi-stage/

@vocke2018
type: web
author: Vocke, Ham
title: The Practical Test Pyramid
container: martinfowler.com
date: 2018-02-26
url: https://martinfowler.com/articles/practical-test-pyramid.html

@railway
type: web
author: Railway
title: Environments
accessed: 2026-12-09
url: https://docs.railway.com/reference/environments
