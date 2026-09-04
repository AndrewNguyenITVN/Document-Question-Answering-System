# TEST Run Authorization Lock

STATUS = AUTHORIZED_BY_PREREGISTRATION_AFTER_DEV_FREEZE

The independent population audit passed, DEV raw retrieval was locked and
committed before evidence evaluation, DEV diagnostics completed, and the exact
D3 design remains unchanged. TEST retrieval is therefore authorized under the
pre-registered protocol.

Authorized sequence:

1. Render and offline-index only the 64 sealed TEST documents.
2. Run frozen BGE-M3 and frozen ColPali C3 for exactly 320 TEST questions.
3. Produce only `D0_A3_FROZEN` and `D3_SPAN_CE` retrieval outputs without gold.
4. Hash and commit every TEST raw retrieval output and lock.
5. Only then load evidence pages and evaluate the fixed retrieval gate.

Forbidden before a retrieval PASS: Qwen generation, answer scoring, external
evaluation, gold-based inspection/filtering, parameter changes, selection of D2
instead of the preregistered D3, or any TEST rerun prompted by quality results.

The one failed BGE import and the CRLF verification correction are recorded in
`DEV_TECHNICAL_INCIDENTS.md`; neither produced model results or exposed metrics
before correction. They do not alter this authorization.
