# B0.1 — BGE-M3 dense text retrieval baseline

## 1. Scope

B0.1 tests one question only: **does dense text retrieval provide evidence that is
complementary to frozen visual retrieval?**  The pipeline is PDF page text → page-local
chunks → BGE-M3 dense vectors → exact closed-document chunk scoring → MAX page
aggregation → top-5 pages.  No reader, GPT-4o, sparse retrieval, reranker, hybrid,
query rewriting, OCR, or agent was run.

## 2. B1 frozen reference

- B1 freeze commit: `7878642`
- Tag: `b1-m3docrag-smoke-v1`
- B0 branch: `b0-bge-m3`
- B0 experiment implementation commit: `76777e7c20f0deca5ef17445ad7690519c76602d`
- `git diff b1-m3docrag-smoke-v1 -- b1_m3docrag_test`: empty
- M3DocRAG upstream checkout: clean

The frozen machine-readable B1 retrieval artifact is recomputed through the same metric
code before comparison.  Any population, document or audited-page mismatch fails closed.

## 3. Dataset and audited population

The population is exactly the same 37 audited answerable samples used by B1, covering
three PDFs.  The correction registry remains an overlay; the MMLongBench source is not
edited.  Registry SHA-256:
`9071ee2efe2fa4ebae2893e8a5071743def4e8fb1d80c1cbf16bb4ed2a2b2b30`.

## 4. Text extraction method

PyMuPDF 1.25.3 extracts each PDF page with `Page.get_text("text", sort=True)`.
Every row retains `doc_id`, zero-based `page_idx`, and text.  Across 112 pages, no page
had empty extracted text.  The cache records PDF/content hashes, extractor version and
the complete page-index list.  OCR and image captions are intentionally absent.

## 5. Chunking configuration

- Fixed size: 512 actual model-input tokens, including special tokens
- Fixed overlap: 64 source tokens
- Chunks never cross page boundaries
- Stable ID: `<doc_id>:p####:c####`
- Total: 230 chunks (21 + 36 + 173)

SentencePiece decode/re-encode can expand token count.  The chunker therefore shrinks
the end boundary until the actual encoded input is at most 512 and starts the next
chunk at `actual_end - 64`, preserving the fixed overlap.

## 6. BGE-M3 model and revision

- Model: `BAAI/bge-m3`
- Hugging Face revision: `5617a9f61b028005a4858fdac845db406aefb181`
- FlagEmbedding: 1.4.2
- Transformers: 4.57.6
- Output: dense vectors only, 1024 dimensions
- Inference dtype: FP16 on CUDA; saved vectors: CPU float32
- Query instruction: none

The official BGE-M3 model card explicitly states that BGE-M3 does not require adding
instructions to queries and demonstrates dense scoring by dot product.

## 7. Dense retrieval implementation

Question and chunk vectors use the same `BGEM3FlagModel.encode` configuration with
`return_dense=True`, sparse disabled and ColBERT vectors disabled.  Vector norms are
asserted near one.  Exact dot product over all chunks of the sample's known `doc_id`
is therefore cosine-equivalent.  No global corpus search or approximate index is used.

Stage A writes `embeddings.pt`, `chunks.jsonl` and `metadata.json`, then exits.  Stage B
starts a new process, reloads CPU embeddings, validates the alignment hash, loads BGE-M3
for questions, and retrieves.  This satisfies the process-boundary requirement.

## 8. Chunk-to-page aggregation

The fixed rule is:

```text
page_score = MAX(score of every chunk belonging to the page)
```

All document chunks are scored before aggregation.  Ranking is by descending page score,
with `page_idx` as deterministic tie-breaker.  Each output page records its winning
chunk, score, text and chunk count.

## 9. B0 retrieval metrics

| Metric | B0 BGE-M3 |
|---|---:|
| Hit@1 | 27.03% |
| Hit@3 | 48.65% |
| Hit@5 | 54.05% |
| Recall@1 | 20.27% |
| Recall@3 | 42.97% |
| Recall@5 | 48.92% |
| AllEvidenceRecall@1 | 13.51% |
| AllEvidenceRecall@3 | 37.84% |
| AllEvidenceRecall@5 | 43.24% |
| MRR | 38.15% |

## 10. Controlled B0 vs B1

| Metric | B0 BGE-M3 | B1 ColPali | Delta B0−B1 |
|---|---:|---:|---:|
| Hit@1 | 27.03% | 51.35% | −24.32 pp |
| Hit@3 | 48.65% | 64.86% | −16.22 pp |
| Hit@5 | 54.05% | 70.27% | −16.22 pp |
| Recall@1 | 20.27% | 43.92% | −23.65 pp |
| Recall@3 | 42.97% | 57.16% | −14.19 pp |
| Recall@5 | 48.92% | 62.30% | −13.38 pp |
| AllEvidenceRecall@3 | 37.84% | 51.35% | −13.51 pp |
| AllEvidenceRecall@5 | 43.24% | 54.05% | −10.81 pp |
| MRR | 38.15% | 59.32% | −21.17 pp |

ColPali is clearly stronger overall.  This does not eliminate BGE-M3's value because
the two systems fail on different samples.

## 11. Category breakdown

Groups overlap where dataset metadata contains multiple evidence types.

| Category | N | BGE Hit@3 | ColPali Hit@3 | BGE Recall@3 | ColPali Recall@3 | BGE AllEvidence@3 | ColPali AllEvidence@3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single-page | 26 | 46.15% | 65.38% | 46.15% | 65.38% | 46.15% | 65.38% |
| Cross-page | 11 | 54.55% | 63.64% | 35.45% | 37.73% | 18.18% | 18.18% |
| Text/layout | 12 | 66.67% | 83.33% | 57.50% | 78.33% | 50.00% | 75.00% |
| Table | 19 | **52.63%** | 47.37% | **47.37%** | 39.47% | **42.11%** | 31.58% |
| Chart/figure | 5 | 0.00% | **80.00%** | 0.00% | **65.00%** | 0.00% | **60.00%** |

BGE-M3's useful complement is concentrated in tables; ColPali's decisive advantage is
visual evidence.  ColPali also remains stronger on the mixed text/layout subset.

## 12. Hit@3 complementarity

| Partition | Count | Rate |
|---|---:|---:|
| Both hit | 15 | 40.54% |
| BGE only | 3 | 8.11% |
| ColPali only | 9 | 24.32% |
| Both miss | 10 | 27.03% |

Category-specific exclusive hits:

- Table: 2 BGE-only, 1 ColPali-only.
- Text/layout: 1 BGE-only, 3 ColPali-only.
- Chart/figure: 0 BGE-only, 4 ColPali-only.
- Cross-page: 0 BGE-only, 1 ColPali-only.

## 13. All-evidence analysis

At top-3, both systems retrieve all audited pages for 10 samples.  BGE alone does so
for 4, ColPali alone for 9, and neither for 14.  Overall AllEvidenceRecall@3 is 37.84%
for BGE and 51.35% for ColPali.  Cross-page AllEvidenceRecall@3 is tied at 18.18%, which
shows that any-hit alone would overstate cross-page readiness.

## 14. Qualitative examples

The selection is deterministic: first two frozen-order samples from each available
Hit@3 partition.  Full winning chunk texts are in `outputs/b0_qualitative_examples.json`.

| Group | Sample | Evidence | Gold | BGE top-5 | ColPali top-5 | Short interpretation |
|---|---|---|---|---|---|---|
| BGE only | `mmlb-0393-936e774ee4` | Layout | 4 | 2,5,4,16,9 | 15,0,12,13,16 | Text/layout terms recover page 4 at rank 3. |
| BGE only | `mmlb-1086-22f6928079` | Table | 38 | 35,38,21,74,29 | 35,21,31,43,0 | Financial terminology recovers page 38. |
| ColPali only | `mmlb-0389-1d895469ee` | Figure | 0 | 9,7,4,6,1 | 0,9,1,7,2 | Cover-image counting has no useful text signal. |
| ColPali only | `mmlb-0391-1bddf2ff88` | Chart | 11 | 2,16,10,4,15 | 11,2,4,12,7 | ColPali finds the diagram page directly. |
| Both miss | `mmlb-0390-462168a678` | Figure | 3 | 4,5,16,2,7 | 0,13,2,9,7 | Both miss a visual counting page at top-3. |
| Both miss | `mmlb-1079-012229f15f` | Table, cross-page | 38,39 | 21,25,35,38,43 | 0,25,35,38,26 | Both fail to retrieve all required pages. |
| Both hit | `mmlb-0399-419f43c8da` | Text, cross-page | 6,8 | 6,10,11,8,5 | 8,6,10,15,11 | Both recover relevant staff-list pages. |
| Both hit | `mmlb-0386-5af4bc90fc` | Layout | 4 | 5,4,15,3,11 | 4,5,9,3,15 | Both retrieve the objective page. |

These examples explain the measured partitions; they were not used to tune retrieval.

## 15. Resource usage

| Phase | Time/latency | CUDA allocated peak | CUDA reserved peak |
|---|---:|---:|---:|
| Offline embedding (230 chunks) | 3.98 s embedding; 5.65 s total | 1116.17 MB | 1138.00 MB |
| Query + exact retrieval | 32.27 ms average; 402.48 ms max | 1094.84 MB | 1112.00 MB |

Throughput is 57.86 chunks/s.  Average query encoding alone is 32.08 ms.  Both phases
ran on an NVIDIA RTX 3060 and stayed far below 12 GB VRAM.

## 16. Reproducibility

- Python 3.10.8; Windows 10 build 26200
- Torch 2.6.0+cu126; CUDA runtime 12.6; driver 560.94
- FlagEmbedding 1.4.2; Transformers 4.57.6; Sentence Transformers 5.7.0
- PyMuPDF 1.25.3
- Model revision, artifact hashes, population IDs, registry hash and telemetry are in
  `outputs/b0_experiment_manifest.json`.

Commands from the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m b0_bge.cli validate
.\.venv\Scripts\python.exe -m b0_bge.cli index --force
.\.venv\Scripts\python.exe -m b0_bge.cli retrieve
.\.venv\Scripts\python.exe -m b0_bge.cli evaluate
.\.venv\Scripts\python.exe -m b0_bge.cli compare
.\.venv\Scripts\python.exe -m b0_bge.cli manifest
.\.venv\Scripts\python.exe scripts\verify_acceptance.py
```

## 17. Problems and deviations

1. FlagEmbedding 1.4.2 passes `dtype` to Transformers; the B1 environment's
   Transformers 4.49.0 rejects it.  B0 therefore uses a genuinely separate venv with
   Transformers 4.57.6.  `pip check` passes.
2. The first Stage-A attempt failed before metrics because SentencePiece round-trip
   expanded one chunk to 513 tokens.  The boundary logic was corrected, regression-tested,
   committed as `072935a`, and Stage A was rerun with `--force`; final telemetry contains
   no reused partial cache.
3. Text extraction intentionally has no OCR.  Results therefore measure extractable PDF
   text, not the best possible text representation.
4. The smoke set has only 37 samples from three PDFs.  Category findings are diagnostic,
   especially chart/figure with N=5, and are not full-benchmark estimates.

## 18. Final decision

**`BGE_AND_COLPALI_COMPLEMENTARY`**

ColPali dominates overall and is indispensable for figures/charts, but BGE-M3 supplies
three exclusive Hit@3 successes, four exclusive all-evidence@3 successes, and improves
the table subset.  That is enough evidence to justify a controlled B2 page-level fusion
experiment.  It is not evidence that BGE should replace ColPali.

Exact next recommendation: freeze these B0 artifacts and implement one B2 experiment
using rank-based page fusion (fixed RRF configuration) over BGE and ColPali rankings on
the same 37 samples.  Evaluate retrieval first; only run a reader if B2 retrieval improves.

## 19. Acceptance and STOP confirmation

`outputs/b0_acceptance_verification.json` reports **20/20 PASS**.  Unit tests: 11/11
PASS.  `pip check`: PASS.  Required outputs are present.

STOP confirmed: B2/RRF, Qwen, GPT-4o, agent/adaptive retrieval and full-benchmark runs
were not implemented or executed.
