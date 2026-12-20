# The checked sample

Protocol section 11, check 3. The main scores count only the source chunk as
correct. Here a method's first 5 chunks also count when the author judged one of them
relevant: it answers the question on its own. The difference is how much the
main scores under-count.

| method | genre | questions | source only recall@5 | judged recall@5 | under-count (points) |
|---|---|---|---|---|---|
| bm25 | all | 50 | 0.72 | 0.72 | 0.0 |
| bm25 | fiction | 18 | 0.833 | 0.833 | 0.0 |
| bm25 | non-fiction | 32 | 0.656 | 0.656 | 0.0 |
| dense | all | 50 | 0.56 | 0.62 | 6.0 |
| dense | fiction | 18 | 0.556 | 0.611 | 5.6 |
| dense | non-fiction | 32 | 0.562 | 0.625 | 6.2 |
| bm25+dense | all | 50 | 0.64 | 0.7 | 6.0 |
| bm25+dense | fiction | 18 | 0.611 | 0.667 | 5.6 |
| bm25+dense | non-fiction | 32 | 0.656 | 0.719 | 6.2 |
| descriptors | all | 50 | 0.28 | 0.28 | 0.0 |
| descriptors | fiction | 18 | 0.167 | 0.167 | 0.0 |
| descriptors | non-fiction | 32 | 0.344 | 0.344 | 0.0 |
| dense+descriptors | all | 50 | 0.56 | 0.56 | 0.0 |
| dense+descriptors | fiction | 18 | 0.444 | 0.444 | 0.0 |
| dense+descriptors | non-fiction | 32 | 0.625 | 0.625 | 0.0 |
| all | all | 50 | 0.7 | 0.72 | 2.0 |
| all | fiction | 18 | 0.611 | 0.611 | 0.0 |
| all | non-fiction | 32 | 0.75 | 0.781 | 3.1 |

## The order of the methods

- **all:** source only: bm25, all, bm25+dense, dense, dense+descriptors, descriptors. Judged: bm25, all, bm25+dense, dense, dense+descriptors, descriptors. Same order: yes.
- **fiction:** source only: bm25, bm25+dense, all, dense, dense+descriptors, descriptors. Judged: bm25, bm25+dense, dense, all, dense+descriptors, descriptors. Same order: no.
- **non-fiction:** source only: all, bm25, bm25+dense, dense+descriptors, dense, descriptors. Judged: all, bm25+dense, bm25, dense, dense+descriptors, descriptors. Same order: no.
