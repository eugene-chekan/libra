"""`rag failure-review`: check 6 of protocol section 11, the reading sheet."""

import json
from pathlib import Path

import pytest

from app.cli import main
from rag.corpus import CorpusError
from rag.evaluate import GENRES, QUESTION_SETS, source_chunk, summarize, write_run
from rag.failures import (
    FAILURE_FILE,
    FAILURE_GENRE,
    FAILURE_PAIRS,
    FAILURE_QUESTIONS,
    failure_sample,
    write_failure_review,
)
from rag.index import indexed_chunks
from rag.report import MAIN_K
from rag.search import METHODS
from tests.test_rag_evaluate import Lab, lab_fixture  # noqa: F401
from tests.test_rag_import_descriptors import entry

(FOUND, MISSED), _ = FAILURE_PAIRS
OTHER_GENRE = next(genre for genre in GENRES if genre != FAILURE_GENRE)


def rows_for(question: str, genre: str, ranks: dict[str, int | None]) -> list[dict]:
    """One question's rows; a method not named in `ranks` misses."""
    return [
        {
            "question": question,
            "set": QUESTION_SETS[0],
            "genre": genre,
            "kind": "factual",
            "method": method,
            "rank": ranks.get(method),
        }
        for method in METHODS
    ]


def many(prefix: str, count: int, genre: str, ranks: dict[str, int | None]) -> list[dict]:
    return [row for n in range(count) for row in rows_for(f"{prefix}-{n:03d}", genre, ranks)]


def test_the_sample_takes_only_fiction_where_one_method_found_and_the_other_did_not() -> None:
    rows = [
        *many("a", 3, FAILURE_GENRE, {FOUND: 1}),
        *many("b", 2, FAILURE_GENRE, {MISSED: MAIN_K}),
        *many("both", 2, FAILURE_GENRE, {FOUND: 1, MISSED: 2}),
        *many("late", 2, FAILURE_GENRE, {FOUND: MAIN_K + 1}),
        *many("other", 2, OTHER_GENRE, {FOUND: 1}),
    ]

    sample = failure_sample(rows)

    assert sample[(FOUND, MISSED)] == ["a-000", "a-001", "a-002"]
    assert sample[(MISSED, FOUND)] == ["b-000", "b-001"]


def test_the_sample_is_capped_and_fixed() -> None:
    rows = many("a", FAILURE_QUESTIONS + 15, FAILURE_GENRE, {FOUND: 1})

    first = failure_sample(rows)[(FOUND, MISSED)]

    assert len(first) == FAILURE_QUESTIONS
    assert first == failure_sample(list(reversed(rows)))[(FOUND, MISSED)]


def write_lab_run(lab: Lab, run: Path, found_by: str) -> None:
    """A run where only `found_by` finds the fiction question's source chunk."""
    rows = [
        row for record in lab.records for row in rows_for(record.id, record.genre, {found_by: 3})
    ]
    write_run(run, rows, summarize(rows), {}, {})


def chunk_log(lab: Lab) -> list[dict]:
    return [
        entry(book.file, chunk.position)
        for book in lab.books
        if book.role == "test"
        for chunk in indexed_chunks(lab.session, book)
    ]


def test_the_sheet_shows_what_the_reader_needs_and_is_written_once(
    lab: Lab, tmp_path: Path
) -> None:
    run = tmp_path / "run"
    write_lab_run(lab, run, FOUND)
    [record] = [r for r in lab.records if r.genre == FAILURE_GENRE]
    log = chunk_log(lab)
    sets = {QUESTION_SETS[0]: lab.records}

    sample = write_failure_review(lab.session, run, sets, log, lab.queries)

    sheet = (run / FAILURE_FILE).read_text(encoding="utf-8")
    assert sample == {(FOUND, MISSED): [record.id], (MISSED, FOUND): []}
    assert record.question in sheet
    assert f"{FOUND} 3" in sheet
    [first_line, *_] = source_chunk(lab.session, record).text.splitlines()
    assert f"> {first_line}" in sheet
    [chunk_entry] = [e for e in log if (e["file"], e["position"]) == (record.file, record.position)]
    assert "; ".join(json.loads(chunk_entry["raw"])["descriptors"]) in sheet
    assert sheet.count("**Cause:**") == 1
    with pytest.raises(CorpusError, match="never written over"):
        write_failure_review(lab.session, run, sets, log, lab.queries)


def test_a_question_without_valid_descriptors_says_so(lab: Lab, tmp_path: Path) -> None:
    run = tmp_path / "run"
    write_lab_run(lab, run, FOUND)
    queries = [{**query, "raw": "not json"} for query in lab.queries]

    write_failure_review(lab.session, run, {QUESTION_SETS[0]: lab.records}, [], queries)

    sheet = (run / FAILURE_FILE).read_text(encoding="utf-8")
    assert "**Question descriptors:** (none valid)" in sheet
    assert "**Chunk descriptors:** (none valid)" in sheet


def test_a_sampled_question_that_is_not_used_is_refused(lab: Lab, tmp_path: Path) -> None:
    run = tmp_path / "run"
    write_lab_run(lab, run, FOUND)

    with pytest.raises(CorpusError, match="not a used question"):
        write_failure_review(lab.session, run, {QUESTION_SETS[0]: []}, [], lab.queries)


def test_the_command_names_a_changed_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = {name: tmp_path / name for name in ("corpus", "hand", "review", "queries", "chunks")}
    for path in files.values():
        path.write_text("", encoding="utf-8")
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"sha256": {}}), encoding="utf-8")

    code = main(
        [
            "rag",
            "failure-review",
            str(files["corpus"]),
            "--hand",
            str(files["hand"]),
            "--review",
            str(files["review"]),
            "--query-descriptors",
            str(files["queries"]),
            "--descriptors",
            str(files["chunks"]),
            "--run",
            str(run),
        ]
    )

    assert code == 1
    assert "is not the corpus.csv this run was made from" in capsys.readouterr().err
    assert not (run / FAILURE_FILE).exists()
