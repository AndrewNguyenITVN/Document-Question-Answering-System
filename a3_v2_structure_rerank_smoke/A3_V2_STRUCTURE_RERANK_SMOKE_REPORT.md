THIS IS AN EXPLORATORY SMOKE TEST ON A REUSED POPULATION. IT DOES NOT CREATE A NEW CONFIRMATORY CLAIM.

# A3-V2 Structure-Aware Evidence Span + Cross-Encoder Rerank Smoke Report

## Status

- STATUS = EXPLORATORY_SMOKE_ONLY
- POPULATION = REUSED / EXPOSED
- NO_NEW_SCIENTIFIC_CLAIM
- Decision: STRONG_SIGNAL_OPEN_INDEPENDENT_A3_V2_MILESTONE
- Retrieval-only; no Qwen3 generation and no external evaluator/API.

## Exact baseline and candidate

- Comparator A3_TEXT_FROZEN: frozen independent BGE-M3 top-3 text packing, maximum three chunks, 1,024 Qwen content tokens.
- Candidate A3_V2_RERANK: frozen dense top-20, deterministic native-text spans, BAAI/bge-reranker-v2-m3 revision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e, fixed 1,024-token packing.
- Frozen C3 pages are unchanged and are used only for union metrics.

## Population

- 120 answerable QA from 120 distinct documents.
- Seed 20260904; deterministic SHA-256 document-balanced sampling.
- No gold label, answer outcome, hit/miss state, or known failure was used for selection.
- Population manifest SHA-256: 54bfa3e67d9d78e02ee2568edf7b5441d1bb728dfdc289f49bf60a00818f1c71.

## Structure-aware implementation

Native page text came from the frozen PyMuPDF cache. Frozen BGE token offsets were mapped to native character windows. Blank-line blocks were classified by fixed surface rules as heading, paragraph, table-like, list, or caption. Nearby heading/caption context could be attached under the frozen distance rules; long blocks were candidate-centered clipped; failures fell back to exact frozen chunk text. Up to four blocks per candidate were created and exact overlap duplicates were merged. No semantic parser, OCR, VLM, gold evidence, or answer text was used.

## Retrieval results

| Arm | Text Hit | Text Recall | Text AllRecall | C3-union Hit | C3-union Recall | C3-union AllRecall |
|---|---:|---:|---:|---:|---:|---:|
| A3_TEXT_FROZEN | 45.83% | 37.85% | 30.83% | 84.17% | 71.89% | 60.83% |
| A3_V2_RERANK | 56.67% | 49.86% | 44.17% | 87.50% | 76.54% | 66.67% |
| Delta | +10.83 pp | +12.01 pp | +13.33 pp | +3.33 pp | +4.65 pp | +5.83 pp |

- Text EvidenceHit rescues/regressions/net: 14 / 1 / 13.
- C3-union EvidenceHit rescues/regressions/net: 4 / 0 / 4.
- Packed evidence changed for 93/120 queries.

## Packing and engineering

| Measure | A3 frozen | A3-V2 |
|---|---:|---:|
| Mean packed tokens | 687.89 | 770.68 |
| P50 packed tokens | 954.00 | 1024.00 |
| P95 packed tokens | 1024.00 | 1024.00 |

- Reranker model load: 2572.98 ms.
- Mean/P95 span build: 23.22 / 49.00 ms.
- Mean/P95 reranker scoring: 420.24 / 765.48 ms.
- Mean/P95 packing: 3.71 / 6.10 ms.
- Mean/P95 total query-side latency after model load: 447.21 / 799.20 ms.
- CUDA peak allocated/reserved: 1181.47 / 1278.00 MB.
- OOM: 0; CPU offload: False.

## Frozen diagnostics — not used for tuning

- Baseline text miss to V2 text hit: 14.
- Baseline text hit to V2 text miss: 1.
- Baseline C3-union miss to V2 union hit: 4.
- C3 hit-but-incomplete and baseline-union incomplete to V2-union complete: 6.
- Representative examples are selected deterministically by category then sample ID in retrieval_diagnostics.json. No post-result change was made.

Representative examples:

- Union rescue mmlb-0241-1b2f081b45: gold pages 12/15/17; C3 pages 3/7/9; frozen A3 text pages 5/7/8; A3-V2 text includes page 17.
- Union rescue mmlb-0336-896138e1af: gold page 9; C3 pages 3/10/16; frozen A3 text pages 2/14/24; A3-V2 text includes page 9.
- Text-only regression without union regression mmlb-0580-afb2cd3e25: gold page 1 was present in frozen A3 text but absent from A3-V2 text; C3 already contained page 1, so union Hit did not regress.

Important interpretation caveat: under the same 1,024-token budget, smaller spans broadened mean selected page coverage from 2.03 pages for frozen A3 to 4.17 pages for A3-V2 (median 2 to 4; A3-V2 P95 11 and maximum 20). Therefore the page-level retrieval gain can reflect both better cross-encoder ranking and broader fixed-token page coverage. This smoke cannot establish reader usefulness; an independent milestone must freeze this behavior prospectively and test whether the additional spans help rather than distract Qwen3.

## Provenance and lifecycle

- Preregistration was committed before scoring: f90f8d7d00c23e6cbc9928e433159189bd0c1052.
- Raw retrieval and raw lock were committed before evaluation: a90e8ae114622df51c6e2b1066502488c6b2e7f1.
- Raw SHA-256: 2ddab3e351de39f963c49aaa0ccd006aa3e24cfdc85cf899905470966b8c2b76.
- Qwen3/OpenAI/GPT/ColPali/BGE-retrieval/OCR/PDF-render calls: 0/0/0/0/0/0/0.

## Interpretation and decision

The preregistered exploratory routing heuristic produced STRONG_SIGNAL_OPEN_INDEPENDENT_A3_V2_MILESTONE. This result is limited to a reused/exposed 120-query smoke subset. It does not alter A0/A3, reopen any closed Hybrid-V2 branch, establish deployment value, or support external generalization.

No QA stage is authorized by this report. If the signal is strong, the only next step is to propose an independently preregistered, document-disjoint milestone and wait for human authorization. If weak/no-signal, this branch stops and frozen A0/A3 remain unchanged.
