# Dataset provenance

- Official project: https://github.com/mayubo2333/MMLongBench-Doc
- Snapshot source on this machine: the pre-existing official benchmark cache
  was copied read-only into `data/MMLongBench-Doc/`.
- Samples: 1,091
- PDFs: 135
- Rendered pages and retrieval outputs use zero-based PDF `page_idx`.
- The official `evidence_pages` annotations are retained verbatim. The intended
  default is one-based PDF numbering, but the dataset has documented mixed and
  incorrect cases; raw annotations are therefore **not** treated as internal
  indices.
- The fixed smoke-50 audit overlay is
  `audit/smoke50_page_corrections.json`. It resolves each sample without
  modifying `samples.json` and must not be generalized to the full dataset.

The original `outputs/smoke50_metrics.json` used the disproven identity
assumption and is marked `invalid/superseded`. Use
`outputs/smoke50_audited_metrics.json` for conclusions about this smoke set.

The dataset copy is independent at runtime; B1 never reads BE/BEAI/FE code,
configuration, services, APIs, or environments.
