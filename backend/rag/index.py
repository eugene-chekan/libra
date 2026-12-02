"""Storing books' chunks and their vectors, for search: the test books and the library."""

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import delete, func
from sqlmodel import Session, col, select

from app import library, storage
from app.config import Settings
from app.epub import InvalidEpubError
from app.models import Book, Chunk, ChunkVector, IndexFailure
from rag.chunking import CHUNKER_VERSION, TextChunk, chunk_book
from rag.corpus import CorpusBook, CorpusError, frozen_chunks
from rag.embeddings import Embedder, embed_passages, vector_bytes


def _stored_book(session: Session, book: CorpusBook) -> Book:
    stored = session.exec(
        select(Book).where(func.json_extract(Book.book_metadata, "$.sha256") == book.sha256)
    ).first()
    if stored is None:
        raise CorpusError(f"{book.file}: not in this database; run load-corpus first")
    return stored


def indexed_chunks(session: Session, book: CorpusBook) -> list[Chunk]:
    """A test book's stored chunks at this chunker version, in reading order.

    Raises:
        CorpusError: The book is not in the database, or it is not indexed.
    """
    stored = _stored_book(session, book)
    chunks = session.exec(
        select(Chunk)
        .where(Chunk.book_id == stored.id, Chunk.chunker_version == CHUNKER_VERSION)
        .order_by(col(Chunk.position))
    ).all()
    if not chunks:
        raise CorpusError(f"{book.file}: not indexed; run index first")
    return list(chunks)


def _is_indexed(session: Session, book: CorpusBook, book_id: int, model_name: str) -> bool:
    """Whether the book's chunks are stored at this chunker version, each with a vector.

    Raises:
        CorpusError: The chunks are stored, but their vectors are by another model.
    """
    chunk_ids = select(Chunk.id).where(
        Chunk.book_id == book_id, Chunk.chunker_version == CHUNKER_VERSION
    )
    chunks = session.exec(select(func.count()).select_from(chunk_ids.subquery())).one()
    if not chunks:
        return False
    vectors = session.exec(
        select(func.count())
        .select_from(ChunkVector)
        .where(col(ChunkVector.chunk_id).in_(chunk_ids), ChunkVector.model == model_name)
    ).one()
    if vectors != chunks:
        raise CorpusError(
            f"{book.file}: {vectors} of its {chunks} chunks have vectors for {model_name}; "
            "it was indexed with another model"
        )
    return True


def _store(
    session: Session,
    book_id: int,
    chunks: list[TextChunk],
    model: Embedder,
    model_name: str,
    before_write: Callable[[], None] | None = None,
) -> None:
    """Embed one book's chunks, then write them and their vectors in one transaction.

    The embedding comes first, before any statement that takes SQLite's write lock, so
    the slow part never keeps the rest of the app from writing.

    Args:
        session: Open database session.
        book_id: The book the chunks belong to.
        chunks: The book's chunks.
        model: The embedding model.
        model_name: Stored with each vector.
        before_write: Runs in the same transaction, just before the rows are added.
    """
    vectors = embed_passages(model, [chunk.text for chunk in chunks])
    try:
        if before_write is not None:
            before_write()
        rows = [
            Chunk(
                book_id=book_id,
                position=chunk.position,
                spine_index=chunk.spine_index,
                chapter_title=chunk.chapter_title,
                text=chunk.text,
                word_count=chunk.word_count,
                token_count=chunk.token_count,
                chunker_version=CHUNKER_VERSION,
            )
            for chunk in chunks
        ]
        session.add_all(rows)
        session.flush()
        session.add_all(
            ChunkVector(chunk_id=row.id, model=model_name, vector=vector_bytes(vector))
            for row, vector in zip(rows, vectors, strict=True)
        )
        session.commit()
    except BaseException:
        session.rollback()
        raise


def index_books(
    session: Session,
    books: list[CorpusBook],
    digests: dict[str, str],
    settings: Settings,
    model: Embedder,
    progress: Callable[[str], None] | None = None,
) -> tuple[int, int]:
    """Chunk and embed every test book not yet indexed at this chunker version.

    Every book is found and chunked, and its chunks checked, before anything is written.
    Then each book is written in its own transaction, so a stop leaves whole books only.

    Args:
        session: Open session on the experiment database.
        books: From `read_corpus`; pilot books are left out.
        digests: From `read_digests`.
        settings: Names the model and the library directory.
        model: The embedding model.
        progress: Told about each book once it is stored.

    Returns:
        How many books were indexed now, and how many already were.

    Raises:
        CorpusError: A test book is not in the database, its file is broken, its chunks are
            not the frozen ones, or it was indexed with another model.
    """
    tests = [(book, _stored_book(session, book)) for book in books if book.role == "test"]
    todo = [
        (book, stored)
        for book, stored in tests
        if not _is_indexed(session, book, stored.id, settings.embedding_model)
    ]
    chunked = [
        (
            book,
            stored,
            frozen_chunks(
                storage.resolve(stored.file_path, settings.library_dir),
                book.file,
                model.token_count,
                digests,
            ),
        )
        for book, stored in todo
    ]
    for book, stored, chunks in chunked:
        _store(session, stored.id, chunks, model, settings.embedding_model)
        if progress:
            progress(f"{book.file}: {len(chunks)} chunks")
    return len(chunked), len(tests) - len(chunked)


def indexed_book_ids(session: Session, model_name: str) -> set[int]:
    """The books whose chunks are stored at this chunker version, with vectors by this model.

    `_store` writes a book whole or not at all, so one vector stands for all of them.
    """
    rows = session.exec(
        select(Chunk.book_id)
        .join(ChunkVector, col(ChunkVector.chunk_id) == Chunk.id)
        .where(Chunk.chunker_version == CHUNKER_VERSION, ChunkVector.model == model_name)
        .distinct()
    )
    return set(rows.all())


def _failed_book_ids(session: Session) -> set[int]:
    return set(session.exec(select(IndexFailure.book_id)).all())


def books_to_index(session: Session, model_name: str, *, retry_failed: bool = False) -> list[Book]:
    """The library books not indexed yet, in id order; failed ones only when retried."""
    skip = indexed_book_ids(session, model_name)
    if not retry_failed:
        skip |= _failed_book_ids(session)
    return [book for book in session.exec(select(Book).order_by(Book.id)) if book.id not in skip]


def index_library_book(session: Session, book: Book, settings: Settings, model: Embedder) -> int:
    """Chunk and embed one library book, or record why it cannot be.

    Chunks left by another chunker version or model are replaced.

    Args:
        session: Open database session.
        book: A stored book.
        settings: Names the model and the library directory.
        model: The embedding model.

    Returns:
        How many chunks were stored; 0 when the book failed.
    """
    path = storage.resolve(book.file_path, settings.library_dir)
    try:
        chunks = chunk_book(path, model.token_count)
        if not chunks:
            raise InvalidEpubError("it has no body text to search")
    except (InvalidEpubError, OSError) as exc:
        session.merge(IndexFailure(book_id=book.id, reason=str(exc)))
        session.commit()
        return 0

    def replace_old() -> None:
        library.delete_chunks(session, book.id)
        session.exec(delete(IndexFailure).where(IndexFailure.book_id == book.id))

    _store(session, book.id, chunks, model, settings.embedding_model, before_write=replace_old)
    return len(chunks)


@dataclass(frozen=True)
class IndexCounts:
    """How far the library's indexing has come."""

    books: int
    indexed: int
    failed: int

    @property
    def pending(self) -> int:
        return self.books - self.indexed - self.failed


def index_counts(session: Session, model_name: str) -> IndexCounts:
    """Count the library's books by index state."""
    books = set(session.exec(select(Book.id)).all())
    indexed = indexed_book_ids(session, model_name) & books
    failed = _failed_book_ids(session) & books
    return IndexCounts(len(books), len(indexed), len(failed))
