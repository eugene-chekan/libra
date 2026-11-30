"""The results of check 3 (protocol section 11), the checked sample, from the judgements."""

import csv
from pathlib import Path

from rag.corpus import CorpusError
from rag.evaluate import GENRES
from rag.judging import POOL_DEPTH, Judgement, to_judge
from rag.search import METHODS

CHECKED_FILE = "checked-sample.md"


def checked_rows(pool: list[dict], judgements: list[Judgement]) -> list[dict]:
    """For each method and genre: recall@POOL_DEPTH with the source chunk only, and with
    every chunk the author judged relevant too.

    Raises:
        CorpusError: A found chunk of the pool is not judged yet.
    """
    judged = {(j.question, j.book_sha256, j.position): j.relevant for j in judgements}
    missing = [
        line
        for question, chunks in to_judge(pool)
        for line in chunks
        if (question["question"], line["book_sha256"], line["position"]) not in judged
    ]
    if missing:
        raise CorpusError(f"{len(missing)} found chunks are not judged yet; run rag judge")
    genre_of = {line["question"]: line["genre"] for line in pool}
    source: dict[tuple[str, str], bool] = {}
    any_relevant: dict[tuple[str, str], bool] = {}
    for line in pool:
        key = (line["question"], line["method"])
        relevant = (
            line["is_source"] or judged[(line["question"], line["book_sha256"], line["position"])]
        )
        source[key] = source.get(key, False) or line["is_source"]
        any_relevant[key] = any_relevant.get(key, False) or relevant
    rows = []
    for method in METHODS:
        for genre in ("all", *GENRES):
            keys = [
                key for key in source if key[1] == method and genre in ("all", genre_of[key[0]])
            ]
            if not keys:
                continue
            strict = sum(source[key] for key in keys) / len(keys)
            lenient = sum(any_relevant[key] for key in keys) / len(keys)
            rows.append(
                {
                    "method": method,
                    "genre": genre,
                    "questions": len(keys),
                    f"source only recall@{POOL_DEPTH}": round(strict, 3),
                    f"judged recall@{POOL_DEPTH}": round(lenient, 3),
                    "under-count (points)": round(100 * (lenient - strict), 1),
                }
            )
    return rows


def method_order(rows: list[dict], column: str, genre: str = "all") -> list[str]:
    """The methods from the best value of `column` to the worst; a tie keeps `METHODS` order."""
    mine = [row for row in rows if row["genre"] == genre]
    return [row["method"] for row in sorted(mine, key=lambda row: -row[column])]


def write_checked(rows: list[dict], out_dir: Path) -> Path:
    """Write the results as `CHECKED_FILE` and a CSV beside it; never over earlier ones.

    Raises:
        CorpusError: The results exist already.
    """
    out = out_dir / CHECKED_FILE
    table = out.with_suffix(".csv")
    if out.exists() or table.exists():
        raise CorpusError(f"{out} exists; results are never written over")
    with table.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    strict = f"source only recall@{POOL_DEPTH}"
    lenient = f"judged recall@{POOL_DEPTH}"
    columns = list(rows[0])
    lines = [
        "# The checked sample",
        "",
        "Protocol section 11, check 3. The main scores count only the source chunk as",
        "correct. Here a method's first "
        f"{POOL_DEPTH} chunks also count when the author judged one of them",
        "relevant: it answers the question on its own. The difference is how much the",
        "main scores under-count.",
        "",
        "| " + " | ".join(columns) + " |",
        "|" + "---|" * len(columns),
        *("| " + " | ".join(str(row[c]) for c in columns) + " |" for row in rows),
        "",
        "## The order of the methods",
        "",
    ]
    for genre in ("all", *GENRES):
        before = method_order(rows, strict, genre)
        after = method_order(rows, lenient, genre)
        if not before:
            continue
        lines += [
            f"- **{genre}:** source only: {', '.join(before)}. Judged: {', '.join(after)}. "
            f"Same order: {'yes' if before == after else 'no'}.",
        ]
    lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return out
