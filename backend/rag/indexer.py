"""Indexing the library in the background, while the librarian is on and an LLM is set."""

import ctypes
import gc
import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import instance_settings
from app.config import Settings, get_settings
from app.db import get_engine
from app.logging_config import get_logger
from app.maintenance import database_file
from app.models import ChunkVector
from rag import experiment_data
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

# The model is unloaded after this long unused: it holds about 0.6 GB, and the librarian is
# used now and then. Loading it again takes about a second.
IDLE_SECONDS = 300
# How often the worker looks for an idle model.
IDLE_CHECK_SECONDS = 60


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
    """One worker per server process: it indexes book by book, and unloads the idle model."""

    def __init__(
        self,
        load: Callable[[Settings], Embedder] = load_model,
        *,
        background: bool = True,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Make an indexer.

        Args:
            load: Loads the embedding model; the tests pass a fake.
            background: False only in tests: `wake` then counts the call and starts no thread.
            clock: Seconds, for the idle time; the tests pass one they can move.
        """
        self.load = load
        self.background = background
        self.clock = clock
        self.wakes = 0
        self._model: Embedder | None = None
        self._model_error: str | None = None
        self._loaded_once = False
        self._users = 0
        self._last_used = 0.0
        self._model_lock = threading.Lock()
        self._current_book: str | None = None
        self._vectors: tuple[tuple, VectorIndex] | None = None
        self._cache: dict[str, tuple[tuple, Any]] = {}
        # Test books whose descriptors could not be loaded: tried once per process.
        self._undescribable: set[str] = set()
        self._generation = 0
        self._retry = False
        self._wake = threading.Event()
        self._stopping = threading.Event()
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

    def stop(self, timeout: float) -> bool:
        """End the work after the book in hand, and start none again.

        Args:
            timeout: How many seconds to wait for the worker thread to end.

        Returns:
            Whether no worker thread is left running.
        """
        self._stopping.set()
        self._wake.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout)
        return not self.running

    @property
    def stopping(self) -> bool:
        """Whether a stop was asked for."""
        return self._stopping.is_set()

    @property
    def running(self) -> bool:
        """Whether the worker thread is alive."""
        return self._thread is not None and self._thread.is_alive()

    def _loop(self) -> None:
        while True:
            woken = self._wake.wait(timeout=IDLE_CHECK_SECONDS)
            if self._stopping.is_set():
                break
            try:
                if woken:
                    self._wake.clear()
                    with Session(get_engine()) as session:
                        self.run_once(session, get_settings())
                self.unload_if_idle(get_settings())
            except Exception:
                log.exception("Indexing stopped", extra={"event": "indexing_failed"})

    @contextmanager
    def using_model(self, settings: Settings, *, retry: bool = False) -> Iterator[Embedder | None]:
        """The model, loaded if it is not, and kept loaded until the block ends.

        Args:
            settings: Names the model and the cache directory.
            retry: Load it again even if it failed before.

        Yields:
            The model, or None when it cannot be loaded.
        """
        with self._model_lock:
            model = self._ensure_model(settings, retry)
            if model is not None:
                self._users += 1
        try:
            yield model
        finally:
            if model is not None:
                with self._model_lock:
                    self._users -= 1
                    self._last_used = self.clock()

    def unload_if_idle(self, settings: Settings) -> bool:
        """Unload the model and the vectors when nothing has used them for IDLE_SECONDS.

        Then ask the system to drop the database and the model files from its file cache.

        Args:
            settings: Names the database and the model cache directory.

        Returns:
            Whether they were unloaded.
        """
        with self._model_lock:
            if self._model is None or self._users or self.clock() - self._last_used < IDLE_SECONDS:
                return False
            self._model = None
            self._vectors = None
            self._cache = {}
        gc.collect()
        _release_freed_memory()
        for path in _cached_files(settings):
            _drop_from_cache(path)
        log.info("Unloaded the idle embedding model", extra={"event": "model_unloaded"})
        return True

    def model_loaded(self) -> bool:
        """Whether the model is in memory now."""
        return self._model is not None

    def books_changed(self) -> None:
        """Note that a book's chunks were stored or deleted, so the vectors are loaded again."""
        self._generation += 1

    def cached[T](self, name: str, key: tuple, load: Callable[[], T]) -> T:
        """A value kept until the model unloads, a book changes, or `key` changes.

        Args:
            name: Which value.
            key: What the value depends on, besides the books.
            load: Makes the value when there is none to reuse.
        """
        full = (self._generation, *key)
        held = self._cache.get(name)
        if held is None or held[0] != full:
            self._cache[name] = (full, load())
        return self._cache[name][1]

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
            self._loaded_once = True
            self._last_used = self.clock()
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
        if retry:
            self._undescribable.clear()
        todo = books_to_index(session, settings.embedding_model, retry_failed=retry)
        # With nothing to index, the model is loaded only to find out whether it can be.
        if (
            not todo
            and not self._to_describe(session, settings)
            and self._loaded_once
            and self._model_error is None
        ):
            return 0
        tried = 0
        with self.using_model(settings, retry=retry) as model:
            if model is None:
                return 0
            for book in todo:
                if self._stopping.is_set() or not _active(session):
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
            self._describe(session, settings, model)
        return tried

    def _to_describe(self, session: Session, settings: Settings) -> list[experiment_data.BookState]:
        """The experiment's test books here that are indexed and still lack descriptors."""
        try:
            data = experiment_data.load_from(settings)
        except CorpusError:
            return []
        if data is None:
            return []
        return [
            state
            for state in experiment_data.books_to_describe(session, data, settings.embedding_model)
            if state.book.file not in self._undescribable
        ]

    def _describe(self, session: Session, settings: Settings, model: Embedder) -> None:
        """Load the logged descriptors of each indexed test book, so all six methods work."""
        todo = self._to_describe(session, settings)
        data = experiment_data.load_from(settings) if todo else None
        for state in todo if data else []:
            if self._stopping.is_set() or not _active(session):
                break
            self._current_book = f"{state.book.title} (descriptors)"
            try:
                experiment_data.describe_book(session, data, state, settings, model)
                self.books_changed()
            except (CorpusError, IntegrityError) as exc:
                self._undescribable.add(state.book.file)
                log.warning(
                    "Could not load the experiment's descriptors of %s: %s",
                    state.book.file,
                    exc,
                    extra={"event": "descriptors_skipped", "book_id": state.book_id},
                )
            finally:
                self._current_book = None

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
        elif not self._loaded_once:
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


def _release_freed_memory() -> None:
    """Hand the memory freed by the model back to the system.

    glibc keeps freed memory for later use, so the process stays at about 0.6 GB without
    this. Other C libraries, such as on macOS, have no such call, and nothing is done.
    """
    with suppress(OSError, AttributeError):
        ctypes.CDLL("libc.so.6").malloc_trim(0)


def _cached_files(settings: Settings) -> list[Path]:
    """The files a search reads: the database and every file of the model cache."""
    database = database_file(settings)
    files = [database] if database is not None else []
    if settings.model_cache_dir.is_dir():
        files += [path for path in settings.model_cache_dir.rglob("*") if path.is_file()]
    return files


def _drop_from_cache(path: Path) -> None:
    """Ask the system to drop a file's pages from its file cache.

    Linux counts a container's file cache as the container's memory: after one search on
    the experiment's 40 books, the database and the model hold 0.6 GB of it. Systems
    without this call, such as Windows, keep their cache, and nothing is done.
    """
    with suppress(OSError, AttributeError):
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.posix_fadvise(descriptor, 0, 0, os.POSIX_FADV_DONTNEED)
        finally:
            os.close(descriptor)


def _active(session: Session) -> bool:
    session.expire_all()
    current = instance_settings.load(session)
    return current.librarian_enabled and current.llm_connected


indexer = Indexer()
