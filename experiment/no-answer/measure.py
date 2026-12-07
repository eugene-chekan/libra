"""Measure the Librarian's best-passage score for questions with and without an answer.

Run from backend/, against the experiment database, which it opens read-only:

    uv run python ../experiment/no-answer/measure.py ../.run/experiment/libra.db

It writes `scores.csv` beside this file: one row for each of the 415 answerable
questions of the main run and each question in `questions.jsonl`.
"""

import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
from sqlmodel import Session, create_engine

from app.config import Settings
from rag.embeddings import embed_query, load_model
from rag.evaluate import source_chunk
from rag.questions import read_records, used_questions
from rag.review import read_reviews
from rag.search import VectorIndex, search

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
# The split is fixed before measuring: the threshold is chosen on half "a" and checked on "b".
SPLIT_SEED = 237


def main(database: Path) -> None:
    """Score every question and write `scores.csv`."""
    settings = Settings(model_cache_dir=Path("models"))
    engine = create_engine(f"sqlite:///file:{database.resolve().as_posix()}?mode=ro&uri=true")
    model = load_model(settings)
    answerable = [
        *used_questions(read_records(EXPERIMENT / "questions" / "hand.jsonl")),
        *used_questions(read_reviews(EXPERIMENT / "questions" / "review.jsonl")),
    ]
    halves = ["a", "b"] * (len(answerable) // 2 + 1)
    random.Random(SPLIT_SEED).shuffle(halves)
    unanswerable = [
        json.loads(line)
        for line in (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    rows = []
    with Session(engine) as session:
        vectors = VectorIndex.load(session, settings.embedding_model)

        def best(question: str) -> float:
            return float(np.max(vectors.matrix @ embed_query(model, question)))

        for record, half in zip(answerable, halves, strict=False):
            found = search(session, vectors, model, record.question, "bm25+dense")[:10]
            source = source_chunk(session, record).id
            rows.append(
                {
                    "id": record.id,
                    "answerable": "yes",
                    "half": half,
                    "kind": record.kind or "",
                    "genre": record.genre,
                    "best_cosine": f"{best(record.question):.4f}",
                    "source_in_top_10": "yes" if source in found else "no",
                    "question": record.question,
                }
            )
        for entry in unanswerable:
            rows.append(
                {
                    "id": entry["id"],
                    "answerable": "no",
                    "half": "",
                    "kind": entry["kind"],
                    "genre": "",
                    "best_cosine": f"{best(entry['question']):.4f}",
                    "source_in_top_10": "",
                    "question": entry["question"],
                }
            )

    with (HERE / "scores.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} questions scored")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
