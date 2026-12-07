"""The experiment's saved files, as the experiment page and the indexer read them.

The page needs the corpus, the used questions, both descriptor logs and the main run's
results. They are read from `Settings.experiment_dir`, never written. Any library that
holds the 40 test books can then get their logged descriptors, so all six methods work
there too.
"""

import csv
import json
from collections import Counter
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path

from sqlalchemy import func
from sqlmodel import Session, col, select

from app.config import Settings
from app.models import Book, Chunk, ChunkVector, Descriptor
from rag.chunking import CHUNKER_VERSION, chunks_digest
from rag.corpus import CorpusBook, CorpusError, read_corpus, read_digests
from rag.descriptors import (
    CHUNK_DESCRIPTORS,
    PROMPT_VERSION,
    QUESTION_DESCRIPTORS,
    logged_descriptors,
    read_log,
    store_descriptors,
)
from rag.embeddings import Embedder
from rag.evaluate import file_sha256
from rag.questions import read_records, used_questions
from rag.review import read_reviews

# The run the diploma reports.
MAIN_RUN = "2026-11-27-main"
# Each input file, by its name in the run's run.json, and its place in the folder.
INPUTS = {
    "corpus.csv": "corpus.csv",
    "corpus-stats.csv": "corpus-stats.csv",
    "hand.jsonl": "questions/hand.jsonl",
    "review.jsonl": "questions/review.jsonl",
    "query-descriptors.jsonl": "query-descriptors.jsonl",
    "descriptors.jsonl": "descriptors.jsonl",
}
RESULTS = ("run.json", "ranks.csv", "summary.csv", "tests.csv", "recall.csv")


@dataclass(frozen=True)
class PageQuestion:
    """One question the run used, with its source chunk's book and place."""

    id: str
    set: str
    genre: str
    kind: str
    text: str
    file: str
    position: int


@dataclass(frozen=True)
class ExperimentData:
    """The saved files of the experiment and its main run."""

    folder: Path
    books: list[CorpusBook]
    digests: dict[str, str]
    chunk_counts: dict[str, int]
    questions: dict[str, PageQuestion]
    # Each question's valid descriptors; an empty list when its answer failed.
    query_descriptors: dict[str, list[str]]
    run: dict
    ranks: list[dict]
    summary: list[dict]
    tests: list[dict]
    recall: list[dict]

    @cached_property
    def chunk_descriptors(self) -> dict[tuple[str, int], list[str] | None]:
        """Each test chunk's valid descriptors by (file, position); None when it failed.

        Read on first use: the log is 9 MB, and only loading needs it.
        """
        found = {}
        for entry in read_log(self.folder / INPUTS["descriptors.jsonl"]):
            if entry["kind"] == "chunk" and entry["prompt_version"] == PROMPT_VERSION:
                found[(entry["file"], entry["position"])] = logged_descriptors(
                    entry, CHUNK_DESCRIPTORS
                )
        return found

    def run_rank(self, question_id: str, method: str) -> int | None:
        """The rank the main run gave a question's source chunk; None past its depth."""
        return self._ranks.get((question_id, method))

    @cached_property
    def _ranks(self) -> dict[tuple[str, str], int | None]:
        return {
            (row["question"], row["method"]): int(row["rank"]) if row["rank"] else None
            for row in self.ranks
        }


def _csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@cache
def load(folder: Path) -> ExperimentData:
    """Read the experiment's files once; the same folder gives the same object.

    Raises:
        CorpusError: A file is missing, or an input differs from the one the run used.
    """
    run_folder = folder / "runs" / MAIN_RUN
    for name in [*INPUTS.values(), *(f"runs/{MAIN_RUN}/{name}" for name in RESULTS)]:
        if not (folder / name).is_file():
            raise CorpusError(f"the experiment's file {name} is missing")
    run = json.loads((run_folder / "run.json").read_text(encoding="utf-8"))
    for name, place in INPUTS.items():
        if file_sha256(folder / place) != run["sha256"][name]:
            raise CorpusError(f"{place} differs from the one run {MAIN_RUN} used")

    books = [book for book in read_corpus(folder / INPUTS["corpus.csv"]) if book.role == "test"]
    stats = _csv(folder / INPUTS["corpus-stats.csv"])
    questions = {}
    for question_set, records in (
        ("hand", read_records(folder / INPUTS["hand.jsonl"])),
        ("drafted", read_reviews(folder / INPUTS["review.jsonl"])),
    ):
        for record in used_questions(records):
            questions[record.id] = PageQuestion(
                id=record.id,
                set=question_set,
                genre=record.genre,
                kind=record.kind,
                text=record.question,
                file=record.file,
                position=record.position,
            )
    query_descriptors = {
        entry["id"]: logged_descriptors(entry, QUESTION_DESCRIPTORS) or []
        for entry in read_log(folder / INPUTS["query-descriptors.jsonl"])
        if entry["kind"] == "question" and entry["prompt_version"] == PROMPT_VERSION
    }
    return ExperimentData(
        folder=folder,
        books=books,
        digests=read_digests(folder / INPUTS["corpus-stats.csv"]),
        chunk_counts={row["file"]: int(row["chunks"]) for row in stats},
        questions=questions,
        query_descriptors=query_descriptors,
        run=run,
        ranks=_csv(run_folder / "ranks.csv"),
        summary=_csv(run_folder / "summary.csv"),
        tests=_csv(run_folder / "tests.csv"),
        recall=_csv(run_folder / "recall.csv"),
    )


def load_from(settings: Settings) -> ExperimentData | None:
    """The experiment's files from the settings' folder; None when no folder is set.

    Raises:
        CorpusError: The folder is set, but its files are missing or changed.
    """
    if settings.experiment_dir is None:
        return None
    return load(settings.experiment_dir.resolve())


@dataclass(frozen=True)
class BookState:
    """How far one test book is in this library."""

    book: CorpusBook
    book_id: int | None
    chunks: int
    descriptors: bool

    def indexed(self, data: ExperimentData) -> bool:
        """Whether its chunks are stored, as many as the frozen chunker made."""
        return self.chunks == data.chunk_counts.get(self.book.file)


def book_states(session: Session, data: ExperimentData, model_name: str) -> list[BookState]:
    """Each test book: its id in this library, its stored chunks, and whether it has descriptors.

    A book is found by the sha256 of its file, which the upload stores.
    """
    by_sha = {book.sha256: book for book in data.books}
    sha = func.json_extract(Book.book_metadata, "$.sha256")
    stored = session.exec(select(sha, Book.id).where(sha.in_(list(by_sha)))).all()
    ids = {by_sha[sha].file: book_id for sha, book_id in stored}
    found = list(ids.values())
    chunks = Counter(
        session.exec(
            select(Chunk.book_id)
            .join(ChunkVector, col(ChunkVector.chunk_id) == Chunk.id)
            .where(
                col(Chunk.book_id).in_(found),
                Chunk.chunker_version == CHUNKER_VERSION,
                ChunkVector.model == model_name,
            )
        ).all()
    )
    described = set(
        session.exec(
            select(Chunk.book_id)
            .join(Descriptor, col(Descriptor.chunk_id) == Chunk.id)
            .where(
                col(Chunk.book_id).in_(found),
                Chunk.chunker_version == CHUNKER_VERSION,
                Descriptor.prompt_version == PROMPT_VERSION,
                Descriptor.model == model_name,
            )
            .distinct()
        ).all()
    )
    return [
        BookState(
            book=book,
            book_id=ids.get(book.file),
            chunks=chunks.get(ids.get(book.file), 0),
            descriptors=ids.get(book.file) in described,
        )
        for book in data.books
    ]


def books_to_describe(session: Session, data: ExperimentData, model_name: str) -> list[BookState]:
    """The test books in this library that are indexed and have no descriptors yet."""
    return [
        state
        for state in book_states(session, data, model_name)
        if state.indexed(data) and not state.descriptors
    ]


def describe_book(
    session: Session, data: ExperimentData, state: BookState, settings: Settings, model: Embedder
) -> int:
    """Store one indexed test book's logged descriptors, each with its vector.

    The descriptors come from the experiment's log, so no API is called. A chunk whose
    answer failed gets none, as in the experiment.

    Returns:
        How many descriptors were stored.

    Raises:
        CorpusError: The book's stored chunks are not the frozen ones, or the log misses
            one of its chunks.
    """
    chunks = session.exec(
        select(Chunk)
        .where(Chunk.book_id == state.book_id, Chunk.chunker_version == CHUNKER_VERSION)
        .order_by(col(Chunk.position))
    ).all()
    if chunks_digest(list(chunks)) != data.digests[state.book.file]:
        raise CorpusError(f"{state.book.file}: the stored chunks differ from corpus-stats.csv")
    rows = []
    for chunk in chunks:
        key = (state.book.file, chunk.position)
        if key not in data.chunk_descriptors:
            raise CorpusError(f"{key[0]} chunk {key[1]}: not in the descriptor log")
        descriptors = data.chunk_descriptors[key] or []
        rows.extend((chunk.id, index, text) for index, text in enumerate(descriptors))
    store_descriptors(session, rows, model, settings.embedding_model)
    return len(rows)
