# DEV Technical Incidents

## 2026-09-04 — environment selection

The first BGE index invocation used the BEAI virtual environment, which does
not contain `FlagEmbedding`. It stopped at import time before loading a model,
encoding a document/query, or writing a BGE cache. The identical frozen runner
and configuration were then invoked with the historical B0 virtual environment.

## 2026-09-04 — Git newline verification

The first DEV evaluator invocation stopped before loading the source gold
because its byte-for-byte comparison treated Git's LF blob and the clean CRLF
Windows working-tree copy of the JSON lock as different. The check was changed
to require that the path is tracked and that `git diff --exit-code HEAD` reports
no drift. Scientific hashes still use the exact working-tree bytes. No raw
retrieval output, model configuration, selection, or metric was changed, and no
DEV metric had been exposed before this correction.

Both incidents are technical pre-evaluation corrections and are not scientific
retries or protocol violations.

## 2026-09-04 — QA frozen-input join

The first A0 invocation loaded Qwen but stopped before its first generation
call because C3 image paths and hashes reside in the committed ColPali raw file,
not the committed packed-retrieval raw file. The QA runner was corrected to
join those two frozen inputs in their committed order and to require matching
sample IDs and C3 page lists. No Qwen output was produced, and no scientific
input, prompt, model setting, or outcome was changed.
