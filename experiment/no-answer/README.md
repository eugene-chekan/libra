# When the librarian says nothing matches

Issue #237. Dense search always returns its nearest passages, even for a
question no book is about. So the librarian showed three passages for
"qwzx flarb snorkel 7731". This folder measures a minimum score below which it
says "I couldn't find anything in your library about that" instead.

## The score

The score is the cosine between the question and the passage most like it,
by the embedding model (`BAAI/bge-base-en-v1.5`, with its query prefix). It
is the same number dense search ranks by. `bm25+dense` fuses ranks, not
scores, so it has no score of its own to use.

## The questions

- **Answerable:** the 415 questions of the main run (`questions/hand.jsonl`
  and the accepted ones in `questions/review.jsonl`). Each has a source
  passage in one of the 40 books.
- **Unanswerable:** the 40 in `questions.jsonl`. 10 are nonsense (`none-01`
  to `none-10`) and 30 ask about modern topics no book here covers
  (`none-11` to `none-40`). They were written before any score was seen.

## The rule, fixed before measuring

1. Split the 415 answerable questions into two halves at random (seed 237):
   207 in half a, 208 in half b.
2. On half a, take the lowest score that still keeps 95% of the questions.
3. Check that score on half b and on the 40 unanswerable questions.

Half a gives 0.5295. The setting is `librarian_min_score = 0.529` in
`backend/app/config.py`: rounded down, so that it still keeps 95% of half a.

## Results

| | Kept | Recall@10, `bm25+dense` |
|---|---|---|
| Half a (chose the score) | 197 of 207 (95.2%) | 0.845 → 0.816 |
| Half b (checks it) | 199 of 208 (95.7%) | 0.875 → 0.841 |
| All 415 | 396 (95.4%) | 0.860 → 0.829 |

"Recall@10" counts a question as found when its source passage is in the
first 10 results. After the arrow, a question the minimum refuses counts as
not found.

- Fiction keeps 194 of 208 questions. Non-fiction keeps 202 of 207.
- **Unanswerable: 37 of 40 refused.** 8 of 10 nonsense, 29 of 30 off-topic.
- Still shown: `none-07` "???" (0.6067), `none-08` "aaaaaaa" (0.5752) and
  `none-23`, about the Harry Potter books (0.5307). The issue's own question,
  `none-01`, scores 0.4079.
- The scores overlap. The lowest answerable question scores 0.4511, and the
  highest unanswerable one 0.6067. So no minimum refuses every unanswerable
  question and keeps every answerable one. This one gives up about 5% of the
  answerable questions to refuse most of the rest.

## Limits

- The score is measured for one model. A new model needs a new measurement.
- The 40 unanswerable questions were written by hand. A reader's real
  questions may be closer to the books than these are.
- Word search alone, used when the model is not loaded, has no such score.
  It shows what it finds, as before.

## Run it again

From `backend/`, against the experiment database, which it opens read-only:

```bash
uv run python ../experiment/no-answer/measure.py ../.run/experiment/libra.db
```

It writes `scores.csv`: one row for each question, with its score, its half,
and whether its source passage was in the first 10 results.
