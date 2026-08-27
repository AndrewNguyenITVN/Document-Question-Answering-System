# F1.0 final held-out population

This milestone freezes the final scientific protocol, constructs a conservative registry of every exposed document, selects a document-disjoint answerable population without retrieval or `text_available`, visually audits evidence pages, and freezes the resulting population before F1.1.

F1.0 must not import or execute ColPali, BGE, RRF, P1, S3, Qwen, GPT-4o, OCR, reranking, or agents. `paper/` is unrelated and remains untouched.

The final protocol is `FINAL_PROTOCOL_FREEZE.json`. Population tooling and artifacts are added only after the protocol-freeze commit/tag.

Finalization and verification are CPU-only:

```powershell
python final_heldout_population_f10/src/finalize_f10.py
python -m unittest discover -s final_heldout_population_f10/tests -v
python -m pip check
```

F1.0 stops after the population is frozen. It does not start F1.1.
