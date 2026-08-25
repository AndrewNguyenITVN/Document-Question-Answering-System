# V1.1/V1.2 preregistration

- Population: exact ordered IDs from `validation150_population.json`.
- Gold: `audited_evidence_pages`; raw annotations remain recorded.
- Scope: closed-document page retrieval.
- B0: pinned BGE-M3 dense-only, 512-token page-local chunks, overlap 64,
  normalized dot product, max chunk score per page.
- B1: pinned ColPali/M3DocRAG multi-vector MaxSim visual-page retrieval.
- B2: equal-weight page-level RRF, `k=60`, full-document ranks, deterministic
  tie-break by best individual rank then page index.
- Metrics: Hit, Recall, AllEvidenceRecall at 1/3/5 and MRR@5; overall and
  single-page, cross-page, text/layout, table, chart/figure.
- Primary comparison: B2 versus B1 at Hit@3. Rescue means B1 miss/B2 hit;
  regression means B1 hit/B2 miss. The same definitions apply to all-evidence.
- Complementarity: both-hit, BGE-only, ColPali-only, both-miss at k=1/3/5.
- No result may alter population, annotations, model, chunking, RRF, or metrics.
- No reader/API inference is allowed in this milestone.

