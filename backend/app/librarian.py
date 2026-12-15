"""The librarian: it answers a question with the passages that search finds in the library."""

from collections.abc import Iterator

import numpy as np
from sqlmodel import Session, col, func, select

from app import instance_settings
from app.config import Settings
from app.live_descriptors import describe_question
from app.logging_config import get_logger
from app.models import (
    Book,
    Chunk,
    Descriptor,
    IndexFailure,
    IndexFailureRead,
    LibrarianProgress,
    LibrarianStatus,
)
from rag.corpus import CorpusError
from rag.descriptors import PROMPT_VERSION
from rag.embeddings import Embedder, embed_passages, embed_query
from rag.indexer import DOWNLOADING, INDEXING, MODEL_FAILED, NO_LLM, OFF, READY, indexer
from rag.search import DESCRIPTOR_METHODS, DescriptorIndex, VectorIndex, search

# What is left when the chosen method needs the embedding model and it is not loaded.
FALLBACK_METHOD = "bm25"
# What is left when a descriptor method has no descriptors for the question or the books.
DESCRIPTOR_FALLBACK = "dense"
EXCERPT_CHARACTERS = 300
# How long the shutdown waits for the book in hand; docker-compose.yml's stop_grace_period
# gives the whole stop more than this.
STOP_WAIT_SECONDS = 20

log = get_logger(__name__)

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


def _descriptor_index(session: Session, settings: Settings) -> DescriptorIndex | None:
    """Every stored chunk descriptor in memory; None when no book has any."""
    stored = session.exec(
        select(func.count(), func.max(Descriptor.id)).where(
            Descriptor.prompt_version == PROMPT_VERSION,
            Descriptor.model == settings.embedding_model,
        )
    ).one()

    def load() -> DescriptorIndex | None:
        try:
            return DescriptorIndex.load(session, PROMPT_VERSION, settings.embedding_model)
        except CorpusError:
            return None

    return indexer.cached("librarian-descriptors", (settings.embedding_model, *stored), load)


def _reason(note: str) -> str:
    """A sentence about why a method fell back, as the summary's lower-case aside."""
    return note[0].lower() + note[1:].rstrip(".")


def _passages(
    session: Session, settings: Settings, question: str, count: int, chosen: str
) -> tuple[list, str, str | None]:
    """The chunks that best answer the question, best first, the method that ran, and why
    it is not `chosen`.

    No chunks when no passage scores `settings.librarian_min_score` by the embedding model:
    nothing in the library is about the question. Word search alone, when the model is not
    loaded, has no such score, so it always shows what it finds. `chosen` falls back to word
    search when it needs the model and the model is not loaded, and a descriptor method falls
    back to `dense` when the question or the books have no descriptors.
    """
    with indexer.using_model(settings) as model:
        vectors = indexer.vectors(session, settings) if model is not None else None
        method = chosen if vectors is not None else FALLBACK_METHOD
        why = "the model is not loaded" if method != chosen else None
        if (
            vectors is not None
            and _best_score(vectors, model, question) < settings.librarian_min_score
        ):
            return [], method, why
        descriptors = query = None
        if method in DESCRIPTOR_METHODS:
            descriptors = _descriptor_index(session, settings)
            found, note = (
                describe_question(session, settings, question)
                if descriptors is not None
                else (None, "No book has descriptors.")
            )
            if found is None:
                method, why = DESCRIPTOR_FALLBACK, _reason(note)
            else:
                query = embed_passages(model, found)
        # At the experiment's depth, then cut, so a fused method fuses the same lists it did.
        ranked = search(
            session,
            vectors,
            model,
            question,
            method,
            descriptors=descriptors,
            query_descriptors=query,
        )[:count]
    rows = session.exec(
        select(Chunk, Book).join(Book, Book.id == Chunk.book_id).where(col(Chunk.id).in_(ranked))
    ).all()
    by_id = {chunk.id: (chunk, book) for chunk, book in rows}
    return [by_id[chunk_id] for chunk_id in ranked if chunk_id in by_id], method, why


def generate_reply(
    session: Session, settings: Settings, question: str, method: str | None = None
) -> Iterator[dict]:
    """The librarian's reply to one question, as chunks to stream in order.

    Args:
        session: Open database session.
        settings: Names the embedding model.
        question: What the reader typed.
        method: The search method the reader picked; None uses the admin's setting.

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
    found, ran, why = _passages(
        session, settings, question, stored.librarian_passages, method or stored.librarian_method
    )
    summary = f"Searched {current.indexed} of {current.books} books · {ran}"
    if why:
        summary += f" ({why})"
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
    stored = instance_settings.load(session)
    return LibrarianStatus(
        state=current.state,
        books=current.books,
        indexed=current.indexed,
        failed=current.failed,
        pending=current.pending,
        methods=stored.available_methods,
        default_method=stored.librarian_method,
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


def stop_indexing() -> None:
    """End indexing for the server's shutdown, after the book in hand.

    A book cut off by the wait's end is stored in one transaction, so none of it is kept,
    and the next start indexes it again.
    """
    if indexer.stop(timeout=STOP_WAIT_SECONDS):
        log.info("Indexing stopped for the shutdown", extra={"event": "indexing_stopped"})
    else:
        log.warning(
            "Indexing did not stop within %s s; the next start indexes the book in hand again",
            STOP_WAIT_SECONDS,
            extra={"event": "indexing_stop_timeout"},
        )


def books_changed() -> None:
    """Note that a book was deleted, so search loads the vectors again."""
    indexer.books_changed()
