# V1.0 Document-disjoint validation population

## 1. Scope

This milestone freezes an audited MMLongBench-Doc V1 population only. It ran no retrieval, OCR, reader, API, reranker, or agent.

## 2. Motivation

The pilot exposed mixed evidence-page conventions. A larger document-disjoint set therefore had to be selected and audited before further retrieval experiments.

## 3. Frozen previous milestones

B0 `c282026` / `b0-bge-m3-smoke-v1`; B1 `7878642` / `b1-m3docrag-smoke-v1`; B2 `8c02157` / `b2-equal-rrf-negative-v1`; B3.0 `bf120b0` / `b3-evidence-aware-oracle-negative-v1`; B3.1 `139a3a1` / `b31-reader64-baseline-v1`.

## 4. Dataset snapshot

MMLongBench-Doc V1 revision `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`, 1,091 QA and 135 PDFs. QA SHA-256: `764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876`.

## 5. Pilot exclusion

All three pilot PDFs were excluded. Document overlap=0; sample overlap=0.

## 6. Sampling procedure

Seed 20260825; document-first seeded shuffle; metadata-only diversity selection; cap 10 QA/PDF. Initial 150 candidates plus deterministic reserves were selected before any retrieval.

## 7. Stratification/coverage

Cross-page 69; table 35; chart/figure 93; plain-text 54; layout 27.

## 8. Evidence-page audit procedure

Each selected QA was checked against rendered source pages using zero-based PDF indices. Candidate context included raw−1/raw/raw+1; wider source checks were used when necessary. No global offset and no retrieval/model score was used.

## 9. Correction registry design

The versioned overlay preserves raw annotations and records explicit audited pages, status, reason, note, page count, and correction type. The source dataset remains untouched.

## 10. Audit statistics

Reviewed 162: unchanged 12, corrected 138, ambiguous 2, invalid/missing 10. Eleven reliable reserve samples replaced excluded primary candidates.

## 11. Final population statistics

Exactly 150 QA across 29 PDFs; average 5.17 QA/PDF, range 2–6. Average audited gold pages/question 1.86; maximum 9.

## 12. Document diversity

Thirty documents are represented and the 10-QA/PDF cap was not relaxed.

## 13. Category distribution

Categories overlap. Counts and rates are in `outputs/validation150_statistics.json`.

## 14. Page-count distribution

Unique-document pages: mean 53.41, median 37, min 16, max 196.

## 15. Disjoint verification

All assertions in `outputs/validation150_disjoint_verification.json` pass.

## 16. Reproducibility

Run `python -m validation_population.cli select`, `prepare-audit`, then `freeze`; run `python -m unittest discover -s validation_population_test/tests -v` from the workspace root.

## 17. Problems/deviations

Two image-only slide questions were ambiguous; six annotations referenced content unrelated to the supplied PDF; four guidebook questions referenced pages outside a truncated 40-page PDF (three primary, one reserve). All were excluded fail-closed. No category target or QA/PDF cap was relaxed.

## 18. Limitations

Audit rates describe this selected V1 population, not the whole benchmark. Visual inspection cannot repair missing source documents.

## 19. Final acceptance

All acceptance assertions pass. Decision: **VALIDATION_POPULATION_FROZEN**.

## 20. Next recommended experiment

Run frozen B0/B1/B2 retrieval only on these 150 IDs, using the audited pages for metrics and reader64 only after retrieval results are persisted.

## 21. STOP confirmation

Stopped before ColPali, BGE-M3, RRF, Qwen, GPT-4o, controllers, or agents.
