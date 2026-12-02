"""Indexing the library in the background, while the librarian is on and an LLM is set."""

import threading
from collections.abc import Callable
from dataclasses import dataclass

from sqlmodel import Session

from app import instance_settings
from app.config import Settings, get_settings
from app.db import get_engine
from app.logging_config import get_logger
from rag.embeddings import Embedder, load_model
from rag.index import books_to_index, index_counts, index_library_book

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

    def _ensure_model(self, settings: Settings, retry: bool) -> Embedder | None:
        if self._model is not None:
            return self._model
        if self._model_error is not None and not retry:
            return None
        try:
            self._model = self.load(settings)
            self._model_error = None
        except Exception as exc:
            self._model_error = f"{type(exc).__name__}: {exc}"
            log.warning(
                "The embedding model could not be loaded: %s",
                self._model_error,
                extra={"event": "model_failed"},
            )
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
            try:
                index_library_book(session, book, settings, model)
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
