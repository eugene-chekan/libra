"""`rag judge-report`: the results of check 3, the checked sample."""

import json
from pathlib import Path

import pytest

from app.cli import main
from rag.checked import CHECKED_FILE, checked_rows, method_order, write_checked
from rag.corpus import CorpusError
from rag.evaluate import GENRES
from rag.judging import POOL_DEPTH, Judgement
from rag.search import METHODS

FIRST, SECOND, *_ = METHODS
FICTION, NON_FICTION = GENRES
SHA = "a" * 64
STRICT = f"source only recall@{POOL_DEPTH}"
LENIENT = f"judged recall@{POOL_DEPTH}"


def line(question: str, genre: str, method: str, rank: int, position: int, source: int) -> dict:
    return {
        "question": question,
        "genre": genre,
        "method": method,
        "rank": rank,
        "book_sha256": SHA,
        "position": position,
        "is_source": position == source,
    }


def pool_where(found: dict[str, list[int]], genre: str = FICTION, question: str = "q1") -> list:
    """Each method's first chunks are the positions given; the source chunk is position 0."""
    return [
        line(question, genre, method, rank, position, 0)
        for method in METHODS
        for rank, position in enumerate(found.get(method, [90 + n for n in range(POOL_DEPTH)]), 1)
    ]


def judged(pool: list[dict], relevant: set[int]) -> list[Judgement]:
    seen = {(p["question"], p["position"]) for p in pool if not p["is_source"]}
    return [
        Judgement(q, "x.epub", SHA, position, 1, position in relevant, "2026-11-30")
        for q, position in sorted(seen)
    ]


def row(rows: list[dict], method: str, genre: str = "all") -> dict:
    [found] = [r for r in rows if r["method"] == method and r["genre"] == genre]
    return found


def test_a_chunk_judged_relevant_counts_and_the_under_count_is_the_gap() -> None:
    pool = pool_where({FIRST: [0, 1, 2, 3, 4], SECOND: [5, 6, 7, 8, 9]})

    rows = checked_rows(pool, judged(pool, relevant={7}))

    assert (row(rows, FIRST)[STRICT], row(rows, FIRST)[LENIENT]) == (1.0, 1.0)
    assert (row(rows, SECOND)[STRICT], row(rows, SECOND)[LENIENT]) == (0.0, 1.0)
    assert row(rows, SECOND)["under-count (points)"] == 100.0
    assert row(rows, METHODS[2])[LENIENT] == 0.0


def test_the_scores_are_split_by_genre() -> None:
    pool = [
        *pool_where({SECOND: [5, 1, 2, 3, 4]}, FICTION, "q1"),
        *pool_where({}, NON_FICTION, "q2"),
    ]

    rows = checked_rows(pool, judged(pool, relevant={5}))

    assert row(rows, SECOND, FICTION)[LENIENT] == 1.0
    assert row(rows, SECOND, NON_FICTION)[LENIENT] == 0.0
    assert (row(rows, SECOND)["questions"], row(rows, SECOND)[LENIENT]) == (2, 0.5)


def test_a_chunk_not_judged_yet_is_refused() -> None:
    pool = pool_where({})

    with pytest.raises(CorpusError, match="not judged yet"):
        checked_rows(pool, judged(pool, relevant=set())[1:])


def test_the_order_of_methods_changes_when_judged_chunks_count(tmp_path: Path) -> None:
    pool = pool_where({FIRST: [5, 6, 7, 8, 9], SECOND: [0, 1, 2, 3, 4]})
    rows = checked_rows(pool, judged(pool, relevant={5}))

    assert method_order(rows, STRICT)[:2] == [SECOND, FIRST]
    assert method_order(rows, LENIENT)[:2] == [FIRST, SECOND]  # a tie keeps the protocol order

    out = write_checked(rows, tmp_path)
    assert out == tmp_path / CHECKED_FILE
    assert "Same order: no." in out.read_text(encoding="utf-8")
    with pytest.raises(CorpusError, match="never written over"):
        write_checked(rows, tmp_path)


def test_the_command_writes_the_results(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pool = pool_where({FIRST: [0, 1, 2, 3, 4]})
    pool_file = tmp_path / "pool.jsonl"
    pool_file.write_text("".join(json.dumps(p) + "\n" for p in pool), encoding="utf-8")
    judgements = tmp_path / "judgements.jsonl"
    judgements.write_text(
        "".join(json.dumps(j.__dict__) + "\n" for j in judged(pool, relevant=set())),
        encoding="utf-8",
    )
    args = ["rag", "judge-report", "--pool", str(pool_file), "--judgements", str(judgements)]

    assert main([*args, "--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / CHECKED_FILE).exists()
    assert main([*args, "--out-dir", str(tmp_path)]) == 1
    assert "never written over" in capsys.readouterr().err
