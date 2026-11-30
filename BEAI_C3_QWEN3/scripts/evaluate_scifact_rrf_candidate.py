"""One-off, reproducible SciFact BM25 + BGE-M3 rank-fusion experiment.

The dense rankings are read from an existing full SciFact benchmark run.  This
keeps the experiment deterministic and prevents a second 300-query embedding
pass while testing whether hybrid retrieval is worth integrating.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "storage/benchmarks/beir-scifact/dataset/scifact"
DENSE_RUN = ROOT / "storage/benchmarks/beir-scifact/runs/20260811T034037Z-2b9066.json"
TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def load_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def build_bm25(corpus: list[dict]) -> tuple[list[str], list[int], dict[str, list[tuple[int, int]]], float]:
    ids: list[str] = []
    lengths: list[int] = []
    postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for index, document in enumerate(corpus):
        ids.append(str(document["_id"]))
        terms = tokens(f'{document.get("title", "")} {document.get("text", "")}')
        lengths.append(len(terms))
        for term, frequency in Counter(terms).items():
            postings[term].append((index, frequency))
    return ids, lengths, postings, sum(lengths) / len(lengths)


def bm25_rank(
    query: str,
    ids: list[str],
    lengths: list[int],
    postings: dict[str, list[tuple[int, int]]],
    average_length: float,
    depth: int = 100,
    k1: float = 1.2,
    b: float = 0.75,
) -> list[str]:
    scores: dict[int, float] = defaultdict(float)
    document_count = len(ids)
    for term, query_frequency in Counter(tokens(query)).items():
        term_postings = postings.get(term)
        if not term_postings:
            continue
        document_frequency = len(term_postings)
        inverse_document_frequency = math.log(
            1.0 + (document_count - document_frequency + 0.5) / (document_frequency + 0.5)
        )
        for document_index, term_frequency in term_postings:
            normalization = k1 * (1.0 - b + b * lengths[document_index] / average_length)
            scores[document_index] += (
                query_frequency
                * inverse_document_frequency
                * term_frequency
                * (k1 + 1.0)
                / (term_frequency + normalization)
            )
    ranked = sorted(scores, key=lambda item: (-scores[item], ids[item]))[:depth]
    return [ids[item] for item in ranked]


def rrf(dense: list[str], sparse: list[str], rank_constant: int = 60, dense_weight: float = 1.0) -> list[str]:
    scores: dict[str, float] = defaultdict(float)
    for rank, document_id in enumerate(dense, start=1):
        scores[document_id] += dense_weight / (rank_constant + rank)
    for rank, document_id in enumerate(sparse, start=1):
        scores[document_id] += 1.0 / (rank_constant + rank)
    return sorted(scores, key=lambda document_id: (-scores[document_id], document_id))[:100]


def metrics(rankings: dict[str, list[str]], qrels: dict[str, dict[str, int]]) -> dict[str, float]:
    ndcg_values: list[float] = []
    map_values: list[float] = []
    recall10_values: list[float] = []
    recall100_values: list[float] = []
    reciprocal_ranks: list[float] = []
    for query_id, relevant in qrels.items():
        ranking = rankings.get(query_id, [])
        ideal = sorted(relevant.values(), reverse=True)[:10]
        ideal_dcg = sum((2**grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(ideal, start=1))
        actual_dcg = sum(
            (2 ** relevant.get(document_id, 0) - 1) / math.log2(rank + 1)
            for rank, document_id in enumerate(ranking[:10], start=1)
        )
        ndcg_values.append(actual_dcg / ideal_dcg if ideal_dcg else 0.0)
        hit_count = 0
        precision_sum = 0.0
        first_relevant_rank = 0
        for rank, document_id in enumerate(ranking[:10], start=1):
            if document_id in relevant:
                hit_count += 1
                precision_sum += hit_count / rank
                if not first_relevant_rank:
                    first_relevant_rank = rank
        map_values.append(precision_sum / len(relevant))
        recall10_values.append(hit_count / len(relevant))
        recall100_values.append(len(set(ranking[:100]) & set(relevant)) / len(relevant))
        reciprocal_ranks.append(1.0 / first_relevant_rank if first_relevant_rank else 0.0)
    count = len(qrels)
    return {
        "nDCG@10": sum(ndcg_values) / count,
        "MAP@10": sum(map_values) / count,
        "Recall@10": sum(recall10_values) / count,
        "Recall@100": sum(recall100_values) / count,
        "MRR@10": sum(reciprocal_ranks) / count,
    }


def main() -> None:
    corpus = load_jsonl(DATASET / "corpus.jsonl")
    queries = {str(item["_id"]): item["text"] for item in load_jsonl(DATASET / "queries.jsonl")}
    qrels: dict[str, dict[str, int]] = defaultdict(dict)
    with (DATASET / "qrels/test.tsv").open("r", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            query_id, document_id, score = line.rstrip("\n").split("\t")
            qrels[query_id][document_id] = int(score)

    dense_payload = json.loads(DENSE_RUN.read_text(encoding="utf-8"))
    dense = {str(item["queryId"]): list(map(str, item["retrievedDocuments"])) for item in dense_payload["results"]}
    ids, lengths, postings, average_length = build_bm25(corpus)
    sparse = {query_id: bm25_rank(queries[query_id], ids, lengths, postings, average_length) for query_id in qrels}

    experiments: dict[str, dict[str, list[str]]] = {"BM25": sparse, "BGE-M3": dense}
    # k=60 is the standard, parameter-free RRF result used for the keep/drop decision.
    experiments["RRF-k60"] = {query_id: rrf(dense[query_id], sparse[query_id], 60) for query_id in qrels}
    # Diagnostics only: demonstrate sensitivity without silently selecting a test-set optimum.
    for rank_constant in (10, 20, 40, 80, 100):
        experiments[f"RRF-k{rank_constant}"] = {
            query_id: rrf(dense[query_id], sparse[query_id], rank_constant) for query_id in qrels
        }

    for label, rankings in experiments.items():
        print(label, json.dumps(metrics(rankings, qrels), sort_keys=True))


if __name__ == "__main__":
    main()
