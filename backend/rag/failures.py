"""The failure review (protocol section 11, check 6): a reading sheet of fiction questions."""

import random
from pathlib import Path

from sqlmodel import Session

from rag.corpus import CorpusError
from rag.descriptors import (
    CHUNK_DESCRIPTORS,
    PROMPT_VERSION,
    QUESTION_DESCRIPTORS,
    logged_descriptors,
)
from rag.evaluate import source_chunk
from rag.questions import QuestionRecord, used_questions
from rag.report import MAIN_K, read_ranks
from rag.search import METHODS

FAILURE_SEED = "failures-v1"
FAILURE_QUESTIONS = 20
FAILURE_GENRE = "fiction"
FAILURE_PAIRS = (("descriptors", "dense"), ("dense", "descriptors"))
FAILURE_FILE = "failure-review.md"


def _found(rank: int | None) -> bool:
    return rank is not None and rank <= MAIN_K


def failure_sample(rows: list[dict]) -> dict[tuple[str, str], list[str]]:
    """For each pair (a, b): up to `FAILURE_QUESTIONS` fiction questions a found and b did not.

    "Found" means in the first `MAIN_K`, as in the main scores. When fewer questions
    qualify, all of them are taken. The seed `FAILURE_SEED` and the pair fix the sample.
    """
    ranks: dict[str, dict[str, int | None]] = {}
    for row in rows:
        if row["genre"] == FAILURE_GENRE:
            ranks.setdefault(row["question"], {})[row["method"]] = row["rank"]
    sample = {}
    for a, b in FAILURE_PAIRS:
        ids = sorted(q for q, by in ranks.items() if _found(by[a]) and not _found(by[b]))
        count = min(FAILURE_QUESTIONS, len(ids))
        sample[(a, b)] = sorted(random.Random(f"{FAILURE_SEED}:{a}:{b}").sample(ids, count))
    return sample


def _latest(log: list[dict], kind: str, key: tuple[str, ...]) -> dict[tuple, dict]:
    return {
        tuple(entry[k] for k in key): entry
        for entry in log
        if entry["kind"] == kind and entry["prompt_version"] == PROMPT_VERSION
    }


def write_failure_review(
    session: Session,
    run: Path,
    sets: dict[str, list[QuestionRecord]],
    chunk_log: list[dict],
    query_log: list[dict],
) -> dict[tuple[str, str], list[str]]:
    """Write the reading sheet for check 6 into a run folder.

    Args:
        session: Open session on the indexed experiment database.
        run: A run folder written by `rag evaluate`.
        sets: Each set's hand or review records, by set name.
        chunk_log: The chunk descriptor log, from `read_log`.
        query_log: The question descriptor log, from `read_log`.

    Returns:
        The sample, as `failure_sample` gives it.

    Raises:
        CorpusError: The run has no ranks.csv, the sheet exists, or a question of the
            sample is not a used question of `sets`.
    """
    out = run / FAILURE_FILE
    rows = read_ranks(run / "ranks.csv")
    if out.exists():
        raise CorpusError(f"{out} exists; a sheet is never written over")
    sample = failure_sample(rows)
    records = {
        record.id: (name, record) for name, mine in sets.items() for record in used_questions(mine)
    }
    ranks = {(row["question"], row["method"]): row["rank"] for row in rows}
    chunks = _latest(chunk_log, "chunk", ("file", "position"))
    queries = _latest(query_log, "question", ("id",))
    lines = _heading(sample)
    for (a, b), ids in sample.items():
        lines += [f"## Found by {a}, not by {b} ({len(ids)} questions)", ""]
        for number, id_ in enumerate(ids, start=1):
            if id_ not in records:
                raise CorpusError(f"{id_} is in ranks.csv but is not a used question")
            name, record = records[id_]
            chunk = source_chunk(session, record)
            asked = queries.get((id_,))
            described = chunks.get((record.file, record.position))
            lines += [
                f"### {number}. {id_} ({name}, {record.kind})",
                "",
                f"**Question:** {record.question}",
                "",
                "**Rank of the source chunk:** "
                + ", ".join(f"{m} {_rank(ranks.get((id_, m)))}" for m in METHODS),
                "",
                "**Question descriptors:** "
                + _listed(asked and logged_descriptors(asked, QUESTION_DESCRIPTORS)),
                "",
                "**Chunk descriptors:** "
                + _listed(described and logged_descriptors(described, CHUNK_DESCRIPTORS)),
                "",
                f"**Source chunk** ({record.file}, chunk {record.position}, chapter "
                f"{chunk.chapter_title or '(no title)'}):",
                "",
                *(f"> {line}" if line else ">" for line in chunk.text.splitlines()),
                "",
                "**Cause:**",
                "",
            ]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return sample


def _heading(sample: dict[tuple[str, str], list[str]]) -> list[str]:
    counts = ", ".join(f"{len(ids)} found by {a} and not by {b}" for (a, b), ids in sample.items())
    return [
        "# Failure review",
        "",
        f"Protocol section 11, check 6. {FAILURE_GENRE.capitalize()} questions only: {counts}.",
        f'"Found" means the source chunk is in the first {MAIN_K}. Up to {FAILURE_QUESTIONS}',
        f"questions are picked at random with the seed `{FAILURE_SEED}`; when fewer",
        "qualify, all of them are here.",
        "",
        "Read each question and write its cause on the empty line under Cause. Then group the",
        'causes and describe the groups, for example "the descriptor named the theme", "the',
        'descriptor made something up", or "a name-heavy question that BM25 wins".',
        "",
    ]


def _rank(rank: int | None) -> str:
    return "-" if rank is None else str(rank)


def _listed(descriptors: list[str] | None) -> str:
    return "; ".join(descriptors) if descriptors else "(none valid)"
