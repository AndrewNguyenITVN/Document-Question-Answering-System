# D1 Deployment Decision and Protocol Freeze

## Status

D1 freezes the production policy before any BFULL result is observed. It is a deployment decision and does not rewrite the scientific hierarchy of the locked F1.x/PC4 experiments.

## Frozen provenance

- F1.3 tag: `f13-oracle-decomposition-v1` at `1543ba8a00c90e3791f55cc31f9627ec5a03ae1c`.
- F1.3 lock SHA-256: `616043131b21425b34c63c240de94476c5898d28765dd15f0ca27282ee0947b7`.
- PC4 tag: `pc4-top4-paper-comparability-v1` at `20b61fdd76724774074c62c3217019be503d6982`.
- PC4 lock SHA-256: `023ae42b71fb1152a3ac7af48cd3b843b227c289fd7942fcce802a82dc1e3ee4`.

## Decision basis

| System | Pages | ACC | F1 | Mean reader latency |
|---|---:|---:|---:|---:|
| C3 | 3 | 23.80% | 28.12% | 5.10 s |
| C4 | 4 | 22.79% | 26.61% | 8.67 s |
| C5 | 5 | 21.46% | 24.95% | 37.52 s |
| S3 | 5 | 22.65% | 25.84% | 37.68 s |

C3 has the strongest observed final150 quality-cost trade-off. C4 improves retrieval coverage without improving downstream QA. C5/S3 cost substantially more and do not exceed C3 QA.

## Frozen deployment policy

- Default/FAST: C3, ColPali top-3 in exact retrieval-rank order.
- Optional evidence-expanded/BALANCED: C4, manually selected only.
- Research-only: C5, S3, BGE, equal RRF, P1 and P2.
- No router, classifier, agent, automatic fallback or adaptive C3-to-C4 expansion.

The exact retriever, reader, cache and answer/citation contracts are stored in the JSON artifacts. Page citations mean retrieved evidence pages supplied to Reader64, not sentence-level attribution. GPT-4o is benchmark-only and cannot be called by the production answer path.

## BFULL constraint

BFULL evaluates only the already-frozen C3 policy. It cannot change top-k, model, prompt, resolution, deployment policy, or any locked scientific conclusion.
