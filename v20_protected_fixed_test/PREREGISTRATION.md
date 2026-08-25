# V2.0 preregistration

Status at this commit: algorithm, tests, metrics, statistical tests, and
decision rule are frozen before any V2.0 gold-based result is computed.

## Method

- Inputs: frozen full ColPali and BGE rankings from V1.1/V1.2.
- Canonical page key: `(doc_id, zero-based page_idx)`.
- Protect ColPali ranks 1-3 without reordering.
- Fill slots 4-5 with the first BGE-ranked pages not already selected.
- If the document has fewer than five pages or unique BGE pages are exhausted,
  fill from unused ColPali pages in original order.
- Append all remaining ColPali pages in original order to create one complete,
  duplicate-free closed-document ranking.
- No score fusion, calibration, query routing, category oracle, threshold,
  adaptive component, OCR, reader, API, model loading, or GPU use.

## Comparisons and metrics

- Diagnostic: B1-C3.
- Fair baseline: B1-C5.
- Method: P1-C3B2.
- Primary metric: cross-page AllEvidenceRecall@5, P1 versus B1-C5.
- Secondary: Hit/Recall/AllEvidenceRecall at 1/3/5 and MRR@5 overall,
  single/cross-page, text/layout, table, and chart/figure.
- Required paired analyses: rescue/regression, 10,000-draw paired bootstrap,
  and exact two-sided McNemar. Recall@5 uses paired bootstrap. A document-cluster
  bootstrap is descriptive robustness analysis.
- Seeds and all hashes are frozen in `preregistered_config.json`.

## Decision rule

`PROTECTED_FIXED_IMPROVES` iff cross-page AllEvidenceRecall@5 increases,
primary rescues exceed regressions, rescues occur in at least two documents,
and overall Hit@5 has no statistically supported degradation.

Statistically supported Hit@5 degradation means either its paired-bootstrap
95% CI is entirely below zero, or exact McNemar p < 0.05 with more regressions
than rescues.

`PROTECTED_FIXED_HURTS` iff cross-page AllEvidenceRecall@5 decreases with more
regressions than rescues, or overall Hit@5 has statistically supported
degradation. Otherwise the decision is `PROTECTED_FIXED_NO_CLEAR_GAIN`.

This rule will not be changed after results.

