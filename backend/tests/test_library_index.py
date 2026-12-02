"""Indexing library books for the librarian: one book at a time, a failure recorded."""

import sqlite3
from collections.abc import Generator
from pathlib import Path

import pytest
from sqlmodel import Session, select

from app import instance_settings, library, storage
from app.cli import index_library_command
from app.config import Settings, get_settings
from app.db import get_engine, run_migrations
from app.models import Book, Chunk, ChunkVector, Descriptor, IndexFailure
from rag.chunking import CHUNKER_VERSION
from rag.index import (
    books_to_index,
    index_counts,
    index_library_book,
    indexed_book_ids,
)
from tests.corpus_helpers import chapters_book
from tests.epub_factory import Chapter, build_epub
from tests.fake_embedder import FakeEmbedder


def add(session: Session, settings: Settings, path: Path) -> Book:
    with path.open("rb") as source:
        return library.add_book_from_file(session, source, path.name, settings, uploaded_by=None)


def empty_book(folder: Path) -> Path:
    """A valid EPUB whose only chapter has no text to search."""
    return build_epub(folder / "empty.epub", titles=["Empty"], chapters=[Chapter("c.xhtml", "")])


def test_a_book_is_indexed_with_a_vector_for_each_chunk(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30, 40]))

    stored = index_library_book(session, book, settings, FakeEmbedder())

    chunks = session.exec(select(Chunk).where(Chunk.book_id == book.id)).all()
    assert stored == len(chunks) == 2
    assert {chunk.chunker_version for chunk in chunks} == {CHUNKER_VERSION}
    assert len(session.exec(select(ChunkVector)).all()) == 2
    assert indexed_book_ids(session, settings.embedding_model) == {book.id}
    assert books_to_index(session, settings.embedding_model) == []


def test_a_book_that_cannot_be_indexed_keeps_its_reason_and_is_skipped(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, empty_book(tmp_path))

    assert index_library_book(session, book, settings, FakeEmbedder()) == 0

    [failure] = session.exec(select(IndexFailure)).all()
    assert (failure.book_id, failure.reason) == (book.id, "it has no body text to search")
    assert books_to_index(session, settings.embedding_model) == []
    assert books_to_index(session, settings.embedding_model, retry_failed=True) == [book]


def test_a_missing_file_is_a_failure_not_a_crash(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30]))
    storage.resolve(book.file_path, settings.library_dir).unlink()

    assert index_library_book(session, book, settings, FakeEmbedder()) == 0
    assert session.get(IndexFailure, book.id) is not None


def test_a_book_indexed_after_a_failure_loses_the_failure(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30]))
    session.add(IndexFailure(book_id=book.id, reason="an earlier failure"))
    session.commit()

    assert index_library_book(session, book, settings, FakeEmbedder()) == 1
    assert session.get(IndexFailure, book.id) is None
    assert index_counts(session, settings.embedding_model).failed == 0


def test_chunks_by_another_model_are_replaced(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30]))
    index_library_book(session, book, settings, FakeEmbedder())
    other = settings.model_copy(update={"embedding_model": "another/model"})

    assert books_to_index(session, other.embedding_model) == [book]
    assert index_library_book(session, book, other, FakeEmbedder()) == 1
    assert indexed_book_ids(session, other.embedding_model) == {book.id}
    assert len(session.exec(select(Chunk)).all()) == 1


def test_a_book_whose_chunks_have_descriptors_is_indexed_again(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30]))
    index_library_book(session, book, settings, FakeEmbedder())
    [chunk] = session.exec(select(Chunk)).all()
    session.add(
        Descriptor(
            chunk_id=chunk.id,
            prompt_version="v1",
            model="m",
            position=0,
            text="a desert planet",
            vector=b"0000",
        )
    )
    session.commit()
    other = settings.model_copy(update={"embedding_model": "another/model"})

    assert index_library_book(session, book, other, FakeEmbedder()) == 1
    assert session.exec(select(Descriptor)).all() == []


def test_the_counts_add_up(session: Session, settings: Settings, tmp_path: Path) -> None:
    done = add(session, settings, chapters_book(tmp_path, "done.epub", [30]))
    broken = add(session, settings, empty_book(tmp_path))
    add(session, settings, chapters_book(tmp_path, "waiting.epub", [30]))
    index_library_book(session, done, settings, FakeEmbedder())
    index_library_book(session, broken, settings, FakeEmbedder())

    counts = index_counts(session, settings.embedding_model)

    assert (counts.books, counts.indexed, counts.failed, counts.pending) == (3, 1, 1, 1)


def test_deleting_a_book_removes_its_failure(
    session: Session, settings: Settings, tmp_path: Path
) -> None:
    book = add(session, settings, empty_book(tmp_path))
    index_library_book(session, book, settings, FakeEmbedder())

    library.delete_book(session, book.id, settings)

    assert session.exec(select(IndexFailure)).all() == []


@pytest.fixture(name="installation")
def installation_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[None]:
    """A real database file and library folder, as the CLI opens them."""
    monkeypatch.setenv("LIBRA_DATABASE_URL", f"sqlite:///{tmp_path / 'libra.db'}")
    monkeypatch.setenv("LIBRA_LIBRARY_DIR", str(tmp_path / "library"))
    get_settings.cache_clear()
    get_engine.cache_clear()
    run_migrations()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


def fake(_: Settings) -> FakeEmbedder:
    return FakeEmbedder()


def test_the_command_refuses_while_the_librarian_is_off_or_has_no_llm(
    installation: None, capsys: pytest.CaptureFixture[str]
) -> None:
    assert index_library_command(retry_failed=False, load=fake) == 1
    with Session(get_engine()) as session:
        instance_settings.update(session, {instance_settings.LIBRARIAN_ENABLED: True})
    assert index_library_command(retry_failed=False, load=fake) == 1

    err = capsys.readouterr().err
    assert "the librarian is off" in err
    assert "no LLM is set" in err


def test_the_command_indexes_every_book_and_retries_failed_ones_on_request(
    installation: None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = get_settings()
    with Session(get_engine()) as session:
        instance_settings.update(
            session,
            {instance_settings.LIBRARIAN_ENABLED: True, instance_settings.LLM_API_KEY: "sk-x"},
        )
        add(session, settings, chapters_book(tmp_path, "dune.epub", [30, 40]))
        add(session, settings, empty_book(tmp_path))

    assert index_library_command(retry_failed=False, load=fake) == 0
    assert index_library_command(retry_failed=False, load=fake) == 0
    assert index_library_command(retry_failed=True, load=fake) == 0

    out = capsys.readouterr().out
    assert out.count("dune.epub: 2 chunks") == 1
    assert out.count("Empty: failed") == 2
    assert "1 of 2 books are indexed; 1 failed." in out


def test_other_writers_are_not_locked_out_while_a_book_is_embedded(
    installation: None, tmp_path: Path
) -> None:
    """Embedding is slow; the database must stay writable for the rest of the app meanwhile."""
    settings = get_settings()
    with Session(get_engine()) as session:
        book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30]))
        index_library_book(session, book, settings, FakeEmbedder())  # chunks to replace
        other = settings.model_copy(update={"embedding_model": "another/model"})
        writes: list[str] = []

        class WritesMeanwhile(FakeEmbedder):
            def embed(self, documents, **kwargs):
                # Another connection, which gives up at once instead of waiting for a lock.
                url = str(get_engine().url).replace("sqlite:///", "")
                with sqlite3.connect(url, timeout=0) as other_writer:
                    other_writer.execute(
                        "UPDATE book SET title = 'Renamed' WHERE id = ?", (book.id,)
                    )
                writes.append("done")
                return super().embed(documents, **kwargs)

        index_library_book(session, book, other, WritesMeanwhile())

    assert writes == ["done"]
