"""The librarian: it answers a question with the passages that search finds in the library."""

from collections.abc import Iterator

import numpy as np
from sqlmodel import Session, col, select

from app import instance_settings
from app.config import Settings
from app.models import (
    Book,
    Chunk,
    IndexFailure,
    IndexFailureRead,
    LibrarianProgress,
    LibrarianStatus,
)
from rag.embeddings import Embedder, embed_query
from rag.indexer import DOWNLOADING, INDEXING, MODEL_FAILED, NO_LLM, OFF, READY, indexer
from rag.search import VectorIndex, search

# What is left when the chosen method needs the embedding model and it is not loaded.
FALLBACK_METHOD = "bm25"
EXCERPT_CHARACTERS = 300

FOUND = "Here are the passages in your library that match your question."
NOTHING_FOUND = "I couldn't find anything in your library about that."
NOT_READY = {
    OFF: "The librarian is off. An admin can turn it on in the settings.",
    NO_LLM: "The librarian has no LLM set yet. An admin can set one in the settings.",
    DOWNLOADING: "The librarian is getting ready. Ask again in a few minutes.",
    MODEL_FAILED: "The librarian could not get ready. An admin can see why in the settings.",
}


def _split(text: str) -> list[str]:
    """Break a reply into a few word-group pieces, so streaming has more than one to send."""
    words = text.split(" ")
    size = max(1, len(words) // 4)
    return [" ".join(words[i : i + size]) + " " for i in range(0, len(words), size)]


def excerpt(text: str, limit: int = EXCERPT_CHARACTERS) -> str:
    """The start of a passage, cut at the end of a word, with "…" when it was cut."""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    cut = flat[:limit].rsplit(" ", 1)[0]
    return cut + "…"


def _best_score(vectors: VectorIndex, model: Embedder, question: str) -> float:
    """The cosine between the question and the passage most like it."""
    return float(np.max(vectors.matrix @ embed_query(model, question)))


def _passages(
    session: Session, settings: Settings, question: str, count: int, chosen: str
) -> tuple[list, str]:
    """The chunks that best answer the question, best first, and the method that ran.

    No chunks when no passage scores `settings.librarian_min_score` by the embedding model:
    nothing in the library is about the question. Word search alone, when the model is not
    loaded, has no such score, so it always shows what it finds. `chosen` falls back to word
    search when it needs the model and the model is not loaded.
    """
    with indexer.using_model(settings) as model:
        vectors = indexer.vectors(session, settings) if model is not None else None
        method = chosen if vectors is not None else FALLBACK_METHOD
        if (
            vectors is not None
            and _best_score(vectors, model, question) < settings.librarian_min_score
        ):
            return [], method
        # At the experiment's depth, then cut, so a fused method fuses the same lists it did.
        ranked = search(session, vectors, model, question, method)[:count]
    rows = session.exec(
        select(Chunk, Book).join(Book, Book.id == Chunk.book_id).where(col(Chunk.id).in_(ranked))
    ).all()
    by_id = {chunk.id: (chunk, book) for chunk, book in rows}
    return [by_id[chunk_id] for chunk_id in ranked if chunk_id in by_id], method


def generate_reply(session: Session, settings: Settings, question: str) -> Iterator[dict]:
    """The librarian's reply to one question, as chunks to stream in order.

    Args:
        session: Open database session.
        settings: Names the embedding model.
        question: What the reader typed.

    Yields:
        A "tool_status" searching chunk, a "tool_status" done chunk, one or more "token"
        chunks, then one "citation" chunk for each passage found, best first.
    """
    current = indexer.status(session, settings)
    yield {"type": "tool_status", "status": "searching", "label": "Searching your library…"}
    if current.state not in (READY, INDEXING) and not (
        current.state == MODEL_FAILED and current.indexed
    ):
        yield {"type": "tool_status", "status": "done", "summary": "The librarian is not ready"}
        for piece in _split(NOT_READY[current.state]):
            yield {"type": "token", "text": piece}
        return

    stored = instance_settings.load(session)
    found, method = _passages(
        session, settings, question, stored.librarian_passages, stored.librarian_method
    )
    summary = f"Searched {current.indexed} of {current.books} books · {method}"
    if method != stored.librarian_method:
        summary += " (the model is not loaded)"
    yield {"type": "tool_status", "status": "done", "summary": summary}
    for piece in _split(FOUND if found else NOTHING_FOUND):
        yield {"type": "token", "text": piece}
    for chunk, book in found:
        yield {
            "type": "citation",
            "book_id": book.id,
            "title": book.title,
            "chapter_title": chunk.chapter_title,
            "spine_index": chunk.spine_index,
            "excerpt": excerpt(chunk.text),
        }


def wake_indexing(*, retry: bool = False) -> None:
    """Ask the background indexer to look for work; it does nothing while the librarian is off.

    Args:
        retry: Also try a model that failed to load, and the books that failed.
    """
    indexer.wake(retry=retry)


def status(session: Session, settings: Settings) -> LibrarianStatus:
    """The librarian's state and counts, as a reader sees them."""
    current = indexer.status(session, settings)
    return LibrarianStatus(
        state=current.state,
        books=current.books,
        indexed=current.indexed,
        failed=current.failed,
        pending=current.pending,
    )


def progress(session: Session, settings: Settings) -> LibrarianProgress:
    """The full indexing progress, as an admin sees it: the status and every failure."""
    current = indexer.status(session, settings)
    failures = session.exec(
        select(IndexFailure, Book.title)
        .join(Book, Book.id == IndexFailure.book_id)
        .order_by(IndexFailure.book_id)
    ).all()
    return LibrarianProgress(
        **status(session, settings).model_dump(),
        current_book=current.current_book,
        model_error=current.model_error,
        failures=[
            IndexFailureRead(
                book_id=failure.book_id,
                title=title,
                reason=failure.reason,
                failed_at=failure.failed_at,
            )
            for failure, title in failures
        ],
    )


def books_changed() -> None:
    """Note that a book was deleted, so search loads the vectors again."""
    indexer.books_changed()
