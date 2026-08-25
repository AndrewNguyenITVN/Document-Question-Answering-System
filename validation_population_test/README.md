# Validation Population V1.0

This isolated project constructs a document-disjoint, answerable-only,
audited 150-QA MMLongBench-Doc V1 validation population. It never imports or
runs retrieval, reader, OCR, reranking, controller, agent, or OpenAI code.

The dataset is read from the frozen B1 snapshot. Source files are never edited.

Reproduce from the workspace root with the existing B1 environment:

```powershell
b1_m3docrag_test\.venv\Scripts\python.exe -m pip install --no-build-isolation -e validation_population_test
b1_m3docrag_test\.venv\Scripts\python.exe -m validation_population.cli select
b1_m3docrag_test\.venv\Scripts\python.exe -m validation_population.cli prepare-audit
# Review the rendered audit views and record explicit decisions.
b1_m3docrag_test\.venv\Scripts\python.exe -m validation_population.cli freeze
b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s validation_population_test\tests -v
b1_m3docrag_test\.venv\Scripts\python.exe -m pip check
```

The freeze command fails closed on missing manual decisions, invalid page
indices, dataset hash drift, pilot overlap, or fewer than 150 reliable QA.
