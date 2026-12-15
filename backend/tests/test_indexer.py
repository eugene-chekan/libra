"""The background indexer: it works only while the librarian is ready, and reports its state."""

import subprocess
import sys
import threading
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import instance_settings, library
from app.config import Settings, get_settings
from app.db import get_engine, run_migrations
from app.instance_settings import (
    DEFAULTS,
    LIBRARIAN_ENABLED,
    LIBRARIAN_METHOD,
    LIBRARIAN_METHODS,
    LLM_API_KEY,
    LLM_METHODS,
)
from app.models import Book, IndexFailure
from rag import indexer as indexer_module
from rag.index import indexed_book_ids
from rag.indexer import (
    DOWNLOADING,
    IDLE_SECONDS,
    INDEXING,
    MODEL_FAILED,
    NO_LLM,
    OFF,
    READY,
    Indexer,
)
from tests.corpus_helpers import chapters_book
from tests.epub_factory import Chapter, build_epub
from tests.fake_embedder import FakeEmbedder

READY_SETTINGS = {LIBRARIAN_ENABLED: True, LLM_API_KEY: "sk-test"}


def add(session: Session, settings: Settings, path: Path) -> Book:
    with path.open("rb") as source:
        return library.add_book_from_file(session, source, path.name, settings, uploaded_by=None)


def add_books(session: Session, settings: Settings, folder: Path, count: int) -> list[Book]:
    return [
        add(session, settings, chapters_book(folder, f"book{n}.epub", [30])) for n in range(count)
    ]


class Loads:
    """A model loader that counts its calls, and can fail."""

    def __init__(self, error: Exception | None = None) -> None:
        self.calls = 0
        self.error = error

    def __call__(self, _: Settings) -> FakeEmbedder:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return FakeEmbedder()


def test_nothing_is_loaded_or_indexed_while_the_librarian_is_off_or_has_no_llm(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    add_books(session, settings, tmp_path, 1)
    loads = Loads()
    indexer = Indexer(loads, background=False)

    assert indexer.run_once(session, settings) == 0
    assert indexer.status(session, settings).state == OFF
    instance_settings.update(session, {LIBRARIAN_ENABLED: True})
    assert indexer.run_once(session, settings) == 0
    assert indexer.status(session, settings).state == NO_LLM
    assert loads.calls == 0


def test_the_model_is_loaded_once_and_every_book_is_indexed(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    books = add_books(session, settings, tmp_path, 2)
    instance_settings.update(session, READY_SETTINGS)
    loads = Loads()
    indexer = Indexer(loads, background=False)
    assert indexer.status(session, settings).state == DOWNLOADING

    assert indexer.run_once(session, settings) == 2
    assert indexer.run_once(session, settings) == 0

    assert loads.calls == 1
    assert indexed_book_ids(session, settings.embedding_model) == {b.id for b in books}
    status = indexer.status(session, settings)
    assert (status.state, status.books, status.indexed, status.pending) == (READY, 2, 2, 0)


def test_a_new_book_makes_the_state_indexing_until_it_is_done(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    add_books(session, settings, tmp_path, 1)
    instance_settings.update(session, READY_SETTINGS)
    indexer = Indexer(Loads(), background=False)
    indexer.run_once(session, settings)

    add(session, settings, chapters_book(tmp_path, "new.epub", [30]))

    assert indexer.status(session, settings).state == INDEXING
    indexer.run_once(session, settings)
    assert indexer.status(session, settings).state == READY


def test_a_model_that_fails_to_load_is_reported_and_tried_again_only_on_retry(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    add_books(session, settings, tmp_path, 1)
    instance_settings.update(session, READY_SETTINGS)
    loads = Loads(RuntimeError("no network"))
    indexer = Indexer(loads, background=False)

    assert indexer.run_once(session, settings) == 0
    status = indexer.status(session, settings)
    assert (status.state, status.model_error) == (MODEL_FAILED, "RuntimeError: no network")
    indexer.run_once(session, settings)
    assert loads.calls == 1

    loads.error = None
    indexer.wake(retry=True)
    assert indexer.run_once(session, settings) == 1
    assert loads.calls == 2
    assert indexer.status(session, settings).state == READY


def test_failed_books_are_tried_again_only_on_retry(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    empty = build_epub(tmp_path / "empty.epub", titles=["Empty"], chapters=[Chapter("c.xhtml", "")])
    add(session, settings, empty)
    instance_settings.update(session, READY_SETTINGS)
    indexer = Indexer(Loads(), background=False)

    assert indexer.run_once(session, settings) == 1
    assert indexer.run_once(session, settings) == 0
    indexer.wake(retry=True)
    assert indexer.run_once(session, settings) == 1
    assert indexer.status(session, settings).failed == 1


def test_turning_the_librarian_off_stops_after_the_book_in_hand(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    add_books(session, settings, tmp_path, 3)
    instance_settings.update(session, READY_SETTINGS)

    class TurnsOff(FakeEmbedder):
        def embed(self, documents, **kwargs):
            instance_settings.update(session, {LIBRARIAN_ENABLED: False})
            return super().embed(documents, **kwargs)

    indexer = Indexer(lambda _: TurnsOff(), background=False)

    assert indexer.run_once(session, settings) == 1
    assert len(indexed_book_ids(session, settings.embedding_model)) == 1


def test_a_stop_ends_indexing_after_the_book_in_hand(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    add_books(session, settings, tmp_path, 3)
    instance_settings.update(session, READY_SETTINGS)
    indexer: Indexer

    class Stops(FakeEmbedder):
        def embed(self, documents, **kwargs):
            indexer.stop(timeout=0)
            return super().embed(documents, **kwargs)

    indexer = Indexer(lambda _: Stops(), background=False)

    assert indexer.run_once(session, settings) == 1
    assert len(indexed_book_ids(session, settings.embedding_model)) == 1


@pytest.fixture(name="installation")
def installation_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[None]:
    """A real database file, as the worker thread opens it through get_engine."""
    monkeypatch.setenv("LIBRA_DATABASE_URL", f"sqlite:///{tmp_path / 'libra.db'}")
    monkeypatch.setenv("LIBRA_LIBRARY_DIR", str(tmp_path / "library"))
    get_settings.cache_clear()
    get_engine.cache_clear()
    run_migrations()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_the_worker_thread_indexes_after_a_wake(installation: None, tmp_path: Path) -> None:
    settings = get_settings()
    with Session(get_engine()) as session:
        add_books(session, settings, tmp_path, 2)
        instance_settings.update(session, READY_SETTINGS)
    done = threading.Event()

    class Indexes(FakeEmbedder):
        def embed(self, documents, **kwargs):
            yield from super().embed(documents, **kwargs)
            done.set()

    indexer = Indexer(lambda _: Indexes())
    indexer.wake()

    assert done.wait(timeout=10)
    with Session(get_engine()) as session:
        for _ in range(100):
            if indexer.status(session, settings).state == READY:
                break
            threading.Event().wait(0.05)
        assert indexer.status(session, settings).state == READY


def test_a_reader_sees_the_state_and_counts(client: TestClient) -> None:
    response = client.get("/librarian/status")

    assert response.status_code == 200
    assert response.json() == {
        "state": OFF,
        "books": 0,
        "indexed": 0,
        "failed": 0,
        "pending": 0,
        "methods": [m for m in LIBRARIAN_METHODS if m not in LLM_METHODS],
        "default_method": DEFAULTS[LIBRARIAN_METHOD],
    }


def test_an_admin_sees_every_failure_with_its_title(
    admin_client: TestClient, session: Session, settings: Settings, tmp_path: Path
) -> None:
    empty = build_epub(tmp_path / "empty.epub", titles=["Empty"], chapters=[Chapter("c.xhtml", "")])
    book = add(session, settings, empty)
    session.add(IndexFailure(book_id=book.id, reason="it has no body text to search"))
    session.commit()

    progress = admin_client.get("/settings/librarian").json()

    assert progress["failed"] == 1
    assert progress["current_book"] is None
    assert progress["model_error"] is None
    [failure] = progress["failures"]
    assert (failure["book_id"], failure["title"], failure["reason"]) == (
        book.id,
        "Empty",
        "it has no body text to search",
    )


def test_a_reader_cannot_see_the_progress_or_ask_for_a_retry(client: TestClient) -> None:
    assert client.get("/settings/librarian").status_code == 403
    assert client.post("/settings/librarian/retry").status_code == 403


def test_an_upload_a_settings_change_and_a_retry_wake_the_indexer(
    admin_client: TestClient, quiet_indexer: Indexer, tmp_path: Path
) -> None:
    before = quiet_indexer.wakes
    path = chapters_book(tmp_path, "dune.epub", [30])

    with path.open("rb") as source:
        assert admin_client.post("/books/upload", files={"file": ("dune.epub", source)}).is_success
    admin_client.patch("/settings", json={"librarian_enabled": True})
    admin_client.post("/settings/librarian/retry")

    assert quiet_indexer.wakes == before + 3


def test_the_server_start_wakes_the_indexer(quiet_indexer: Indexer) -> None:
    from app.main import create_app

    with TestClient(create_app()):
        pass

    assert quiet_indexer.wakes == 1


def test_the_server_stop_stops_the_indexer(quiet_indexer: Indexer) -> None:
    from app.main import create_app

    with TestClient(create_app()):
        assert not quiet_indexer.stopping

    assert quiet_indexer.stopping


def test_the_server_does_not_load_the_model_runtime_at_start() -> None:
    """onnxruntime writes to stderr when it loads, and the image's log must stay clean."""
    result = subprocess.run(
        [sys.executable, "-c", "import sys, app.main; print('onnxruntime' in sys.modules)"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip().splitlines()[-1] == "False"


def test_a_book_deleted_while_it_is_embedded_is_skipped_and_the_rest_indexed(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    first, second = add_books(session, settings, tmp_path, 2)
    instance_settings.update(session, READY_SETTINGS)
    deleted: list[int] = []

    class DeletesTheFirst(FakeEmbedder):
        def embed(self, documents, **kwargs):
            if not deleted:
                library.delete_book(session, first.id, settings)
                deleted.append(first.id)
            return super().embed(documents, **kwargs)

    indexer = Indexer(lambda _: DeletesTheFirst(), background=False)

    assert indexer.run_once(session, settings) == 2
    assert indexed_book_ids(session, settings.embedding_model) == {second.id}


def test_a_failed_model_names_the_reason_fastembed_logged(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    """fastembed raises one exception that names no reason; the reason is in its log."""
    from loguru import logger

    add_books(session, settings, tmp_path, 1)
    instance_settings.update(session, READY_SETTINGS)

    def fails_like_fastembed(_: Settings) -> FakeEmbedder:
        logger.error("Could not download model from HuggingFace: [Errno 13] Permission denied")
        raise ValueError("Could not load model BAAI/bge-base-en-v1.5 from any source.")

    indexer = Indexer(fails_like_fastembed, background=False)
    indexer.run_once(session, settings)

    assert indexer.status(session, settings).model_error == (
        "ValueError: Could not load model BAAI/bge-base-en-v1.5 from any source. "
        "(Could not download model from HuggingFace: [Errno 13] Permission denied)"
    )


class Clock:
    """Seconds that move only when a test moves them."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(name="idle")
def idle_fixture(
    session: Session, settings: Settings, tmp_path: Path
) -> tuple[Indexer, Clock, Loads]:
    """An indexer that has indexed one book, with a clock the test moves."""
    add_books(session, settings, tmp_path, 1)
    instance_settings.update(session, READY_SETTINGS)
    clock, loads = Clock(), Loads()
    indexer = Indexer(loads, background=False, clock=clock)
    indexer.run_once(session, settings)
    return indexer, clock, loads


def test_an_idle_model_and_its_vectors_are_unloaded_and_the_librarian_stays_ready(
    session: Session, settings: Settings, idle: tuple[Indexer, Clock, Loads]
) -> None:
    indexer, clock, _ = idle
    indexer.vectors(session, settings)

    clock.now += IDLE_SECONDS - 1
    assert not indexer.unload_if_idle(settings)
    clock.now += 1
    assert indexer.unload_if_idle(settings)

    assert not indexer.model_loaded()
    assert indexer._vectors is None
    assert indexer.status(session, settings).state == READY


def test_a_model_in_use_is_not_unloaded_and_its_idle_time_starts_after_the_use(
    settings: Settings, idle: tuple[Indexer, Clock, Loads]
) -> None:
    indexer, clock, _ = idle

    with indexer.using_model(settings):
        clock.now += IDLE_SECONDS * 2
        assert not indexer.unload_if_idle(settings)

    assert not indexer.unload_if_idle(settings)
    clock.now += IDLE_SECONDS
    assert indexer.unload_if_idle(settings)


def test_an_unloaded_model_is_loaded_again_when_it_is_needed(
    session: Session, settings: Settings, idle: tuple[Indexer, Clock, Loads], tmp_path: Path
) -> None:
    indexer, clock, loads = idle
    clock.now += IDLE_SECONDS
    indexer.unload_if_idle(settings)

    assert indexer.run_once(session, settings) == 0
    assert loads.calls == 1

    add(session, settings, chapters_book(tmp_path, "new.epub", [30]))
    assert indexer.run_once(session, settings) == 1
    assert loads.calls == 2
    assert indexer.model_loaded()


def test_the_unload_drops_the_database_and_the_model_files_from_the_cache(
    settings: Settings,
    idle: tuple[Indexer, Clock, Loads],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    indexer, clock, _ = idle
    database = tmp_path / "libra.db"
    database.write_bytes(b"db")
    model_file = tmp_path / "models" / "bge" / "model.onnx"
    model_file.parent.mkdir(parents=True)
    model_file.write_bytes(b"model")
    on_disk = settings.model_copy(
        update={"database_url": f"sqlite:///{database}", "model_cache_dir": tmp_path / "models"}
    )
    dropped: list[Path] = []
    monkeypatch.setattr(indexer_module, "_drop_from_cache", dropped.append)

    assert not indexer.unload_if_idle(on_disk)
    assert dropped == []
    clock.now += IDLE_SECONDS
    assert indexer.unload_if_idle(on_disk)

    assert sorted(dropped) == sorted([database, model_file])


def test_dropping_a_file_from_the_cache_is_skipped_where_the_system_has_no_such_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "libra.db"
    path.write_bytes(b"db")
    monkeypatch.delattr(indexer_module.os, "posix_fadvise", raising=False)

    indexer_module._drop_from_cache(path)
    indexer_module._drop_from_cache(tmp_path / "gone.db")

    assert path.read_bytes() == b"db"


def test_the_worker_thread_unloads_the_idle_model(
    installation: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(indexer_module, "IDLE_SECONDS", 0)
    monkeypatch.setattr(indexer_module, "IDLE_CHECK_SECONDS", 0.05)
    settings = get_settings()
    with Session(get_engine()) as session:
        add_books(session, settings, tmp_path, 1)
        instance_settings.update(session, READY_SETTINGS)
    indexer = Indexer(Loads())

    indexer.wake()

    for _ in range(200):
        if indexer._loaded_once and not indexer.model_loaded():
            break
        threading.Event().wait(0.05)
    assert indexer._loaded_once
    assert not indexer.model_loaded()


def test_the_worker_thread_ends_on_a_stop(installation: None) -> None:
    indexer = Indexer(Loads())
    indexer.wake()
    assert indexer.running

    assert indexer.stop(timeout=10)
    assert not indexer.running
