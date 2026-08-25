# B0.1 — BGE-M3 dense text retrieval baseline

This project is a separate text-only retrieval experiment.  It reads the frozen B1
population, correction registry, ColPali retrieval and metrics as immutable inputs.
It never imports B1 Python modules and never writes inside `b1_m3docrag_test`.

Fixed protocol:

- `BAAI/bge-m3`, revision `5617a9f61b028005a4858fdac845db406aefb181`
- dense vectors only; no sparse/ColBERT/reranker/hybrid
- no query instruction (the BGE-M3 model card states none is required)
- page-local chunks: 512 tokens, 64-token overlap
- L2-normalized embeddings; exact dot-product/cosine scoring
- page score: maximum score among that page's chunks
- closed-document search; top-5 pages
- audited 37-answerable-sample B1 population only

The runtime venv is excluded from Git.  Commands are listed in the final report after
the experiment has passed.
