"""The librarian's reply: the passages search finds, as many as the setting asks for."""

from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import instance_settings, library
from app.config import Settings
from app.instance_settings import (
    LIBRARIAN_ENABLED,
    LIBRARIAN_METHOD,
    LIBRARIAN_METHODS,
    LIBRARIAN_PASSAGES,
    LLM_API_KEY,
    MAX_PASSAGES,
)
from app.librarian import (
    EXCERPT_CHARACTERS,
    FOUND,
    NOT_READY,
    NOTHING_FOUND,
    excerpt,
    generate_reply,
)
from app.models import Book, Chunk
from rag.embeddings import embed_query
from rag.index import index_library_book
from rag.indexer import IDLE_SECONDS, INDEXING, MODEL_FAILED, NO_LLM, OFF, Indexer
from rag.search import TEXT_METHODS
from tests.corpus_helpers import chapters_book
from tests.fake_embedder import FakeEmbedder

READY_SETTINGS = {LIBRARIAN_ENABLED: True, LLM_API_KEY: "sk-test"}


@pytest.fixture(name="settings")
def settings_fixture(settings: Settings) -> Settings:
    """No minimum score: the fake model's vectors are random, so its scores mean nothing.

    The tests of the minimum set their own.
    """
    return settings.model_copy(update={"librarian_min_score": -1.0})


def add(session: Session, settings: Settings, path: Path) -> Book:
    with path.open("rb") as source:
        return library.add_book_from_file(session, source, path.name, settings, uploaded_by=None)


@pytest.fixture(name="ready")
def ready_fixture(
    session: Session, settings: Settings, tmp_path: Path, quiet_indexer: Indexer
) -> Book:
    """A ready librarian over one indexed book of five chapters, one chunk each."""
    book = add(session, settings, chapters_book(tmp_path, "dune.epub", [30, 30, 30, 30, 30]))
    instance_settings.update(session, READY_SETTINGS)
    quiet_indexer.run_once(session, settings)
    return book


def reply(session: Session, settings: Settings, question: str) -> list[dict]:
    return list(generate_reply(session, settings, question))


def text_of(chunks: list[dict]) -> str:
    return "".join(c["text"] for c in chunks if c["type"] == "token").strip()


def citations(chunks: list[dict]) -> list[dict]:
    return [c for c in chunks if c["type"] == "citation"]


def test_a_reply_quotes_the_passage_that_holds_the_words(
    session: Session, settings: Settings, ready: Book
) -> None:
    chunks = reply(session, settings, "dunec3w5 dunec3w6")

    assert [c["type"] for c in chunks[:2]] == ["tool_status", "tool_status"]
    assert chunks[1]["summary"] == "Searched 1 of 1 books · bm25+dense"
    assert text_of(chunks) == FOUND
    first = citations(chunks)[0]
    assert (first["book_id"], first["title"], first["chapter_title"]) == (
        ready.id,
        "dune.epub",
        "Chapter 3",
    )
    assert first["excerpt"].startswith("dunec3w0 dunec3w1")
    source = session.exec(select(Chunk).where(Chunk.chapter_title == "Chapter 3")).one()
    assert first["spine_index"] == source.spine_index


def test_a_reply_has_as_many_passages_as_the_setting_asks(
    session: Session, settings: Settings, ready: Book
) -> None:
    assert len(citations(reply(session, settings, "dunec1w1"))) == 3

    instance_settings.update(session, {LIBRARIAN_PASSAGES: 2})
    assert len(citations(reply(session, settings, "dunec1w1"))) == 2

    instance_settings.update(session, {LIBRARIAN_PASSAGES: MAX_PASSAGES})
    assert len(citations(reply(session, settings, "dunec1w1"))) == 5


def test_a_word_search_with_no_match_gets_no_passage(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    """Dense search always returns its nearest passages, so only words can find nothing."""
    quiet_indexer._model = None
    quiet_indexer._model_error = "RuntimeError: no network"

    chunks = reply(session, settings, "zebra")

    assert text_of(chunks) == NOTHING_FOUND
    assert citations(chunks) == []
    assert chunks[1]["summary"].endswith("· bm25 (the model is not loaded)")


@pytest.mark.parametrize(
    ("changes", "state"),
    [({}, OFF), ({LIBRARIAN_ENABLED: True}, NO_LLM)],
)
def test_a_librarian_that_is_not_ready_says_why_and_quotes_nothing(
    session: Session, settings: Settings, changes: dict, state: str
) -> None:
    instance_settings.update(session, changes)

    chunks = reply(session, settings, "anything")

    assert text_of(chunks) == NOT_READY[state]
    assert citations(chunks) == []


def test_a_failed_model_still_searches_by_words_the_books_indexed_before(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    quiet_indexer._model = None
    quiet_indexer._model_error = "RuntimeError: no network"
    assert quiet_indexer.status(session, settings).state == MODEL_FAILED

    chunks = reply(session, settings, "dunec2w4")

    assert citations(chunks)[0]["chapter_title"] == "Chapter 2"
    assert chunks[1]["summary"].endswith("· bm25 (the model is not loaded)")


def test_while_indexing_the_reply_searches_the_books_done(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer, tmp_path: Path
) -> None:
    add(session, settings, chapters_book(tmp_path, "emma.epub", [30]))
    assert quiet_indexer.status(session, settings).state == INDEXING

    chunks = reply(session, settings, "dunec1w1")

    assert chunks[1]["summary"].startswith("Searched 1 of 2 books")
    assert citations(chunks)


def test_a_deleted_book_is_not_quoted_after_its_vectors_are_dropped(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    assert citations(reply(session, settings, "dunec1w1"))

    library.delete_book(session, ready.id, settings)
    quiet_indexer.books_changed()

    assert citations(reply(session, settings, "dunec1w1")) == []


def test_an_excerpt_is_cut_at_a_word_end() -> None:
    words = " ".join(f"word{n}" for n in range(200))

    cut = excerpt(words)

    assert len(cut) <= EXCERPT_CHARACTERS + 1
    assert cut.endswith("…")
    assert cut[:-1].split(" ")[-1] in words.split(" ")
    assert excerpt("short   text") == "short text"


def test_the_stored_reply_keeps_every_citation(
    client: TestClient, session: Session, settings: Settings, ready: Book
) -> None:
    conversation = client.get("/conversations/mine").json()

    client.post(f"/conversations/{conversation['id']}/messages", json={"content": "dunec4w2"})

    reply_message = client.get("/conversations/mine").json()["messages"][-1]
    stored = reply_message["meta"]["citations"]
    assert len(stored) == 3
    assert set(stored[0]) == {"book_id", "title", "chapter_title", "spine_index", "excerpt"}
    assert stored[0]["chapter_title"] == "Chapter 4"


def test_an_admin_sets_the_number_of_passages_within_its_range(
    admin_client: TestClient,
) -> None:
    assert admin_client.get("/settings").json()["librarian_passages"] == 3
    assert admin_client.patch("/settings", json={"librarian_passages": 5}).status_code == 200
    assert admin_client.patch("/settings", json={"librarian_passages": 0}).status_code == 422
    assert (
        admin_client.patch("/settings", json={"librarian_passages": MAX_PASSAGES + 1}).status_code
        == 422
    )
    assert admin_client.get("/settings").json()["librarian_passages"] == 5


def test_a_deleted_book_replaced_by_one_with_the_same_chunk_ids_is_not_quoted(
    admin_client: TestClient,
    session: Session,
    settings: Settings,
    ready: Book,
    quiet_indexer: Indexer,
    tmp_path: Path,
) -> None:
    """The case the delete hook exists for: the counts alone look the same afterwards."""
    before = quiet_indexer.vectors(session, settings)
    assert admin_client.delete(f"/books/{ready.id}").status_code == 204
    other = add(session, settings, chapters_book(tmp_path, "emma.epub", [30, 30, 30, 30, 30]))
    index_library_book(session, other, settings, FakeEmbedder())  # as the CLI would

    after = quiet_indexer.vectors(session, settings)

    assert list(after.ids) == list(before.ids)
    assert not (after.matrix == before.matrix).all()


@pytest.mark.parametrize("method", LIBRARIAN_METHODS)
def test_the_reply_searches_with_the_method_the_setting_names(
    session: Session, settings: Settings, ready: Book, method: str
) -> None:
    instance_settings.update(session, {LIBRARIAN_METHOD: method})

    chunks = reply(session, settings, "dunec2w4")

    assert chunks[1]["summary"] == f"Searched 1 of 1 books · {method}"
    assert citations(chunks)


def test_word_search_needs_no_model_so_it_never_falls_back(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    quiet_indexer._model = None
    quiet_indexer._model_error = "RuntimeError: no network"
    instance_settings.update(session, {LIBRARIAN_METHOD: "bm25"})

    chunks = reply(session, settings, "dunec2w4")

    assert chunks[1]["summary"] == "Searched 1 of 1 books · bm25"


def test_every_librarian_method_is_a_search_method_that_needs_no_descriptors() -> None:
    assert set(LIBRARIAN_METHODS) <= set(TEXT_METHODS)


def test_an_admin_sets_the_method_and_an_unknown_one_is_refused(admin_client: TestClient) -> None:
    assert admin_client.get("/settings").json()["librarian_method"] == "bm25+dense"
    assert (
        admin_client.patch("/settings", json={"librarian_method": "descriptors"}).status_code == 422
    )
    assert admin_client.patch("/settings", json={"librarian_method": "dense"}).status_code == 200
    assert admin_client.get("/settings").json()["librarian_method"] == "dense"


def test_a_question_after_the_model_was_unloaded_loads_it_and_searches_by_meaning(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    quiet_indexer._last_used -= IDLE_SECONDS
    assert quiet_indexer.unload_if_idle()

    chunks = reply(session, settings, "dunec2w4")

    assert chunks[1]["summary"] == "Searched 1 of 1 books · bm25+dense"
    assert citations(chunks)
    assert quiet_indexer.model_loaded()


def _best_score(session: Session, settings: Settings, indexer: Indexer, question: str) -> float:
    vectors = indexer.vectors(session, settings)
    return float(np.max(vectors.matrix @ embed_query(indexer._model, question)))


def test_a_best_passage_at_the_minimum_score_is_shown(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    best = _best_score(session, settings, quiet_indexer, "dunec2w4")
    at_minimum = settings.model_copy(update={"librarian_min_score": best})

    chunks = reply(session, at_minimum, "dunec2w4")

    assert text_of(chunks) == FOUND
    assert citations(chunks)


def test_below_the_minimum_score_nothing_is_shown_though_dense_search_finds_passages(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    """Dense search always has nearest passages; the minimum is what says none is about it."""
    best = _best_score(session, settings, quiet_indexer, "dunec2w4")
    above_best = settings.model_copy(update={"librarian_min_score": best + 1e-6})

    chunks = reply(session, above_best, "dunec2w4")

    assert text_of(chunks) == NOTHING_FOUND
    assert citations(chunks) == []
    assert chunks[1]["summary"] == "Searched 1 of 1 books · bm25+dense"


def test_word_search_without_the_model_has_no_score_so_it_shows_what_it_finds(
    session: Session, settings: Settings, ready: Book, quiet_indexer: Indexer
) -> None:
    quiet_indexer._model = None
    quiet_indexer._model_error = "RuntimeError: no network"
    unreachable = settings.model_copy(update={"librarian_min_score": 2.0})

    chunks = reply(session, unreachable, "dunec1w1")

    assert text_of(chunks) == FOUND
    assert chunks[1]["summary"].endswith("· bm25 (the model is not loaded)")
