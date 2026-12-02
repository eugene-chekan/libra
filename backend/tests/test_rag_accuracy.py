"""`rag accuracy`: check 5 of protocol section 11, descriptor accuracy."""

import dataclasses
import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from rag import accuracy
from rag.accuracy import (
    CHUNK_PROMPT,
    SUPPORTED_PROMPT,
    Mark,
    accuracy_summary,
    read_marks,
    run_accuracy,
    sample_chunks,
)
from rag.corpus import CorpusError
from rag.descriptors import CHUNK_DESCRIPTORS, append_log
from rag.evaluate import GENRES
from rag.index import indexed_chunks
from tests.test_rag_evaluate import Lab, lab_fixture  # noqa: F401
from tests.test_rag_import_descriptors import entry

TODAY = date(2026, 11, 30)
SAMPLE = 2


@pytest.fixture(autouse=True)
def small_sample(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test books hold a few chunks, not the 50 a real sample needs."""
    monkeypatch.setattr(accuracy, "ACCURACY_CHUNKS", SAMPLE)


def chunk_log(lab: Lab) -> list[dict]:
    return [
        entry(book.file, chunk.position)
        for book in lab.books
        if book.role == "test"
        for chunk in indexed_chunks(lab.session, book)
    ]


def answering(answers: list[str], prompts: list[str]):
    it: Iterator[str] = iter(answers)

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        return next(it)

    return ask


def mark(lab: Lab, out: Path, answers: list[str], shown: list[str] | None = None):
    prompts: list[str] = []
    screens = [] if shown is None else shown
    marked = run_accuracy(
        lab.session,
        lab.books,
        chunk_log(lab),
        out,
        answering(answers, prompts),
        screens.append,
        TODAY,
    )
    return marked, prompts


def test_only_test_chunks_with_valid_prompt_v1_descriptors_can_be_sampled(
    lab: Lab, monkeypatch: pytest.MonkeyPatch
) -> None:
    clean = chunk_log(lab)
    first, *rest = clean
    log = [
        *clean,
        {**first, "raw": "not json"},  # a later entry for the same chunk replaces the first
        entry("pilot.epub", 0),  # not a test book
        entry(first["file"], 999, prompt_version="v0"),  # another prompt
    ]
    expected = {(e["file"], e["position"]) for e in rest}

    monkeypatch.setattr(accuracy, "ACCURACY_CHUNKS", len(expected))
    assert {(s.file, s.position) for s in sample_chunks(lab.books, log)} == expected
    monkeypatch.setattr(accuracy, "ACCURACY_CHUNKS", len(expected) + 1)
    with pytest.raises(CorpusError, match="check 5 needs"):
        sample_chunks(lab.books, log)


def test_the_sample_is_fixed_and_does_not_depend_on_the_order_of_the_log(lab: Lab) -> None:
    clean = chunk_log(lab)

    sample = sample_chunks(lab.books, clean)

    assert len(sample) == SAMPLE
    assert all(len(s.descriptors) == CHUNK_DESCRIPTORS for s in sample)
    assert sample == sample_chunks(lab.books, clean[::-1])


def test_too_few_chunks_for_the_sample_are_refused(lab: Lab) -> None:
    with pytest.raises(CorpusError, match="check 5 needs"):
        sample_chunks(lab.books, chunk_log(lab)[: SAMPLE - 1])


def test_each_descriptor_of_each_sampled_chunk_is_marked_once(lab: Lab, tmp_path: Path) -> None:
    out = tmp_path / "marks.jsonl"
    answers = ["", "x", *("y" if n % 3 else "n" for n in range(CHUNK_DESCRIPTORS))] * SAMPLE
    shown: list[str] = []

    marked, prompts = mark(lab, out, answers, shown)

    total = SAMPLE * CHUNK_DESCRIPTORS
    records = read_marks(out)
    sample = sample_chunks(lab.books, chunk_log(lab))
    assert marked == len(records) == total
    assert [(r.file, r.position, r.index, r.descriptor) for r in records] == [
        (s.file, s.position, index, text)
        for s in sample
        for index, text in enumerate(s.descriptors)
    ]
    assert records[0].supported is False and records[1].supported is True
    assert prompts.count(CHUNK_PROMPT) == SAMPLE
    assert prompts.count(SUPPORTED_PROMPT) == total + SAMPLE
    assert shown[-1] == f"All {total} descriptors are marked."


def test_marking_stops_on_q_and_resumes_after_the_last_mark(lab: Lab, tmp_path: Path) -> None:
    out = tmp_path / "marks.jsonl"
    total = SAMPLE * CHUNK_DESCRIPTORS

    assert mark(lab, out, ["", "y", "q"])[0] == 1
    assert mark(lab, out, ["q"])[0] == 0
    first = read_marks(out)

    marked, _ = mark(
        lab, out, ["", *["n"] * (CHUNK_DESCRIPTORS - 1), "", *["n"] * CHUNK_DESCRIPTORS]
    )

    assert marked == total - 1
    assert read_marks(out)[0] == first[0]


def test_a_marks_file_that_changed_during_the_session_is_refused(lab: Lab, tmp_path: Path) -> None:
    out = tmp_path / "marks.jsonl"
    mark(lab, out, ["", "y", "q"])

    def ask(prompt: str) -> str:
        if prompt == SUPPORTED_PROMPT:
            append_log(out, dataclasses.asdict(Mark("x.epub", "b" * 64, 0, 1, 0, "d", True, "x")))
            return "y"
        return ""

    with pytest.raises(CorpusError, match="changed while this session was open"):
        run_accuracy(lab.session, lab.books, chunk_log(lab), out, ask, lambda _: None, TODAY)
    assert len(read_marks(out)) == 2


def test_a_descriptor_marked_twice_or_a_mark_that_is_not_true_or_false_is_refused(
    tmp_path: Path,
) -> None:
    record = dataclasses.asdict(Mark("a.epub", "a" * 64, 3, 1, 0, "d", True, "x"))
    out = tmp_path / "marks.jsonl"
    out.write_text(json.dumps(record) + "\n" + json.dumps(record) + "\n", encoding="utf-8")
    with pytest.raises(CorpusError, match="line 2: this descriptor is marked twice"):
        read_marks(out)

    out.write_text(json.dumps({**record, "supported": "yes"}) + "\n", encoding="utf-8")
    with pytest.raises(CorpusError, match="line 1: supported is not true or false"):
        read_marks(out)


def test_the_summary_counts_supported_marks_by_genre(lab: Lab) -> None:
    books = {book.genre: book for book in lab.books if book.role == "test"}
    first, second = (books[genre] for genre in GENRES)
    marks = [
        Mark(first.file, first.sha256, 0, 1, 0, "d", True, "x"),
        Mark(first.file, first.sha256, 0, 1, 1, "d", False, "x"),
        Mark(second.file, second.sha256, 0, 1, 0, "d", True, "x"),
    ]

    lines = {line["genre"]: line for line in accuracy_summary(lab.books, marks)}

    assert (lines["all"]["marked"], lines["all"]["supported"]) == (3, 2)
    assert lines[first.genre]["share"] == 0.5
    assert lines[second.genre]["share"] == 1.0
