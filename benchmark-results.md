```
cursor-memory benchmark
============================================================

System: arm64, Python 3.13.7, SQLite 3.50.4

Response Time (FTS5 search, 100 queries per scale)

  Scale             Avg      P50      P95      P99
  1K              0.13ms    0.12ms    0.23ms    0.25ms
  10K             0.62ms    0.38ms    1.74ms    1.77ms
  100K            5.08ms    2.56ms   17.25ms   18.17ms

Insert Time

  Scale          Avg/insert      Total    DB Size
  1K                  0.02ms      0.02s      0.0 MB
  10K                 0.02ms      0.20s      0.0 MB
  100K                0.02ms      2.07s     21.3 MB

Search Accuracy (20 known memories, 20 queries)

  Query Type              Matched    Total   Accuracy
  Exact                         8        8       100%
  Partial                       6        6       100%
  Paraphrased                   0        4         0%
  Unrelated (correct 0)          2        2       100%

Notes:
  - Paraphrased queries (no keyword overlap) are the expected weakness
    of FTS5 vs semantic search. Cursor's agent compensates by formulating
    queries with good keyword coverage from conversation context.
  - 'Unrelated (correct 0)' means the query correctly returned no results
    from the known test set.
```
