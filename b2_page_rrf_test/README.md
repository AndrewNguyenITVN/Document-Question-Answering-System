# B2.1 — fixed page-level RRF

This project treats B0 and B1 as immutable inputs.  Because their committed artifacts
store only top-5 pages, two separate scripts regenerate complete page rankings by
encoding questions and scoring the existing frozen embeddings.  They do not render PDFs
or recompute BGE chunks/page embeddings.

Primary fusion is fixed before evaluation:

```text
RRF(page) = 1/(60 + rank_bge) + 1/(60 + rank_colpali)
```

Ranks are 1-based, missing ranks contribute zero, and ties are resolved by descending
RRF score, ascending best individual rank, then ascending zero-based page index.  Raw
retriever scores are never fused.
