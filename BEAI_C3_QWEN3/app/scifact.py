from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
import uuid
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import log2
from pathlib import Path
from time import perf_counter
from typing import Any

import requests

from app.mmlongbench import BenchmarkCancelled, MMLongBenchManager, elapsed_ms, now_iso
from app.schemas import ChunkMetadata


SCIFACT_URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip"
SCIFACT_USER = "benchmark:beir-scifact"
SCIFACT_TOKEN_RE = re.compile(r"[a-z0-9]+")
SCIFACT_RRF_K = 60


class SciFactBenchmarkManager(MMLongBenchManager):
    """BEIR SciFact open-corpus retrieval evaluation over a dedicated collection."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(
            *args,
            **kwargs,
            benchmark_id="scifact",
            benchmark_name="BEIR SciFact (test)",
            benchmark_user=SCIFACT_USER,
            storage_name="beir-scifact",
            dataset_repo="beir/scifact",
            dataset_license="Dataset-specific research terms; BEIR redistribution",
            primary_metric="BEIR nDCG@10",
        )

    def status(self) -> dict[str, Any]:
        dataset = self._dataset_info()
        manifest = self._read_json(self.manifest_path, {})
        with self._lock:
            active = dict(self._active) if self._active else None
        return {
            "benchmarkId": self.benchmark_id,
            "benchmark": self.benchmark_name,
            "datasetRepo": self.dataset_repo,
            "datasetUrl": SCIFACT_URL,
            "datasetLicense": self.dataset_license,
            "primaryMetric": self.primary_metric,
            "datasetDirectory": str(self.dataset_dir),
            "methodology": "Official BEIR corpus/queries/qrels; open-corpus BGE-M3 dense or BM25 + BGE-M3 RRF; no LLM",
            "indexRequired": True,
            "runtime": {
                "embeddingModel": self.settings.embedding_model,
                "rerankerModel": self.settings.reranker_model,
                "ragRerankerEnabled": self.settings.reranker_enabled,
                "llmProvider": None,
                "llmModel": None,
                "thinkingEnabled": False,
            },
            "dataset": dataset,
            "index": {
                "indexedDocuments": int(manifest.get("indexedDocuments") or 0),
                "failedDocuments": int(manifest.get("failedDocuments") or 0),
                "manifestDocuments": int(manifest.get("indexedDocuments") or 0),
                "vectors": self._safe_vector_count(),
                "collection": self.store.collection_name,
            },
            "activeJob": active,
            "runs": self.list_runs(),
        }

    def _safe_vector_count(self) -> int:
        try:
            return self.store.count_user(self.benchmark_user)
        except Exception:
            return 0

    def _dataset_info(self) -> dict[str, Any]:
        try:
            corpus_path, queries_path, qrels_path = self._dataset_paths()
        except FileNotFoundError as exc:
            return {
                "ready": False,
                "documents": 0,
                "expectedDocuments": 0,
                "questions": 0,
                "message": str(exc),
            }
        corpus_count = count_jsonl(corpus_path)
        query_count = len(load_qrels(qrels_path))
        meta = self._read_json(self.dataset_meta_path, {})
        return {
            "ready": corpus_count > 0 and query_count > 0,
            "documents": corpus_count,
            "expectedDocuments": corpus_count,
            "questions": query_count,
            "answerableQuestions": query_count,
            "unanswerableQuestions": 0,
            "corpusPath": str(corpus_path),
            "queriesPath": str(queries_path),
            "qrelsPath": str(qrels_path),
            "revision": meta.get("sha256"),
            "downloadedAt": meta.get("downloadedAt"),
        }

    def _download(self, force: bool) -> None:
        info = self._dataset_info()
        if info.get("ready") and not force:
            self._progress("downloaded", 1, 1, "SciFact dataset is already ready")
            return
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        archive = self.root / "scifact.zip"
        temporary = archive.with_suffix(".zip.tmp")
        self._progress("downloading", 0, 100, "Downloading official BEIR SciFact archive")
        response = requests.get(SCIFACT_URL, stream=True, timeout=120)
        try:
            self._register_http_response(response)
            response.raise_for_status()
            total = int(response.headers.get("content-length") or 0)
            downloaded = 0
            with temporary.open("wb") as handle:
                for block in response.iter_content(1024 * 1024):
                    self._raise_if_cancelled()
                    if not block:
                        continue
                    handle.write(block)
                    downloaded += len(block)
                    progress = min(80, int(downloaded / total * 80)) if total else 0
                    self._progress("downloading", progress, 100, f"Downloaded {downloaded / 1_048_576:.1f} MB")
        finally:
            self._clear_http_response()
            response.close()
        temporary.replace(archive)
        with zipfile.ZipFile(archive) as bundle:
            bad_file = bundle.testzip()
            if bad_file:
                raise RuntimeError(f"SciFact archive CRC failed at {bad_file}")
            safe_extract_zip(bundle, self.dataset_dir)
        corpus_path, queries_path, qrels_path = self._dataset_paths()
        digest = sha256_file(archive)
        self._write_json(self.dataset_meta_path, {
            "source": SCIFACT_URL,
            "sha256": digest,
            "corpusDocuments": count_jsonl(corpus_path),
            "testQueries": len(load_qrels(qrels_path)),
            "downloadedAt": now_iso(),
        })
        self._progress("downloaded", 100, 100, "SciFact corpus, queries and test qrels are ready")

    def _dataset_paths(self) -> tuple[Path, Path, Path]:
        corpus = next(iter(self.dataset_dir.rglob("corpus.jsonl")), None)
        if corpus is None:
            raise FileNotFoundError("SciFact corpus.jsonl has not been downloaded")
        base = corpus.parent
        queries = base / "queries.jsonl"
        qrels = base / "qrels" / "test.tsv"
        if not queries.exists() or not qrels.exists():
            raise FileNotFoundError("SciFact queries.jsonl or qrels/test.tsv is missing")
        return corpus, queries, qrels

    def _index(self, options: dict[str, Any]) -> None:
        corpus_path, _queries_path, _qrels_path = self._dataset_paths()
        force = bool(options.get("force", False))
        limit = max(0, int(options.get("maxDocuments") or 0))
        corpus = load_jsonl(corpus_path)
        if limit:
            corpus = corpus[:limit]
        previous = self._read_json(self.manifest_path, {})
        indexed_ids = set() if force else set(previous.get("corpusIds") or [])
        if force:
            self.store.delete_user(self.benchmark_user)
        pending = [row for row in corpus if str(row.get("_id")) not in indexed_ids]
        batch_size = max(8, min(int(getattr(self.embeddings, "batch_size", 32)), 64))
        indexed_count = len(indexed_ids)
        with self.coordinator.acquire(
            "indexing",
            label=f"BEIR SciFact index ({len(pending)} abstracts)",
            needs_embedding=True,
        ):
            for start in range(0, len(pending), batch_size):
                self._raise_if_cancelled()
                batch = pending[start:start + batch_size]
                texts = [scifact_document_text(row) for row in batch]
                vectors = self.embeddings.encode(texts)
                metadatas = [self._metadata(row, text) for row, text in zip(batch, texts)]
                self.store.add_document(vectors, metadatas, replace_existing=False)
                indexed_ids.update(str(row.get("_id")) for row in batch)
                indexed_count = len(indexed_ids)
                self._write_json(self.manifest_path, {
                    "status": "indexing",
                    "indexedDocuments": indexed_count,
                    "failedDocuments": 0,
                    "corpusIds": sorted(indexed_ids),
                    "updatedAt": now_iso(),
                })
                self._progress(
                    "indexing", min(start + len(batch), len(pending)), len(pending) or 1,
                    f"Indexed {indexed_count}/{len(corpus)} SciFact abstracts",
                )
        self._write_json(self.manifest_path, {
            "status": "indexed",
            "indexedDocuments": indexed_count,
            "failedDocuments": 0,
            "corpusIds": sorted(indexed_ids),
            "updatedAt": now_iso(),
        })
        self._progress("indexed", len(pending) or 1, len(pending) or 1, f"Indexed {indexed_count} abstracts")

    def _metadata(self, row: dict[str, Any], text: str) -> ChunkMetadata:
        corpus_id = str(row.get("_id"))
        return ChunkMetadata(
            userId=self.benchmark_user,
            documentId=self._document_id(f"scifact:{corpus_id}"),
            documentName=corpus_id,
            pageNumber=1,
            chunkIndex=0,
            layoutType="scientific_abstract",
            excerpt=text[:500],
            content=text,
            filePath=str(self.dataset_dir / "scifact" / "corpus.jsonl"),
            sectionTitle=str(row.get("title") or "Abstract"),
            extra={"beirCorpusId": corpus_id, "benchmark": "scifact"},
        )

    def _run(self, options: dict[str, Any]) -> None:
        corpus_path, queries_path, qrels_path = self._dataset_paths()
        manifest = self._read_json(self.manifest_path, {})
        if not manifest.get("indexedDocuments"):
            raise RuntimeError("SciFact corpus is not indexed")
        queries = {str(row.get("_id")): str(row.get("text") or "") for row in load_jsonl(queries_path)}
        qrels = load_qrels(qrels_path)
        query_ids = [query_id for query_id in qrels if query_id in queries]
        sampling_mode = "random" if str(options.get("samplingMode") or "ordered") == "random" else "ordered"
        seed = int(options.get("sampleSeed") if options.get("sampleSeed") is not None else 42)
        if sampling_mode == "random":
            random.Random(seed).shuffle(query_ids)
        max_questions = max(0, int(options.get("maxQuestions") or 0))
        if max_questions:
            query_ids = query_ids[:max_questions]
        requested_mode = str(options.get("retrievalMode") or "dense").strip().lower()
        mode = "hybrid_rrf" if requested_mode == "hybrid_rrf" else "dense"
        candidate_depth = max(100, min(1000, int(options.get("topK") or 100)))
        bm25: SciFactBM25 | None = None
        if mode == "hybrid_rrf":
            bm25 = SciFactBM25(load_jsonl(corpus_path))
        config = {
            "retrievalMode": mode,
            "topK": candidate_depth,
            "finalTopK": 10,
            "corpusMode": "open_corpus",
            "maxQuestions": max_questions,
            "samplingMode": sampling_mode,
            "sampleSeed": seed,
            "generateAnswers": False,
            "thinkingEnabled": False,
            "rrfRankConstant": SCIFACT_RRF_K if mode == "hybrid_rrf" else None,
        }
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
        meta = self._read_json(self.dataset_meta_path, {})
        run = {
            "id": run_id,
            "status": "running",
            "createdAt": now_iso(),
            "config": config,
            "environment": {
                "datasetRevision": meta.get("sha256"),
                "embeddingModel": self.settings.embedding_model,
                "rerankerModel": self.settings.reranker_model,
                "llmModel": None,
                "qdrantCollection": self.store.collection_name,
                "sparseRetriever": "BM25 (k1=1.2, b=0.75)" if mode == "hybrid_rrf" else None,
                "fusion": f"RRF(k={SCIFACT_RRF_K})" if mode == "hybrid_rrf" else None,
            },
            "summary": {},
            "results": [],
        }
        path = self._safe_run_path(run_id, ".json")
        self._write_run(path, run)
        error: str | None = None
        try:
            with self.coordinator.acquire(
                "evaluation",
                label=f"BEIR SciFact run {run_id} ({len(query_ids)} queries)",
                needs_embedding=True,
                needs_reranker=False,
            ):
                for index, query_id in enumerate(query_ids, start=1):
                    self._raise_if_cancelled()
                    question = queries[query_id]
                    started = perf_counter()
                    vector = self.embeddings.encode([question])[0]
                    embed_ms = elapsed_ms(started)
                    search_started = perf_counter()
                    dense = self.store.search(vector, self.benchmark_user, [], candidate_depth, None)
                    search_ms = elapsed_ms(search_started)
                    fusion_started = perf_counter()
                    dense_ids = [str(meta.documentName) for meta, _score in dense[:candidate_depth]]
                    if bm25 is not None:
                        sparse_ids = bm25.search(question, candidate_depth)
                        retrieved = reciprocal_rank_fusion(
                            dense_ids,
                            sparse_ids,
                            depth=candidate_depth,
                            rank_constant=SCIFACT_RRF_K,
                        )
                    else:
                        retrieved = dense_ids
                    fusion_ms = elapsed_ms(fusion_started)
                    metrics = beir_query_metrics(qrels[query_id], retrieved)
                    run["results"].append({
                        "id": index,
                        "queryId": query_id,
                        "question": question,
                        "expectedDocuments": sorted(qrels[query_id]),
                        "retrievedDocuments": retrieved,
                        **metrics,
                        "latencyMs": {
                            "embedding": embed_ms,
                            "search": search_ms,
                            "rerank": 0,
                            "lexicalFusion": fusion_ms,
                            "generation": 0,
                            "total": embed_ms + search_ms + fusion_ms,
                        },
                    })
                    run["summary"] = summarize_scifact(run["results"])
                    if index % 10 == 0 or index == len(query_ids):
                        self._write_run(path, run)
                    self._progress("retrieval", index, len(query_ids), f"Evaluated {index}/{len(query_ids)} SciFact queries", runId=run_id, questionCompleted=index, questionTotal=len(query_ids))
        except BenchmarkCancelled:
            self._cancel.set()
        except Exception as exc:
            error = str(exc)
            raise
        finally:
            run["status"] = "failed" if error else ("cancelled" if self._cancel.is_set() else "completed")
            run["finishedAt"] = now_iso()
            if error:
                run["error"] = error
            run["summary"] = summarize_scifact(run["results"])
            self._write_run(path, run)
            write_scifact_csv(self._safe_run_path(run_id, ".csv"), run["results"])


def count_jsonl(path: Path) -> int:
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_qrels(path: Path) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            query_id = str(row.get("query-id") or row.get("query_id") or "")
            corpus_id = str(row.get("corpus-id") or row.get("corpus_id") or "")
            score = float(row.get("score") or 0)
            if query_id and corpus_id and score > 0:
                result.setdefault(query_id, {})[corpus_id] = score
    return result


def scifact_document_text(row: dict[str, Any]) -> str:
    return "\n".join(part.strip() for part in (str(row.get("title") or ""), str(row.get("text") or "")) if part.strip())


def scifact_tokens(text: str) -> list[str]:
    return SCIFACT_TOKEN_RE.findall(text.lower())


class SciFactBM25:
    """Small in-memory BM25 index for the 5,183-document SciFact corpus."""

    def __init__(self, corpus: list[dict[str, Any]], *, k1: float = 1.2, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.document_ids: list[str] = []
        self.document_lengths: list[int] = []
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for document_index, row in enumerate(corpus):
            self.document_ids.append(str(row.get("_id")))
            terms = scifact_tokens(scifact_document_text(row))
            self.document_lengths.append(len(terms))
            for term, frequency in Counter(terms).items():
                self.postings[term].append((document_index, frequency))
        self.average_document_length = (
            sum(self.document_lengths) / len(self.document_lengths)
            if self.document_lengths else 0.0
        )

    def search(self, query: str, depth: int = 100) -> list[str]:
        scores: dict[int, float] = defaultdict(float)
        document_count = len(self.document_ids)
        if not document_count or not self.average_document_length:
            return []
        for term, query_frequency in Counter(scifact_tokens(query)).items():
            term_postings = self.postings.get(term)
            if not term_postings:
                continue
            document_frequency = len(term_postings)
            inverse_document_frequency = math.log(
                1.0 + (document_count - document_frequency + 0.5) / (document_frequency + 0.5)
            )
            for document_index, term_frequency in term_postings:
                normalization = self.k1 * (
                    1.0
                    - self.b
                    + self.b * self.document_lengths[document_index] / self.average_document_length
                )
                scores[document_index] += (
                    query_frequency
                    * inverse_document_frequency
                    * term_frequency
                    * (self.k1 + 1.0)
                    / (term_frequency + normalization)
                )
        ranked = sorted(
            scores,
            key=lambda document_index: (-scores[document_index], self.document_ids[document_index]),
        )[:depth]
        return [self.document_ids[document_index] for document_index in ranked]


def reciprocal_rank_fusion(
    dense: list[str],
    sparse: list[str],
    *,
    depth: int = 100,
    rank_constant: int = SCIFACT_RRF_K,
) -> list[str]:
    scores: dict[str, float] = defaultdict(float)
    for ranking in (dense, sparse):
        for rank, document_id in enumerate(ranking, start=1):
            scores[document_id] += 1.0 / (rank_constant + rank)
    return sorted(scores, key=lambda document_id: (-scores[document_id], document_id))[:depth]


def beir_query_metrics(relevant: dict[str, float], retrieved: list[str]) -> dict[str, float]:
    relevant_ids = set(relevant)

    def recall_at(k: int) -> float:
        return len(relevant_ids.intersection(retrieved[:k])) / len(relevant_ids) if relevant_ids else 0.0

    gains = [float(relevant.get(doc_id, 0.0)) for doc_id in retrieved[:10]]
    dcg = sum((2 ** gain - 1) / log2(rank + 1) for rank, gain in enumerate(gains, start=1))
    ideal = sorted(relevant.values(), reverse=True)[:10]
    idcg = sum((2 ** gain - 1) / log2(rank + 1) for rank, gain in enumerate(ideal, start=1))
    hits = 0
    precision_sum = 0.0
    first_rank = 0
    for rank, doc_id in enumerate(retrieved[:10], start=1):
        if doc_id in relevant_ids:
            hits += 1
            precision_sum += hits / rank
            if first_rank == 0:
                first_rank = rank
    return {
        "ndcgAt10": round(dcg / idcg, 6) if idcg else 0.0,
        "mapAt10": round(precision_sum / min(len(relevant_ids), 10), 6) if relevant_ids else 0.0,
        "recallAt10": round(recall_at(10), 6),
        "recallAt100": round(recall_at(100), 6),
        "precisionAt10": round(hits / 10, 6),
        "mrrAt10": round(1 / first_rank, 6) if first_rank else 0.0,
    }


def summarize_scifact(results: list[dict[str, Any]]) -> dict[str, Any]:
    def mean(key: str) -> float | None:
        values = [float(row[key]) for row in results if row.get(key) is not None]
        return round(sum(values) / len(values), 6) if values else None

    ndcg = mean("ndcgAt10")
    return {
        "questions": len(results),
        "primaryMetric": "BEIR nDCG@10",
        "primaryScore": ndcg,
        "ndcgAt10": ndcg,
        "mapAt10": mean("mapAt10"),
        "recallAt10": mean("recallAt10"),
        "recallAt100": mean("recallAt100"),
        "precisionAt10": mean("precisionAt10"),
        "mrrAt10": mean("mrrAt10"),
        "answerAccuracy": None,
        "pageHitRate": None,
        "avgLatencyMs": mean_latency(results),
    }


def mean_latency(results: list[dict[str, Any]]) -> float | None:
    values = [float(row.get("latencyMs", {}).get("total")) for row in results if row.get("latencyMs", {}).get("total") is not None]
    return round(sum(values) / len(values), 2) if values else None


def write_scifact_csv(path: Path, results: list[dict[str, Any]]) -> None:
    fields = ["id", "queryId", "question", "expectedDocuments", "retrievedDocuments", "ndcgAt10", "mapAt10", "recallAt10", "recallAt100", "precisionAt10", "mrrAt10", "totalLatencyMs"]
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow({
                **{key: row.get(key) for key in fields},
                "expectedDocuments": json.dumps(row.get("expectedDocuments") or []),
                "retrievedDocuments": json.dumps(row.get("retrievedDocuments") or []),
                "totalLatencyMs": row.get("latencyMs", {}).get("total"),
            })


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_extract_zip(bundle: zipfile.ZipFile, destination: Path) -> None:
    destination = destination.resolve()
    for member in bundle.infolist():
        target = (destination / member.filename).resolve()
        if destination != target and destination not in target.parents:
            raise RuntimeError(f"Unsafe path in SciFact archive: {member.filename}")
    bundle.extractall(destination)
