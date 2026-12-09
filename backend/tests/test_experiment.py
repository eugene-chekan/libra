"""The experiment page: its saved data, the descriptors it loads into a library, and search."""

import csv
import hashlib
import json
import shutil
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import experiment, instance_settings, library, live_descriptors
from app.config import Settings
from app.experiment import NO_DIR
from app.instance_settings import LIBRARIAN_ENABLED, LLM_API_KEY
from app.models import Book, Chunk, Descriptor, ExperimentSearchRequest
from rag import experiment_data
from rag.chunking import CHUNKER_VERSION, chunk_book, chunks_digest
from rag.corpus import STATS_FIELDS, CorpusError
from rag.deepseek import HttpChat
from rag.descriptors import CHUNK_DESCRIPTORS, PROMPT_VERSION, QUESTION_DESCRIPTORS
from rag.experiment_data import INPUTS, MAIN_RUN
from rag.indexer import Indexer
from rag.search import DESCRIPTOR_METHODS, METHODS, TEXT_METHODS
from tests.corpus_helpers import chapters_book, row, words_as_tokens, write_csv
from tests.fake_deepseek import FakeDeepSeek

REPOSITORY_DATA = Path(__file__).resolve().parents[2] / "experiment"
READY = {LIBRARIAN_ENABLED: True, LLM_API_KEY: "sk-test"}
# Three chapters of each book, one chunk each.
CHAPTERS = [30, 30, 30]


def _descriptors(file: str, position: int, count: int) -> list[str]:
    return [f"{Path(file).stem} part {position} idea {n}" for n in range(count)]


def _answer(descriptors: list[str]) -> str:
    return json.dumps({"descriptors": descriptors})


def _write_jsonl(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")


def build_folder(folder: Path, books: list[Path]) -> Path:
    """A small experiment folder: two test books, one hand question on each, and a run."""
    folder.mkdir(parents=True)
    rows = [row(books[0], "fiction"), row(books[1], "non-fiction")]
    write_csv(folder / "corpus.csv", rows)
    chunked = {path.name: chunk_book(path, words_as_tokens) for path in books}
    with (folder / "corpus-stats.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=STATS_FIELDS)
        writer.writeheader()
        for line in rows:
            chunks = chunked[line["file"]]
            writer.writerow(
                {
                    "file": line["file"],
                    "genre": line["genre"],
                    "role": "test",
                    "words": 90,
                    "chunks": len(chunks),
                    "max_tokens": 30,
                    "short_chunks": len(chunks),
                    "chunker_version": CHUNKER_VERSION,
                    "chunks_sha256": chunks_digest(chunks),
                }
            )
    questions = []
    for number, line in enumerate(rows, start=1):
        chunks = chunked[line["file"]]
        questions.append(
            {
                "id": f"hand-{number:03}",
                "status": "kept",
                "file": line["file"],
                "book_sha256": line["sha256"],
                "genre": line["genre"],
                "position": 1,
                "chunker_version": CHUNKER_VERSION,
                "chunks_sha256": chunks_digest(chunks),
                "attempt": 0,
                "question": chunks[1].text,
                "kind": "factual",
                "reason": None,
                "written_at": "2026-10-20",
            }
        )
    _write_jsonl(folder / INPUTS["hand.jsonl"], questions)
    _write_jsonl(folder / INPUTS["review.jsonl"], [])
    _write_jsonl(
        folder / INPUTS["query-descriptors.jsonl"],
        [
            {
                "kind": "question",
                "id": question["id"],
                "question": question["question"],
                "prompt_version": PROMPT_VERSION,
                "status": "ok",
                "descriptors": [],
                "raw": _answer(_descriptors(question["file"], 1, QUESTION_DESCRIPTORS)),
            }
            for question in questions
        ],
    )
    _write_jsonl(
        folder / INPUTS["descriptors.jsonl"],
        [
            {
                "kind": "chunk",
                "file": name,
                "position": chunk.position,
                "prompt_version": PROMPT_VERSION,
                "status": "ok",
                "descriptors": [],
                "raw": _answer(_descriptors(name, chunk.position, CHUNK_DESCRIPTORS)),
            }
            for name, chunks in chunked.items()
            for chunk in chunks
        ],
    )
    run = folder / "runs" / MAIN_RUN
    run.mkdir(parents=True, exist_ok=True)
    (run / "run.json").write_text(
        json.dumps(
            {
                "protocol": "v1",
                "prompt_version": PROMPT_VERSION,
                "chunker_version": CHUNKER_VERSION,
                "depth": 100,
                "created_at": "2026-11-27T20:57:40+00:00",
                "git_commit": "abc",
                "embedding_model": "BAAI/bge-base-en-v1.5",
                "sha256": {
                    name: hashlib.sha256((folder / place).read_bytes()).hexdigest()
                    for name, place in INPUTS.items()
                },
            }
        ),
        encoding="utf-8",
    )
    (run / "ranks.csv").write_text(
        "question,set,genre,kind,method,rank\n"
        + "".join(f"hand-001,hand,fiction,factual,{method},3\n" for method in METHODS)
        + "".join(f"hand-002,hand,non-fiction,factual,{method},\n" for method in METHODS),
        encoding="utf-8",
    )
    (run / "summary.csv").write_text(
        "method,set,genre,questions,recall@5,recall@10,mrr@10\nbm25,all,all,2,0.5,0.5,0.1667\n",
        encoding="utf-8",
    )
    (run / "tests.csv").write_text(
        "name,family,comparison,questions,difference,low,high,p,p_holm\n"
        "H1 fiction,main,a vs b,1,0.0,-0.1,0.1,1.0,1.0\nH4,secondary,c vs d,2,0.1,0.0,0.2,0.5,\n",
        encoding="utf-8",
    )
    (run / "recall.csv").write_text(
        "method,genre,questions,recall@10,low,high\nbm25,all,2,0.5,0.0,1.0\n", encoding="utf-8"
    )
    return folder


@pytest.fixture(name="books")
def books_fixture(tmp_path: Path) -> list[Path]:
    source = tmp_path / "files"
    source.mkdir()
    return [
        chapters_book(source, "the-fiction.epub", CHAPTERS),
        chapters_book(source, "the-essays.epub", CHAPTERS),
    ]


@pytest.fixture(name="folder")
def folder_fixture(tmp_path: Path, books: list[Path]) -> Path:
    return build_folder(tmp_path / "experiment", books)


@pytest.fixture(name="settings")
def settings_fixture(library_dir: Path, folder: Path) -> Settings:
    """The test settings, with the small experiment folder."""
    return Settings(database_url="sqlite://", library_dir=library_dir, experiment_dir=folder)


@pytest.fixture(autouse=True)
def fresh_cache() -> None:
    experiment_data.load.cache_clear()
    live_descriptors._described.clear()


def add(session: Session, settings: Settings, path: Path) -> Book:
    with path.open("rb") as source:
        return library.add_book_from_file(session, source, path.name, settings, uploaded_by=None)


@pytest.fixture(name="ready")
def ready_fixture(
    session: Session, settings: Settings, books: list[Path], quiet_indexer: Indexer
) -> list[Book]:
    """Both test books in the library, indexed, with their descriptors loaded."""
    stored = [add(session, settings, path) for path in books]
    instance_settings.update(session, READY)
    quiet_indexer.run_once(session, settings)
    return stored


def test_the_repository_s_data_matches_its_run() -> None:
    data = experiment_data.load(REPOSITORY_DATA)

    assert len(data.books) == 40
    assert {question.set for question in data.questions.values()} == {"hand", "drafted"}
    assert len(data.ranks) == len(data.questions) * len(METHODS)
    assert set(data.query_descriptors) >= set(data.questions)


def test_a_changed_input_is_refused(folder: Path) -> None:
    changed = folder.parent / "changed"
    shutil.copytree(folder, changed)
    with (changed / INPUTS["review.jsonl"]).open("a", encoding="utf-8") as handle:
        handle.write("\n")

    with pytest.raises(CorpusError, match="differs from the one run"):
        experiment_data.load(changed)


def test_without_a_folder_the_page_says_why(client: TestClient, settings: Settings) -> None:
    settings.experiment_dir = None

    page = client.get("/experiment").json()

    assert page["available"] is False
    assert page["problem"] == NO_DIR
    assert page["methods"] == list(METHODS)
    assert client.get("/experiment/questions").json() == []


def test_the_page_needs_a_signed_in_user(anon_client: TestClient) -> None:
    assert anon_client.get("/experiment").status_code == 401


def test_the_indexer_loads_the_logged_descriptors_of_each_test_book(
    session: Session, settings: Settings, ready: list[Book]
) -> None:
    stored = session.exec(select(Descriptor)).all()

    assert len(stored) == len(ready) * len(CHAPTERS) * CHUNK_DESCRIPTORS
    assert {row.prompt_version for row in stored} == {PROMPT_VERSION}
    assert "the-fiction part 2 idea 7" in {row.text for row in stored}


def test_a_book_whose_chunks_differ_gets_no_descriptors(
    session: Session, settings: Settings, books: list[Path], quiet_indexer: Indexer
) -> None:
    # A book with the same sha256 and other chunks cannot be made, so the loaded frozen
    # digest is changed instead; `load` caches, so the indexer reads this same object.
    data = experiment_data.load(settings.experiment_dir.resolve())
    data.digests[books[0].name] = "0" * 64
    for path in books:
        add(session, settings, path)
    instance_settings.update(session, READY)

    quiet_indexer.run_once(session, settings)

    states = experiment_data.book_states(session, data, settings.embedding_model)
    assert [state.descriptors for state in states] == [False, True]
    # It is not tried again on every pass.
    assert quiet_indexer._to_describe(session, settings) == []


def test_the_overview_shows_the_run_and_the_library(client: TestClient, ready: list[Book]) -> None:
    page = client.get("/experiment").json()

    assert page["available"] is True
    assert page["protocol"]["run"] == MAIN_RUN
    assert page["protocol"]["question_descriptors"] == QUESTION_DESCRIPTORS
    assert [book["book_id"] for book in page["books"]] == [book.id for book in ready]
    assert all(book["indexed"] and book["descriptors"] for book in page["books"])
    assert page["search"]["books_described"] == 2
    assert page["tests"][1]["p_holm"] is None
    curve = next(c for c in page["curves"] if c["method"] == "bm25" and c["set"] == "all")
    # One of two questions has its source at rank 3.
    assert curve["values"][:4] == [0.0, 0.0, 0.5, 0.5]


def test_the_questions_list_names_each_book(client: TestClient) -> None:
    questions = client.get("/experiment/questions").json()

    assert [(q["id"], q["title"], q["set"]) for q in questions] == [
        ("hand-001", "the-fiction", "hand"),
        ("hand-002", "the-essays", "hand"),
    ]


def test_a_run_question_is_searched_by_all_six_methods(
    client: TestClient, ready: list[Book]
) -> None:
    result = client.post("/experiment/search", json={"question_id": "hand-001"}).json()

    assert [r["method"] for r in result["results"]] == list(METHODS)
    assert all(r["error"] is None for r in result["results"])
    # Passages carry the library's own title: here, the one in the EPUB.
    assert result["source"]["title"] == "the-fiction.epub"
    assert result["descriptors"] == _descriptors("the-fiction.epub", 1, QUESTION_DESCRIPTORS)
    bm25 = result["results"][0]
    # The question is the source chunk's own text, so word search puts it first.
    assert bm25["source_rank"] == 1
    assert bm25["passages"][0]["source"] is True
    assert bm25["run_rank"] == 3
    descriptors = next(r for r in result["results"] if r["method"] == "descriptors")
    assert descriptors["source_rank"] == 1


def test_the_source_is_whole_once_and_an_excerpt_in_each_method(
    client: TestClient, session: Session, ready: list[Book], monkeypatch: pytest.MonkeyPatch
) -> None:
    # The test chunks are shorter than a real excerpt, so a marker stands in for the cut.
    monkeypatch.setattr(experiment, "excerpt", lambda text: "cut")

    result = client.post("/experiment/search", json={"question_id": "hand-001"}).json()

    source = session.get(Chunk, result["source"]["chunk_id"])
    assert result["source"]["excerpt"] == " ".join(source.text.split())
    found = [p for r in result["results"] for p in r["passages"] if p["source"]]
    assert found
    assert {p["excerpt"] for p in found} == {"cut"}


def test_search_never_returns_a_book_outside_the_experiment(
    client: TestClient,
    session: Session,
    settings: Settings,
    ready: list[Book],
    tmp_path: Path,
    quiet_indexer: Indexer,
) -> None:
    # The same words as the first test book, plus a chapter, so it is another file.
    copy = tmp_path / "copy"
    copy.mkdir()
    other = add(session, settings, chapters_book(copy, "the-fiction.epub", [*CHAPTERS, 30]))
    quiet_indexer.run_once(session, settings)

    result = client.post("/experiment/search", json={"question_id": "hand-001", "count": 20}).json()

    found = {p["book_id"] for r in result["results"] for p in r["passages"]}
    assert found == {book.id for book in ready}
    assert other.id not in found


def test_a_typed_question_gets_its_descriptors_from_the_llm_once(
    session: Session, settings: Settings, ready: list[Book], monkeypatch: pytest.MonkeyPatch
) -> None:
    answer = _descriptors("the-essays.epub", 2, QUESTION_DESCRIPTORS)
    fake = FakeDeepSeek([_answer(answer)])
    monkeypatch.setattr(live_descriptors, "llm_client", lambda key, url: fake)
    request = ExperimentSearchRequest(question="what are the essays about", count=3)

    first = experiment.run_search(session, settings, request)
    again = experiment.run_search(session, settings, request)

    assert first.descriptors == answer
    assert again.descriptors == answer
    assert len(fake.calls) == 1
    descriptors = next(r for r in first.results if r.method == "descriptors")
    assert descriptors.passages[0].title == "the-essays.epub"
    assert first.source is None
    assert all(r.source_rank is None and r.run_rank is None for r in first.results)


def test_without_a_key_a_typed_question_gets_only_the_text_methods(
    session: Session, settings: Settings, ready: list[Book]
) -> None:
    instance_settings.update(session, {LLM_API_KEY: None})
    request = ExperimentSearchRequest(question="what are the essays about")

    result = experiment.run_search(session, settings, request)

    assert result.descriptors is None
    assert "No LLM key" in result.descriptors_note
    by_method = {r.method: r for r in result.results}
    assert all(by_method[m].error is None and by_method[m].passages for m in TEXT_METHODS)
    assert all(by_method[m].error == result.descriptors_note for m in DESCRIPTOR_METHODS)


def test_a_failed_llm_answer_is_reported_not_raised(
    session: Session, settings: Settings, ready: list[Book], monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeDeepSeek(["not json"] * 3)
    monkeypatch.setattr(live_descriptors, "llm_client", lambda key, url: fake)

    result = experiment.run_search(
        session, settings, ExperimentSearchRequest(question="what", methods=["descriptors"])
    )

    assert result.descriptors is None
    assert result.results[0].error == "The LLM gave no valid descriptors for this question."


def test_with_no_book_indexed_every_method_says_so(client: TestClient) -> None:
    result = client.post("/experiment/search", json={"question": "anything"}).json()

    assert {r["error"] for r in result["results"]} == {
        "No experiment book is indexed in this library yet."
    }


def test_search_refuses_a_bad_request(client: TestClient) -> None:
    assert client.post("/experiment/search", json={"question_id": "hand-999"}).status_code == 404
    assert (
        client.post("/experiment/search", json={"question": "x", "methods": ["grep"]}).status_code
        == 422
    )
    assert client.post("/experiment/search", json={"question": "  "}).status_code == 422
    assert client.post("/experiment/search", json={"question": "x", "count": 21}).status_code == 422


def test_an_unreachable_llm_is_reported_by_the_error_s_type(
    session: Session, settings: Settings, ready: list[Book], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no route", request=request)

    monkeypatch.setattr(
        live_descriptors,
        "llm_client",
        lambda key, url: HttpChat(key, url, 1, transport=httpx2.MockTransport(refuse)),
    )

    result = experiment.run_search(
        session, settings, ExperimentSearchRequest(question="who", methods=["descriptors"])
    )

    assert result.results[0].error == "The LLM could not be reached (ConnectError)."
