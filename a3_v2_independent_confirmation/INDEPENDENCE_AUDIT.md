# Independence Audit

Status: **PASS_GENUINELY_INDEPENDENT**

SciEGQA candidate: 1623 QA / 80 documents. Eligible after audit: 1623 QA / 80 documents.

Historical comparison covered 1091 MMLongBench-Doc V1 questions/135 PDFs and 1005 exposed QASPER questions/281 PDFs.

- Exact PDF SHA-256 overlaps: 0.
- Stable arXiv/DOI overlaps: 0.
- Exact normalized-title overlaps: 0.
- Exact normalized full-text overlaps: 0.
- Conservative title/bottom-k-shingle near-duplicate flags: 0.
- Exact normalized-question overlaps: 0.
- Unresolved identity cases: 0.
- Document exclusions: 0.

The earlier locked SciEGQA acquisition audit at `2e007c89660bdda3b3aeff0331650fcc91067c9c` independently found no overlap with MMLongBench V1 and recorded zero scientific generation/evaluator calls and zero quality metrics. This audit extends the registry to the exposed local QASPER corpus.

The practical near-duplicate diagnostic flags normalized-title token Jaccard >=0.90 or bottom-k five-token-shingle sketch Jaccard >=0.80. It is intentionally conservative and is supplementary to exact hashes, stable IDs, titles, and exact normalized text. No semantic model or outcome-tuned threshold is used.
