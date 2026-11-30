"""Descriptor accuracy (protocol section 11, check 5): is each descriptor supported by its chunk?"""

import json
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from sqlmodel import Session

from app.models import Chunk
from rag.corpus import CorpusBook, CorpusError
from rag.descriptors import CHUNK_DESCRIPTORS, PROMPT_VERSION, append_log, logged_descriptors
from rag.evaluate import GENRES
from rag.index import indexed_chunks
from rag.sittings import ask_until, refuse_a_changed_file

ACCURACY_SEED = "accuracy-v1"
ACCURACY_CHUNKS = 50
CHUNK_PROMPT = "Press Enter to mark its descriptors (q = quit): "
SUPPORTED_PROMPT = "Supported by the text? (y = yes, n = no, q = quit): "
_ANSWERS = {"y": True, "n": False}


@dataclass(frozen=True, order=True)
class Sampled:
    """One chunk of the sample, with the descriptors its log entry gives."""

    file: str
    position: int
    descriptors: list[str]


def sample_chunks(books: list[CorpusBook], chunk_log: list[dict]) -> list[Sampled]:
    """The `ACCURACY_CHUNKS` chunks of check 5, picked with the seed `ACCURACY_SEED`.

    Only test-book chunks whose latest prompt-v1 answer gives valid descriptors can be
    picked: a chunk without descriptors has nothing to mark.

    Raises:
        CorpusError: Fewer chunks than that have valid descriptors.
    """
    tests = {book.file for book in books if book.role == "test"}
    latest = {
        (entry["file"], entry["position"]): entry
        for entry in chunk_log
        if entry["kind"] == "chunk"
        and entry["prompt_version"] == PROMPT_VERSION
        and entry["file"] in tests
    }
    valid = sorted(
        Sampled(file, position, descriptors)
        for (file, position), entry in latest.items()
        if (descriptors := logged_descriptors(entry, CHUNK_DESCRIPTORS)) is not None
    )
    if len(valid) < ACCURACY_CHUNKS:
        raise CorpusError(
            f"{len(valid)} chunks have valid descriptors; check 5 needs {ACCURACY_CHUNKS}"
        )
    return random.Random(ACCURACY_SEED).sample(valid, ACCURACY_CHUNKS)


@dataclass(frozen=True)
class Mark:
    """One line of the marks file: is one descriptor supported by its chunk's text?"""

    file: str
    book_sha256: str
    position: int
    chunker_version: int
    index: int
    descriptor: str
    supported: bool
    judged_at: str


def read_marks(path: Path) -> list[Mark]:
    """Read and check the marks file; a file that does not exist yet holds none.

    Raises:
        CorpusError: A line is not a valid mark, naming its number.
    """
    if not path.exists():
        return []
    records: list[Mark] = []
    seen: set[tuple[str, int, int]] = set()
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = Mark(**json.loads(line))
            except (ValueError, TypeError) as exc:
                raise CorpusError(f"{path.name} line {number}: not a mark ({exc})") from exc
            key = (record.file, record.position, record.index)
            if key in seen:
                raise CorpusError(f"{path.name} line {number}: this descriptor is marked twice")
            if not isinstance(record.supported, bool):
                raise CorpusError(f"{path.name} line {number}: supported is not true or false")
            seen.add(key)
            records.append(record)
    return records


def run_accuracy(
    session: Session,
    books: list[CorpusBook],
    chunk_log: list[dict],
    out: Path,
    ask: Callable[[str], str],
    show: Callable[[str], None],
    today: date,
) -> int:
    """Show each sampled chunk, and record whether each of its descriptors is supported.

    Args:
        session: Open session on the indexed experiment database.
        books: From `read_corpus`.
        chunk_log: The chunk descriptor log, from `read_log`.
        out: The marks file. Marks already there are kept, and marking resumes.
        ask: Shows a prompt and returns what the author typed.
        show: Prints a screen.
        today: Written into each mark.

    Returns:
        How many descriptors were marked in this session.

    Raises:
        CorpusError: Too few chunks to sample, a sampled chunk is not stored, a line of
            `out` is not a valid mark, or `out` changed during the session.
    """
    sample = sample_chunks(books, chunk_log)
    records = read_marks(out)
    done = {(r.file, r.position, r.index) for r in records}
    by_file = {book.file: book for book in books}
    total = ACCURACY_CHUNKS * CHUNK_DESCRIPTORS
    marked = 0
    for number, sampled in enumerate(sample, start=1):
        left = [
            (index, text)
            for index, text in enumerate(sampled.descriptors)
            if (sampled.file, sampled.position, index) not in done
        ]
        if not left:
            continue
        book = by_file[sampled.file]
        chunk = _stored(session, book, sampled.position)
        show(_chunk_screen(number, book, chunk))
        if ask(CHUNK_PROMPT).strip().lower() == "q":
            return marked
        for index, text in left:
            show(
                f"{len(records)}/{total} marked. Descriptor {index + 1}/{CHUNK_DESCRIPTORS}: {text}"
            )
            answer = ask_until(ask, SUPPORTED_PROMPT, lambda a: a.lower() in (*_ANSWERS, "q"))
            if answer.lower() == "q":
                return marked
            record = Mark(
                file=book.file,
                book_sha256=book.sha256,
                position=chunk.position,
                chunker_version=chunk.chunker_version,
                index=index,
                descriptor=text,
                supported=_ANSWERS[answer.lower()],
                judged_at=today.isoformat(),
            )
            refuse_a_changed_file(out, records, read_marks)
            append_log(out, asdict(record))
            records.append(record)
            marked += 1
    show(f"All {total} descriptors are marked.")
    return marked


def accuracy_summary(books: list[CorpusBook], marks: list[Mark]) -> list[dict]:
    """The share of marked descriptors that are supported, by genre and over all."""
    genre_of = {book.file: book.genre for book in books}
    lines = []
    for genre in ("all", *GENRES):
        mine = [mark for mark in marks if genre in ("all", genre_of[mark.file])]
        supported = sum(mark.supported for mark in mine)
        lines.append(
            {
                "genre": genre,
                "marked": len(mine),
                "supported": supported,
                "share": round(supported / len(mine), 3) if mine else None,
            }
        )
    return lines


def _stored(session: Session, book: CorpusBook, position: int) -> Chunk:
    for chunk in indexed_chunks(session, book):
        if chunk.position == position:
            return chunk
    raise CorpusError(f"{book.file}: chunk {position} of the sample is not stored")


def _chunk_screen(number: int, book: CorpusBook, chunk: Chunk) -> str:
    return "\n".join(
        [
            "",
            f"Chunk {number}/{ACCURACY_CHUNKS}: {book.title}, chapter "
            f"{chunk.chapter_title or '(no title)'} ({book.genre})",
            "",
            chunk.text,
            "",
            "A descriptor is supported when the text says or clearly shows it.",
            "",
        ]
    )
