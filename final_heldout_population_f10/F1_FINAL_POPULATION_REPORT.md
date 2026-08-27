# F1.0 Final Held-Out Population Report

## 1. Scope

F1.0 freezes the confirmatory protocol and an answerable, document-disjoint MMLongBench-Doc V1 population. It performs no retrieval or model evaluation.

## 2. Why development phase is closed

All B0/B1/B2, V1.x, V2.0, V2.1, and V2.2 development findings are frozen. The validation population cannot be used for further tuning.

## 3. V2.2 selection status

`SELECT_S3_FOR_FINAL` is preserved. S3 passed the preregistered development gate; this is not a claim that its development QA score exceeded C5.

## 4. Final protocol freeze

`FINAL_PROTOCOL_FREEZE.json` has status `FINAL_FROZEN`, commit `7b24446901aa5ee3297447c302a147ac1cfe4268`, tag `final-protocol-freeze-v1`, and SHA-256 `00615e4409ab664ab95ea6204bf80c2c37d1fa4affcf91f13b7ce9107fee5b6e`. The tag existed before population selection.

## 5. Primary/secondary final comparisons

Primary: S3 vs C5. Mandatory secondary comparisons: C3 vs C5 and C3 vs S3.

## 6. Frozen retrieval systems

F1.1 systems are BGE, C3, C5, equal-weight RRF, P1, and S3, with exact definitions in the frozen protocol.

## 7. Frozen reader

Reader64 is `Qwen/Qwen2.5-VL-3B-Instruct` revision `66285546d2b821cf421d4f5eb2576359d3770cd3`, NF4 4-bit, 512 visual tokens/page, `max_new_tokens=64`, deterministic decoding. Reader prompt SHA-256: `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`.

## 8. Frozen evaluator

Requested evaluator is `gpt-4o-2024-08-06`, temperature 0, extraction prompt SHA-256 `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`, followed by frozen MMLongBench scoring.

## 9. Frozen statistics

Paired bootstrap uses 10,000 draws and seed 20260825; document-cluster bootstrap uses seed 20260826; appropriate paired binary outcomes use exact two-sided McNemar.

## 10. Dataset snapshot

Pinned V1 revision: `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`. QA count: 1091; PDF count: 135. QA SHA-256: `764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876`. PDF aggregate SHA-256: `46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34`.

## 11. Exposure-registry methodology

The registry is the conservative union of canonical document/sample references in prior thesis artifacts. Uncertain exposure is excluded from eligibility.

## 12. Exposure-registry sources/count

It contains 33 documents and 230 samples from 313 artifact sources. Canonical registry SHA-256: `dc43a0fbb7fc53c3a46966eb22e49368c26347f6151ab921e7e2dbbd49dfe807`.

## 13. Eligible unseen document pool

After subtracting exposure, 102 documents and 613 answerable QA were eligible.

## 14. Anti-leakage rules

Selection used no `text_available`, retrieval scores/pages, model outputs, S3 branch behavior, OCR, or category-performance optimization. `text_available` remains uncomputed.

## 15. Sampling design

Documents were shuffled first, then QA within documents, followed by round-robin allocation with a hard cap of 10 QA/document. Reserve traversal order was fixed before audit.

## 16. Sampling seed

Seed: `20260829`. Selection-tooling preregistration commit: `482b339d7a1df3170fe74b93d9be393068f20958`.

## 17. Document count

The final population contains 30 unseen PDFs.

## 18. QA count

The final population contains 150 answerable QA.

## 19. QA/document distribution

Minimum 3, mean 5.00, maximum 7 QA/document.

## 20. Category distribution

Categories overlap: single-page 87; cross-page 63; text/layout 71; table 37; chart/figure 78.

## 21. Evidence-page audit protocol

All 180 primary/reserve candidates were visually checked against rendered PDF pages. Decisions are per sample, use zero-based PDF indices, preserve raw annotations, and never apply a global offset. The original dataset was not edited.

## 22. Audit outcomes

All-candidate status counts: `{"CORRECTED_MIXED_CONVENTION": 1, "CORRECTED_NON_OFFSET": 7, "CORRECTED_PRINTED_TO_PDF_INDEX": 170, "OTHER_EXCLUDED": 1, "UNCHANGED": 1}`. Every final member has an accepted audit record and valid page bounds.

## 23. Correction categories

The audit records printed-page conversions, one mixed-convention case, seven non-offset corrections, one unchanged annotation, and one excluded sample. Details and rationales are in the correction registry.

## 24. Exclusions

1 candidate was excluded: `mmlb-0245-b0aed58fe9`, whose gold answer is explicitly `Not answerable`; retaining it would violate answerable-only eligibility.

## 25. Deterministic replacements

1 replacement was made. The first valid pre-generated reserve entry, `mmlb-0006-9dac9dbae9`, replaced the excluded primary candidate without reseeding or rebalancing.

## 26. Final population

Exact sample order, document IDs, audited pages, exclusion list, and remaining reserve are frozen in `outputs/`.

## 27. Zero-overlap verification

Exposed-document overlap: 0. Prior-sample overlap: 0.

## 28. Frozen artifact hashes

- `FINAL_PROTOCOL_FREEZE.json`: `00615e4409ab664ab95ea6204bf80c2c37d1fa4affcf91f13b7ce9107fee5b6e`
- `preregistered_population_config.json`: `0aba7076f72172f876cba0fa4d42f5df6e623f150fea109d1115e2221a0013be`
- `audit/exposed_document_registry.json`: `f37ba81a05db3712657c3a91da9483933bfe79366e63222c4580519f25503d96`
- `audit/final_heldout_page_corrections.json`: `ad922db73d064171c96dab20694f4fac65a84ab41d3e8a12db09e2c16dd22dd6`
- `outputs/final_candidate_plan.json`: `e6a4052b212eb151ddac79492e969ba9e5086a4e406181c4f829f1730f0dbf6c`
- `outputs/final_heldout_population.json`: `d7e9a18b90c48be316c0783306426050db593df197b450e13fae308f73f3e099`
- `outputs/final_heldout_exclusions.json`: `67f3866e90d14411ef3c12a97c50edc7d013525eda74392f52182f2534706ff3`
- `outputs/final_heldout_reserve.json`: `d4f53261b11aef216badc683bccaac9c8601b219f8239a3115b3178281676fb8`
- `outputs/final_heldout_document_list.json`: `c65227f11dbd044dba67ed7c1a759fe3d93df708a507c4c62c8f81a9ee1fc67a`

Manifest canonical SHA-256: `20edd20f3aa10162eca0ca206ec02ad960510e4a43973a0c35278c5130016ca1`.

## 29. Reproducibility

Checkout the protocol/tooling commits, use the pinned dataset, retain the preregistered seed/config, and run the standard-library CPU test suite. The final verification passed 59/59 tests and `python -m pip check` reported no broken requirements. No API or GPU is needed for F1.0 verification.

## 30. Problems/deviations

The selector's answerable-only declaration lacked an explicit literal-answer rejection. Audit caught one `Not answerable` candidate before freeze; fail-closed exclusion and the preregistered reserve repaired it. No membership optimization or retrieval/model information was used. PyMuPDF emitted non-fatal colorspace warnings while rendering some audit views; all audit packages were produced.

## 31. Limitations

Manual page audit is auditable but not independent double annotation. Categories overlap and were not balanced. Exposure reconstruction is conservative and may exclude additional clean documents. F1.0 makes no quality claim about retrieval or QA.

## 32. F1.1 preregistered plan

Run frozen BGE/C3/C5/equal-RRF/P1/S3 retrieval on this population. Primary comparison is S3 vs C5, with frozen retrieval metrics and significance tests.

## 33. F1.2 preregistered plan

Run frozen Reader64 for C3/C5/S3 only after F1.1 artifacts are locked. Use retrieval-policy order and the frozen evaluator/scoring protocol.

## 34. F1.3 preregistered plan

Only after main results are locked, run Oracle64, error decomposition, retrieval-conditioned QA, paired/document-cluster bootstrap, and McNemar analyses.

## 35. Final decision

`FINAL_HELDOUT_POPULATION_FROZEN`

## 36. STOP confirmation

NO final retrieval, Reader64, GPT-4o, Oracle, OCR, agent, or S3 execution occurred before the final population freeze. F1.0 stops here; F1.1 was not started.
