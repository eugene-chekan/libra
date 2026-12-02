"""Indexing the library in the background, while the librarian is on and an LLM is set."""

import threading
from collections.abc import Callable
from dataclasses import dataclass

from loguru import logger
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import instance_settings
from app.config import Settings, get_settings
from app.db import get_engine
from app.logging_config import get_logger
from app.models import ChunkVector
from rag.corpus import CorpusError
from rag.embeddings import Embedder, load_model
from rag.index import books_to_index, index_counts, index_library_book
from rag.search import VectorIndex

log = get_logger(__name__)

OFF = "off"
NO_LLM = "no_llm"
DOWNLOADING = "downloading"
MODEL_FAILED = "model_failed"
INDEXING = "indexing"
READY = "ready"


@dataclass(frozen=True)
class Status:
    """Where the librarian stands, and how far the library's indexing has come."""

    state: str
    books: int
    indexed: int
    failed: int
    pending: int
    current_book: str | None
    model_error: str | None


class Indexer:
    """One worker per server process: it loads the model once, then indexes book by book."""

    def __init__(
        self, load: Callable[[Settings], Embedder] = load_model, *, background: bool = True
    ) -> None:
        """Make an indexer.

        Args:
            load: Loads the embedding model; the tests pass a fake.
            background: False only in tests: `wake` then counts the call and starts no thread.
        """
        self.load = load
        self.background = background
        self.wakes = 0
        self._model: Embedder | None = None
        self._model_error: str | None = None
        self._current_book: str | None = None
        self._vectors: tuple[tuple, VectorIndex] | None = None
        self._generation = 0
        self._retry = False
        self._wake = threading.Event()
        self._start = threading.Lock()
        self._thread: threading.Thread | None = None

    def wake(self, *, retry: bool = False) -> None:
        """Ask the worker to look for work; `retry` also tries a failed model and failed books."""
        if retry:
            self._retry = True
        self.wakes += 1
        if not self.background:
            return
        with self._start:
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._loop, name="indexer", daemon=True)
                self._thread.start()
        self._wake.set()

    def _loop(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            try:
                with Session(get_engine()) as session:
                    self.run_once(session, get_settings())
            except Exception:
                log.exception("Indexing stopped", extra={"event": "indexing_failed"})

    def model(self) -> Embedder | None:
        """The loaded model, or None while it is not loaded."""
        return self._model

    def books_changed(self) -> None:
        """Note that a book's chunks were stored or deleted, so the vectors are loaded again."""
        self._generation += 1

    def vectors(self, session: Session, settings: Settings) -> VectorIndex | None:
        """Every stored chunk vector in memory, for dense search; None when there is none.

        It is loaded again only when the stored vectors change: a book indexed or deleted.
        """
        stored = session.exec(
            select(func.count(), func.max(ChunkVector.chunk_id)).where(
                ChunkVector.model == settings.embedding_model
            )
        ).one()
        # The generation catches a deleted book replaced by one that reuses its chunk ids;
        # the counts catch books indexed by another process, such as the CLI.
        key = (self._generation, *stored)
        if self._vectors is None or self._vectors[0] != key:
            try:
                self._vectors = (key, VectorIndex.load(session, settings.embedding_model))
            except CorpusError:
                return None
        return self._vectors[1]

    def _ensure_model(self, settings: Settings, retry: bool) -> Embedder | None:
        if self._model is not None:
            return self._model
        if self._model_error is not None and not retry:
            return None
        reasons: list[str] = []
        # fastembed logs why each source failed through loguru, then raises one exception
        # that names no reason; the first logged reason is what the admin needs to see.
        sink = logger.add(lambda message: reasons.append(message.record["message"]), level="ERROR")
        try:
            self._model = self.load(settings)
            self._model_error = None
        except Exception as exc:
            self._model_error = f"{type(exc).__name__}: {exc}"
            if reasons:
                self._model_error += f" ({reasons[0]})"
            log.warning(
                "The embedding model could not be loaded: %s",
                self._model_error,
                extra={"event": "model_failed"},
            )
        finally:
            logger.remove(sink)
        return self._model

    def run_once(self, session: Session, settings: Settings) -> int:
        """Index every book left, one at a time, while the librarian stays ready.

        Returns:
            How many books were tried.
        """
        retry, self._retry = self._retry, False
        if not _active(session):
            return 0
        model = self._ensure_model(settings, retry)
        if model is None:
            return 0
        tried = 0
        for book in books_to_index(session, settings.embedding_model, retry_failed=retry):
            if not _active(session):
                break
            self._current_book = book.title
            book_id = book.id
            try:
                index_library_book(session, book, settings, model)
                self.books_changed()
            except IntegrityError:
                # The book was deleted while it was being embedded; its rows have nothing
                # to point at, and the next book is unaffected.
                log.info(
                    "A book was deleted while it was indexed",
                    extra={"event": "indexing_skipped", "book_id": book_id},
                )
            finally:
                self._current_book = None
            tried += 1
        return tried

    def status(self, session: Session, settings: Settings) -> Status:
        """The librarian's state and the counts; both panels read this, so they agree."""
        current = instance_settings.load(session)
        counts = index_counts(session, settings.embedding_model)
        if not current.librarian_enabled:
            state = OFF
        elif not current.llm_connected:
            state = NO_LLM
        elif self._model_error is not None:
            state = MODEL_FAILED
        elif self._model is None:
            state = DOWNLOADING
        elif counts.pending:
            state = INDEXING
        else:
            state = READY
        return Status(
            state=state,
            books=counts.books,
            indexed=counts.indexed,
            failed=counts.failed,
            pending=counts.pending,
            current_book=self._current_book,
            model_error=self._model_error,
        )


def _active(session: Session) -> bool:
    session.expire_all()
    current = instance_settings.load(session)
    return current.librarian_enabled and current.llm_connected


indexer = Indexer()
