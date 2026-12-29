from __future__ import annotations

import ast
import csv
import json
import logging
import os
import random
import re
import socket
import threading
import unicodedata
import uuid
import zlib
from datetime import datetime, timezone
from math import isclose
from pathlib import Path
from time import perf_counter, sleep
from typing import Any, Callable

import requests
import fitz
from huggingface_hub import constants as hf_constants
from huggingface_hub import HfApi, snapshot_download

from app.config import (
    Settings,
    configured_llm_model,
    configured_llm_benchmark_thinking_mode,
    configured_llm_provider,
    configured_llm_uses_ollama,
)
from app.answer_validator import is_list_question, is_short_span_question, validate_answer
from app.document_processor import DocumentProcessor
from app.embedding import EmbeddingService
from app.reranker import RerankerService
from app.retrieval_eval import rank_candidates
from app.schemas import ProcessDocumentRequest
from app.llm import OllamaStreamCompletion
from app.task_coordinator import GpuTaskCoordinator
from app.vector_store import VectorStore


logger = logging.getLogger("dqas-ai")
BENCHMARK_USER = "benchmark:mmlongbench-doc"
DATASET_REPO = "yubo2333/MMLongBench-Doc"
SOURCE_REPO = "mayubo2333/MMLongBench-Doc"
UNANSWERABLE = "Not answerable"


class BenchmarkCancelled(RuntimeError):
    pass


class MMLongBenchManager:
    """Persistent, single-worker MMLongBench-Doc runner.

    It intentionally indexes benchmark PDFs in a dedicated Qdrant user namespace,
    so benchmark data never appears in the application's business database.
    """

    # Class defaults keep lightweight test doubles created with __new__ valid.
    benchmark_id = "mmlongbench"
    benchmark_name = "MMLongBench-Doc"
    benchmark_user = BENCHMARK_USER
    primary_metric = "MMLongBench official-style ANLS/accuracy"

    def __init__(
        self,
        settings: Settings,
        processor: DocumentProcessor,
        embeddings: EmbeddingService,
        reranker: RerankerService,
        store: VectorStore,
        coordinator: GpuTaskCoordinator,
        rag,
        *,
        benchmark_id: str = "mmlongbench",
        benchmark_name: str = "MMLongBench-Doc",
        benchmark_user: str = BENCHMARK_USER,
        storage_name: str = "mmlongbench-doc",
        dataset_repo: str = DATASET_REPO,
        dataset_license: str = "CC BY-NC 4.0 (research/non-commercial)",
        primary_metric: str = "MMLongBench official-style ANLS/accuracy",
    ) -> None:
        self.settings = settings
        self.processor = processor
        self.embeddings = embeddings
        self.reranker = reranker
        self.store = store
        self.coordinator = coordinator
        self.rag = rag
        self.benchmark_id = benchmark_id
        self.benchmark_name = benchmark_name
        self.benchmark_user = benchmark_user
        self.dataset_repo = dataset_repo
        self.dataset_license = dataset_license
        self.primary_metric = primary_metric
        self.root = (settings.ai_storage_dir / "benchmarks" / storage_name).resolve()
        self.dataset_dir = self.root / "dataset"
        self.runs_dir = self.root / "runs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "manifest.json"
        self.dataset_meta_path = self.root / "dataset-meta.json"
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._active: dict[str, Any] | None = None
        self._active_http_response: requests.Response | None = None

    def status(self) -> dict[str, Any]:
        dataset = self._dataset_info()
        manifest = self._read_json(self.manifest_path, {"documents": {}})
        documents = manifest.get("documents", {})
        indexed = sum(1 for item in documents.values() if item.get("status") == "indexed")
        failed = sum(1 for item in documents.values() if item.get("status") == "failed")
        with self._lock:
            active = dict(self._active) if self._active else None
        return {
            "benchmarkId": self.benchmark_id,
            "benchmark": self.benchmark_name,
            "datasetRepo": self.dataset_repo,
            "datasetLicense": self.dataset_license,
            "primaryMetric": self.primary_metric,
            "datasetDirectory": str(self.dataset_dir),
            "runtime": {
                "embeddingModel": self.settings.embedding_model,
                "rerankerModel": self.settings.reranker_model,
                "ragRerankerEnabled": self.settings.reranker_enabled,
                "llmProvider": configured_llm_provider(self.settings),
                "llmModel": configured_llm_model(self.settings),
                "thinkingEnabled": False,
                "thinkingMode": configured_llm_benchmark_thinking_mode(self.settings),
                "outputTokenPolicy": benchmark_output_token_policy(self.settings),
            },
            "dataset": dataset,
            "index": {"indexedDocuments": indexed, "failedDocuments": failed, "manifestDocuments": len(documents)},
            "activeJob": active,
            "runs": self.list_runs(),
        }

    def start_download(self, force: bool = False) -> dict[str, Any]:
        return self._start_job("download", lambda: self._download(force))

    def start_index(self, options: dict[str, Any]) -> dict[str, Any]:
        return self._start_job("index", lambda: self._index(options))

    def start_run(self, options: dict[str, Any]) -> dict[str, Any]:
        return self._start_job("run", lambda: self._run(options))

    def start_resume(self, run_id: str) -> dict[str, Any]:
        # Resume is intentionally limited to generation checkpoints created by
        # this manager. Retrieval is rebuilt only for unfinished questions.
        return self._start_job("resume", lambda: self._resume_run(run_id))

    def cancel(self) -> dict[str, Any]:
        self._cancel.set()
        response: requests.Response | None = None
        with self._lock:
            response = self._active_http_response
            # Take ownership so repeated clicks do not start several closers
            # for the same requests response.
            self._active_http_response = None
            if self._active:
                self._active["cancelRequested"] = True
                result = dict(self._active)
            else:
                result = {"status": "idle", "message": "No active benchmark job"}
        if response is not None:
            # requests.Response.close() may wait briefly for the socket. Do it
            # outside FastAPI's request worker so the button responds at once.
            threading.Thread(
                target=self._close_http_response,
                args=(response,),
                daemon=True,
                name=f"{self.benchmark_id}-cancel-stream",
            ).start()
        return result

    def list_runs(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        paths = [path for path in self.runs_dir.glob("*.json") if not path.name.endswith(".meta.json")]
        for path in sorted(paths, key=lambda item: item.stat().st_mtime, reverse=True):
            meta_path = path.with_suffix(".meta.json")
            data = self._read_json(meta_path, None) or self._read_json(path, {})
            rows.append({key: data.get(key) for key in ("id", "status", "createdAt", "finishedAt", "config", "environment", "summary")})
        return rows[:30]

    def get_run(self, run_id: str) -> dict[str, Any]:
        path = self._safe_run_path(run_id, ".json")
        if not path.exists():
            raise FileNotFoundError(f"Benchmark run '{run_id}' was not found")
        return self._read_json(path, {})

    def export_path(self, run_id: str, export_format: str) -> Path:
        suffix = ".csv" if export_format.lower() == "csv" else ".json"
        path = self._safe_run_path(run_id, suffix)
        if not path.exists():
            raise FileNotFoundError(f"Benchmark export '{run_id}{suffix}' was not found")
        return path

    def _start_job(self, kind: str, work: Callable[[], None]) -> dict[str, Any]:
        with self._lock:
            if self._active and self._active.get("terminal"):
                self._active = None
            if self._active:
                raise RuntimeError(f"Benchmark job '{self._active['kind']}' is already running")
            self._cancel.clear()
            self._active_http_response = None
            self._active = {
                "id": uuid.uuid4().hex[:12],
                "kind": kind,
                "status": "running",
                "phase": "starting",
                "completed": 0,
                "total": 0,
                "message": "Starting",
                "startedAt": now_iso(),
                "cancelRequested": False,
            }
            public = dict(self._active)

        def target() -> None:
            error = None
            try:
                work()
            except Exception as exc:  # keep the worker failure visible to the admin UI
                logger.exception("MMLONGBENCH_JOB_FAILED kind=%s", kind)
                error = str(exc)
            with self._lock:
                if self._active:
                    self._active["status"] = "cancelled" if self._cancel.is_set() else ("failed" if error else "completed")
                    self._active["phase"] = self._active["status"]
                    self._active["message"] = error or self._active["status"].capitalize()
                    self._active["finishedAt"] = now_iso()
                    self._active["error"] = error
                    # Retain the terminal job briefly as lastJob; status() still shows the result.
                    self._active["terminal"] = True

        threading.Thread(target=target, daemon=True, name=f"{self.benchmark_id}-{kind}").start()
        return public

    def clear_terminal_job(self) -> None:
        with self._lock:
            if self._active and self._active.get("terminal"):
                self._active = None

    def _progress(self, phase: str, completed: int, total: int, message: str, **extra: Any) -> None:
        with self._lock:
            if self._active:
                self._active.update({"phase": phase, "completed": completed, "total": total, "message": message, **extra})

    def _download(self, force: bool) -> None:
        self._progress("downloading", 0, 1, "Downloading official dataset from Hugging Face")
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        revision = HfApi().dataset_info(DATASET_REPO).sha
        self._download_samples_json(revision)
        existing_meta = self._read_json(self.dataset_meta_path, {})
        if not force and existing_meta.get("revision") == revision:
            existing_info = self._dataset_info()
            if existing_info.get("ready"):
                if existing_meta.get("validatedDocuments") != existing_info.get("documents"):
                    validation = self._validate_pdfs()
                    if validation["invalidDocuments"]:
                        raise RuntimeError(
                            f"Downloaded dataset contains invalid PDFs: {validation['invalidDocumentNames']}"
                        )
                    existing_meta.update(
                        validatedDocuments=validation["validatedDocuments"],
                        totalPages=validation["totalPages"],
                    )
                    self._write_json(self.dataset_meta_path, existing_meta)
                self._progress(
                    "downloaded",
                    1,
                    1,
                    f"Dataset already complete: {existing_info['documents']} PDFs and {existing_info['questions']} questions",
                )
                return
        source_revision: str | None = None
        try:
            self._snapshot_download(revision, force)
        except Exception as exc:
            if "file size mismatch" not in str(exc).lower():
                raise
            removed = self._remove_incomplete_downloads()
            logger.warning("MMLONGBENCH_DOWNLOAD_RETRY removedIncomplete=%s error=%s", removed, exc)
            self._progress(
                "retrying_download",
                0,
                1,
                f"Retrying {removed} inconsistent download with Xet disabled",
            )
            previous_disable_xet = hf_constants.HF_HUB_DISABLE_XET
            previous_disable_xet_env = os.environ.get("HF_HUB_DISABLE_XET")
            hf_constants.HF_HUB_DISABLE_XET = True
            os.environ["HF_HUB_DISABLE_XET"] = "1"
            try:
                try:
                    self._snapshot_download(revision, False)
                except Exception as retry_exc:
                    if "size" not in str(retry_exc).lower():
                        raise
                    self._remove_incomplete_downloads()
                    source_revision = self._download_missing_pdfs_from_github()
            finally:
                hf_constants.HF_HUB_DISABLE_XET = previous_disable_xet
                if previous_disable_xet_env is None:
                    os.environ.pop("HF_HUB_DISABLE_XET", None)
                else:
                    os.environ["HF_HUB_DISABLE_XET"] = previous_disable_xet_env
        validation = self._validate_pdfs()
        if validation["invalidDocuments"]:
            raise RuntimeError(f"Downloaded dataset contains invalid PDFs: {validation['invalidDocumentNames']}")
        self._write_json(
            self.dataset_meta_path,
            {
                "repo": DATASET_REPO,
                "revision": revision,
                "samplesRepo": DATASET_REPO,
                "samplesRevision": revision,
                "pdfFallbackRepo": SOURCE_REPO if source_revision else None,
                "pdfFallbackRevision": source_revision,
                "validatedDocuments": validation["validatedDocuments"],
                "totalPages": validation["totalPages"],
                "downloadedAt": now_iso(),
            },
        )
        info = self._dataset_info()
        if not info["ready"]:
            raise RuntimeError(info.get("message") or "The official dataset download is incomplete")
        self._progress("downloaded", 1, 1, f"Downloaded {info['documents']} PDFs and {info['questions']} questions")

    def _snapshot_download(self, revision: str, force: bool) -> None:
        # A single worker avoids concurrent Xet/LFS writes producing an oversized
        # .incomplete file on some Windows installations. Existing valid files are reused.
        snapshot_download(
            repo_id=DATASET_REPO,
            repo_type="dataset",
            revision=revision,
            local_dir=str(self.dataset_dir),
            allow_patterns=["documents/*.pdf", "data/*.parquet", "README.md", ".gitattributes"],
            force_download=force,
            max_workers=1,
        )

    def _download_samples_json(self, revision: str) -> None:
        rows: list[dict[str, Any]] = []
        offset = 0
        total = None
        while total is None or offset < total:
            response = requests.get(
                "https://datasets-server.huggingface.co/rows",
                params={
                    "dataset": DATASET_REPO,
                    "config": "default",
                    "split": "train",
                    "offset": offset,
                    "length": 100,
                },
                timeout=60,
            )
            response.raise_for_status()
            payload = response.json()
            total = int(payload.get("num_rows_total") or 0)
            batch = [item.get("row", {}) for item in payload.get("rows", [])]
            if not batch:
                break
            rows.extend(batch)
            offset += len(batch)
            self._progress("downloading_questions", min(offset, total), total, f"Downloaded {min(offset, total)}/{total} QA rows")
        if not rows or len(rows) != total:
            raise RuntimeError(f"Expected {total or '?'} QA rows but received {len(rows)}")
        samples_path = self.dataset_dir / "samples.json"
        temporary = samples_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(samples_path)
        # Validate before declaring the download complete.
        parse_samples(samples_path)

    def _download_missing_pdfs_from_github(self) -> str:
        commit_response = requests.get(
            f"https://api.github.com/repos/{SOURCE_REPO}/commits/main",
            headers={"Accept": "application/vnd.github+json"},
            timeout=30,
        )
        commit_response.raise_for_status()
        revision = str(commit_response.json()["sha"])
        samples = parse_samples(self.dataset_dir / "samples.json")
        documents_dir = self.dataset_dir / "documents"
        documents_dir.mkdir(parents=True, exist_ok=True)
        missing = sorted({item["docId"] for item in samples if not (documents_dir / item["docId"]).exists()})
        for index, name in enumerate(missing, start=1):
            self._progress(
                "github_pdf_fallback",
                index - 1,
                len(missing),
                f"Downloading fallback PDF {index}/{len(missing)}: {name}",
            )
            response = requests.get(
                f"https://raw.githubusercontent.com/{SOURCE_REPO}/{revision}/data/documents/{name}",
                stream=True,
                timeout=120,
            )
            response.raise_for_status()
            destination = documents_dir / name
            temporary = destination.with_suffix(destination.suffix + ".tmp")
            with temporary.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        handle.write(chunk)
            with temporary.open("rb") as handle:
                if handle.read(5) != b"%PDF-":
                    temporary.unlink(missing_ok=True)
                    raise RuntimeError(f"Fallback source did not return a valid PDF for {name}")
            temporary.replace(destination)
        return revision

    def _remove_incomplete_downloads(self) -> int:
        cache = self.dataset_dir / ".cache" / "huggingface" / "download"
        paths = list(cache.rglob("*.incomplete")) if cache.exists() else []
        for path in paths:
            path.unlink(missing_ok=True)
        return len(paths)

    def _validate_pdfs(self) -> dict[str, Any]:
        documents_dir = self.dataset_dir / "documents"
        invalid: list[str] = []
        total_pages = 0
        paths = list(documents_dir.glob("*.pdf")) if documents_dir.exists() else []
        for path in paths:
            try:
                with fitz.open(path) as document:
                    if document.page_count < 1:
                        invalid.append(path.name)
                    else:
                        total_pages += document.page_count
            except Exception:
                invalid.append(path.name)
        return {
            "validatedDocuments": len(paths) - len(invalid),
            "invalidDocuments": len(invalid),
            "invalidDocumentNames": invalid,
            "totalPages": total_pages,
        }

    def _index(self, options: dict[str, Any]) -> None:
        samples, documents_dir = self._load_dataset()
        names = sorted({item["docId"] for item in samples})
        max_documents = max(0, int(options.get("maxDocuments") or 0))
        if max_documents:
            names = names[:max_documents]
        force = bool(options.get("force", False))
        manifest = self._read_json(self.manifest_path, {"benchmarkUser": self.benchmark_user, "documents": {}})
        manifest.setdefault("documents", {})
        with self.coordinator.acquire(
            "indexing", label=f"{self.benchmark_name} indexing ({len(names)} PDFs)", needs_embedding=True
        ):
            for index, name in enumerate(names, start=1):
                if self._cancel.is_set():
                    break
                existing = manifest["documents"].get(name, {})
                if existing.get("status") == "indexed" and not force:
                    self._progress("indexing", index, len(names), f"Skipped indexed PDF {name}")
                    continue
                path = documents_dir / name
                if not path.exists():
                    manifest["documents"][name] = {"status": "failed", "error": "PDF not found", "updatedAt": now_iso()}
                    self._write_json(self.manifest_path, manifest)
                    continue
                document_id = self._document_id(name)
                self._progress("indexing", index - 1, len(names), f"Processing {name}", currentDocument=name)
                try:
                    request = ProcessDocumentRequest(
                        documentId=document_id,
                        userId=self.benchmark_user,
                        filePath=str(path.resolve()),
                        fileType="pdf",
                        filename=name,
                        contentType="application/pdf",
                    )
                    pages, chunks, metadatas = self.processor.process(request, should_cancel=self._cancel.is_set)
                    if self._cancel.is_set():
                        break
                    if not chunks:
                        raise RuntimeError("No chunks were extracted")
                    vectors = self.embeddings.encode([chunk.content for chunk in chunks])
                    self.store.add_document(vectors, metadatas, replace_existing=True)
                    manifest["documents"][name] = {
                        "documentId": document_id,
                        "status": "indexed",
                        "pages": len(pages),
                        "chunks": len(chunks),
                        "updatedAt": now_iso(),
                    }
                except Exception as exc:
                    logger.exception("MMLONGBENCH_INDEX_FAILED document=%s", name)
                    manifest["documents"][name] = {
                        "documentId": document_id,
                        "status": "failed",
                        "error": str(exc),
                        "updatedAt": now_iso(),
                    }
                manifest["updatedAt"] = now_iso()
                self._write_json(self.manifest_path, manifest)
                self._progress("indexing", index, len(names), f"Indexed {index}/{len(names)} PDFs", currentDocument=name)

    def _run(self, options: dict[str, Any]) -> None:
        samples, _documents_dir = self._load_dataset()
        manifest = self._read_json(self.manifest_path, {"documents": {}})
        indexed = {name: row for name, row in manifest.get("documents", {}).items() if row.get("status") == "indexed"}
        if not indexed:
            raise RuntimeError(f"No {self.benchmark_name} PDFs are indexed. Run the index job first.")

        evidence_filter = str(options.get("evidenceSource") or "all").lower()
        fixed_cohort = bool(options.get("fixedCohort", False))
        samples = [item for item in samples if self._matches_run_filter(item, evidence_filter)]
        requested_documents = {
            str(value) for value in (options.get("documentNames") or []) if str(value).strip()
        }
        if requested_documents:
            samples = [item for item in samples if item["docId"] in requested_documents]
        question_scope = normalize_question_scope(options.get("questionScope"))
        samples = [item for item in samples if sample_matches_question_scope(item, question_scope)]
        max_questions = max(0, int(options.get("maxQuestions") or 0))
        sampling_mode = "random" if str(options.get("samplingMode") or "ordered").lower() == "random" else "ordered"
        sample_seed = int(options.get("sampleSeed") if options.get("sampleSeed") is not None else 42)
        if fixed_cohort:
            samples = select_samples(samples, max_questions, sampling_mode, sample_seed)
            missing_cohort_documents = sorted({
                item["docId"] for item in samples if item["docId"] not in indexed
            })
            if missing_cohort_documents:
                raise RuntimeError(
                    f"Fixed evaluation cohort has {len(missing_cohort_documents)} unindexed documents; "
                    "index the selected cohort before running"
                )
        else:
            samples = [item for item in samples if item["docId"] in indexed]
            samples = select_samples(samples, max_questions, sampling_mode, sample_seed)
        if not samples:
            raise RuntimeError("No indexed questions match the selected filter")

        config = {
            "retrievalMode": normalize_mode(options.get("retrievalMode")),
            "topK": clamp(options.get("topK") or 15, 1, 50),
            "finalTopK": clamp(options.get("finalTopK") or 5, 1, 50),
            "corpusMode": "open_corpus" if options.get("corpusMode") == "open_corpus" else "single_document",
            "evidenceSource": evidence_filter,
            "questionScope": question_scope,
            "maxQuestions": max_questions,
            "samplingMode": sampling_mode,
            "sampleSeed": sample_seed,
            "fixedCohort": fixed_cohort,
            "documentCohortSize": len(requested_documents),
            "generateAnswers": bool(options.get("generateAnswers", True)),
            "contextMode": (
                "gold_evidence" if options.get("contextMode") == "gold_evidence" else "retrieved"
            ),
            "contextStrategy": normalize_context_strategy(options.get("contextStrategy")),
            "adaptiveRouting": bool(options.get("adaptiveRouting", False)),
            # Evaluation is deliberately deterministic and concise. This is not
            # inherited from the normal chatbot request.
            "thinkingEnabled": False,
            "thinkingMode": configured_llm_benchmark_thinking_mode(self.settings),
            "answerProtocol": "answer_only_metadata_citations_v2",
            "answerExtractionMode": "deterministic",
            "citationProtocol": "retrieved_metadata_v1",
            "outputTokenPolicy": benchmark_output_token_policy(self.settings),
        }
        config["finalTopK"] = min(config["topK"], config["finalTopK"])
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
        dataset_meta = self._read_json(self.dataset_meta_path, {})
        run = {
            "id": run_id,
            "status": "running",
            "createdAt": now_iso(),
            "config": config,
            "environment": {
                "datasetRevision": dataset_meta.get("revision"),
                "embeddingModel": self.settings.embedding_model,
                "rerankerModel": self.settings.reranker_model,
                "llmProvider": configured_llm_provider(self.settings),
                "llmModel": configured_llm_model(self.settings),
                "llmThinkingMode": configured_llm_benchmark_thinking_mode(self.settings),
                "qdrantCollection": self.settings.qdrant_collection,
            },
            "summary": {},
            "results": [],
        }
        run_path = self._safe_run_path(run_id, ".json")
        self._write_run(run_path, run)
        all_document_ids = [int(row["documentId"]) for row in indexed.values()]
        needs_reranker = config["retrievalMode"] in {"dense_rerank", "hybrid_rerank"}

        run_error: str | None = None
        try:
            with self.coordinator.acquire(
                "evaluation",
                label=f"{self.benchmark_name} run {run_id} ({len(samples)} questions)",
                needs_embedding=True,
                needs_reranker=needs_reranker,
                ollama_model=(
                    self.settings.ollama_model
                    if config["generateAnswers"] and configured_llm_uses_ollama(self.settings)
                    else None
                ),
                uses_ollama=config["generateAnswers"] and configured_llm_uses_ollama(self.settings),
            ):
                self.coordinator.set_phase("benchmark_retrieval")
                pending_generation: list[tuple[dict[str, Any], dict[str, Any], list[tuple[Any, float]]]] = []
                retrieval_weight = 35 if config["generateAnswers"] else 100
                for index, sample in enumerate(samples, start=1):
                    if self._cancel.is_set():
                        break
                    doc_id = int(indexed[sample["docId"]]["documentId"])
                    search_ids = all_document_ids if config["corpusMode"] == "open_corpus" else [doc_id]
                    self._progress(
                        "retrieval",
                        int((index - 1) / len(samples) * retrieval_weight),
                        100,
                        f"Retrieval {index}/{len(samples)}: {sample['question']}",
                        runId=run_id,
                        questionCompleted=index - 1,
                        questionTotal=len(samples),
                        stage="retrieval",
                    )
                    result, contexts = self._retrieve_question(sample, search_ids, config)
                    result["id"] = index
                    run["results"].append(result)
                    pending_generation.append((sample, result, contexts))
                    run["summary"] = self._summarize_results(run["results"])
                    if index % 5 == 0 or index == len(samples):
                        self._write_run(run_path, run)
                    self._progress(
                        "retrieval",
                        int(index / len(samples) * retrieval_weight),
                        100,
                        f"Retrieved {index}/{len(samples)} questions",
                        runId=run_id,
                        questionCompleted=index,
                        questionTotal=len(samples),
                        stage="retrieval",
                    )

                if config["generateAnswers"] and not self._cancel.is_set() and pending_generation:
                    # Switch GPU ownership once. Retrieval/reranking is now complete,
                    # so BGE models may safely stay on CPU while Ollama generates all answers.
                    if configured_llm_uses_ollama(self.settings):
                        self.coordinator.prepare_ollama_phase(self.settings.ollama_model)
                    else:
                        self.coordinator.set_phase("remote_generation")
                    total_generation = len(pending_generation)
                    for generation_index, (sample, result, contexts) in enumerate(pending_generation, start=1):
                        if self._cancel.is_set():
                            break
                        progress = retrieval_weight + int((generation_index - 1) / total_generation * (100 - retrieval_weight))
                        self._progress(
                            "generation",
                            progress,
                            100,
                            f"Generation {generation_index}/{total_generation}: {sample['question']}",
                            runId=run_id,
                            questionCompleted=generation_index - 1,
                            questionTotal=total_generation,
                            stage="generation",
                        )
                        generation_contexts = self._generation_contexts(sample, contexts, config)
                        result["generationContextMode"] = config["contextMode"]
                        result["generationContextCount"] = len(generation_contexts)
                        generated = self._generate_with_timeout_retry(
                            sample, result, generation_contexts
                        )
                        if not generated:
                            break
                        run["summary"] = self._summarize_results(run["results"])
                        if generation_index % 5 == 0 or generation_index == total_generation:
                            self._write_run(run_path, run)
                        progress = retrieval_weight + int(generation_index / total_generation * (100 - retrieval_weight))
                        self._progress(
                            "generation",
                            progress,
                            100,
                            f"Generated {generation_index}/{total_generation} answers",
                            runId=run_id,
                            questionCompleted=generation_index,
                            questionTotal=total_generation,
                            stage="generation",
                        )
        except BenchmarkCancelled:
            self._cancel.set()
        except Exception as exc:
            run_error = str(exc)
            raise
        finally:
            run["status"] = "failed" if run_error else ("cancelled" if self._cancel.is_set() else "completed")
            if run_error:
                run["error"] = run_error
            run["finishedAt"] = now_iso()
            run["summary"] = self._summarize_results(run["results"])
            self._write_run(run_path, run)
            self._write_csv(self._safe_run_path(run_id, ".csv"), run["results"])

    def _resume_run(self, run_id: str) -> None:
        run_path = self._safe_run_path(run_id, ".json")
        if not run_path.exists():
            raise FileNotFoundError(f"Benchmark run '{run_id}' was not found")
        run = self._read_json(run_path, {})
        config = dict(run.get("config") or {})
        if not config.get("generateAnswers"):
            raise RuntimeError("Only generation-enabled benchmark runs can be resumed")

        samples, _documents_dir = self._load_dataset()
        manifest = self._read_json(self.manifest_path, {"documents": {}})
        indexed = {
            name: row
            for name, row in manifest.get("documents", {}).items()
            if row.get("status") == "indexed"
        }
        evidence_filter = str(config.get("evidenceSource") or "all").lower()
        samples = [
            item
            for item in samples
            if item["docId"] in indexed and self._matches_run_filter(item, evidence_filter)
        ]
        question_scope = normalize_question_scope(config.get("questionScope"))
        samples = [item for item in samples if sample_matches_question_scope(item, question_scope)]
        samples = select_samples(
            samples,
            max(0, int(config.get("maxQuestions") or 0)),
            str(config.get("samplingMode") or "ordered"),
            int(config.get("sampleSeed") if config.get("sampleSeed") is not None else 42),
        )
        results = list(run.get("results") or [])
        if len(results) != len(samples):
            raise RuntimeError(
                f"Resume population mismatch: checkpoint has {len(results)} results, dataset has {len(samples)} samples"
            )

        pending: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
        for index, (sample, result) in enumerate(zip(samples, results), start=1):
            if str(result.get("question") or "") != str(sample.get("question") or ""):
                raise RuntimeError(f"Resume sample mismatch at question {index}")
            if result.get("answerScore") is None or result.get("prediction") is None:
                pending.append((index, sample, result))
        if not pending:
            run["status"] = "completed"
            run["finishedAt"] = now_iso()
            run.pop("error", None)
            run["summary"] = self._summarize_results(results)
            self._write_run(run_path, run)
            self._write_csv(self._safe_run_path(run_id, ".csv"), results)
            self._progress("completed", len(samples), len(samples), "Run is already complete", runId=run_id)
            return

        if config.get("answerProtocol") != "answer_only_metadata_citations_v2":
            raise RuntimeError(
                "This run uses the legacy answer-with-citation prompt and cannot be resumed "
                "with the current answer-only benchmark protocol. Start a new run to keep "
                "the evaluation method consistent."
            )

        run["status"] = "running"
        run["finishedAt"] = None
        run.pop("error", None)
        run.setdefault("resumeHistory", []).append({
            "startedAt": now_iso(),
            "completedBeforeResume": len(samples) - len(pending),
            "remaining": len(pending),
        })
        self._write_run(run_path, run)
        all_document_ids = [int(row["documentId"]) for row in indexed.values()]
        needs_reranker = config.get("retrievalMode") in {"dense_rerank", "hybrid_rerank"}
        run_error: str | None = None
        try:
            with self.coordinator.acquire(
                "evaluation",
                label=f"{self.benchmark_name} resume {run_id} ({len(pending)} remaining)",
                needs_embedding=True,
                needs_reranker=needs_reranker,
                ollama_model=(
                    self.settings.ollama_model
                    if configured_llm_uses_ollama(self.settings)
                    else None
                ),
                uses_ollama=configured_llm_uses_ollama(self.settings),
            ):
                rebuilt: list[tuple[int, dict[str, Any], dict[str, Any], list[tuple[Any, float]]]] = []
                self.coordinator.set_phase("benchmark_resume_retrieval")
                for pending_index, (result_index, sample, result) in enumerate(pending, start=1):
                    self._raise_if_cancelled()
                    doc_id = int(indexed[sample["docId"]]["documentId"])
                    search_ids = all_document_ids if config.get("corpusMode") == "open_corpus" else [doc_id]
                    _fresh_result, contexts = self._retrieve_question(sample, search_ids, config)
                    rebuilt.append((result_index, sample, result, contexts))
                    self._progress(
                        "resume_retrieval",
                        pending_index,
                        len(pending),
                        f"Rebuilt context {pending_index}/{len(pending)}",
                        runId=run_id,
                        questionCompleted=len(samples) - len(pending),
                        questionTotal=len(samples),
                        stage="resume_retrieval",
                    )

                if configured_llm_uses_ollama(self.settings):
                    self.coordinator.prepare_ollama_phase(self.settings.ollama_model)
                else:
                    self.coordinator.set_phase("remote_generation")
                for resume_index, (result_index, sample, result, contexts) in enumerate(rebuilt, start=1):
                    self._raise_if_cancelled()
                    overall_completed = len(samples) - len(pending) + resume_index - 1
                    self._progress(
                        "generation",
                        overall_completed,
                        len(samples),
                        f"Resume generation {overall_completed + 1}/{len(samples)}: {sample['question']}",
                        runId=run_id,
                        questionCompleted=overall_completed,
                        questionTotal=len(samples),
                        stage="generation",
                    )
                    generation_contexts = self._generation_contexts(sample, contexts, config)
                    result["generationContextMode"] = config.get("contextMode", "retrieved")
                    result["generationContextCount"] = len(generation_contexts)
                    generated = self._generate_with_timeout_retry(
                        sample, result, generation_contexts
                    )
                    if not generated:
                        break
                    result["resumedAt"] = now_iso()
                    run["summary"] = self._summarize_results(results)
                    self._write_run(run_path, run)
                    self._progress(
                        "generation",
                        overall_completed + 1,
                        len(samples),
                        f"Resumed {overall_completed + 1}/{len(samples)} answers",
                        runId=run_id,
                        questionCompleted=overall_completed + 1,
                        questionTotal=len(samples),
                        stage="generation",
                    )
        except BenchmarkCancelled:
            self._cancel.set()
        except Exception as exc:
            run_error = str(exc)
            raise
        finally:
            run["status"] = "failed" if run_error else ("cancelled" if self._cancel.is_set() else "completed")
            if run_error:
                run["error"] = run_error
            else:
                run.pop("error", None)
            run["finishedAt"] = now_iso()
            run["summary"] = self._summarize_results(results)
            self._write_run(run_path, run)
            self._write_csv(self._safe_run_path(run_id, ".csv"), results)

    def _generate_with_timeout_retry(
        self,
        sample: dict[str, Any],
        result: dict[str, Any],
        generation_contexts: list[tuple[Any, float]],
    ) -> bool:
        try:
            return self._generate_answer(sample, result, generation_contexts)
        except TimeoutError as first_timeout:
            if self._cancel.is_set():
                return False
            retry_contexts = generation_contexts[:3]
            result["generationRetryContextCount"] = len(retry_contexts)
            result["generationTimeout"] = str(first_timeout)
            try:
                return self._generate_answer(sample, result, retry_contexts)
            except TimeoutError as retry_timeout:
                result.update(
                    generatedAnswer=UNANSWERABLE,
                    prediction=UNANSWERABLE,
                    answerScore=self._score_prediction(sample, UNANSWERABLE),
                    citationPages=[],
                    citationPrecision=None,
                    citationRecall=None,
                    generationError=str(retry_timeout),
                )
                return True

    def _retrieve_question(
        self,
        sample: dict[str, Any],
        document_ids: list[int],
        config: dict[str, Any],
    ) -> tuple[dict[str, Any], list[tuple[Any, float]]]:
        stage = perf_counter()
        query = self.embeddings.encode([sample["question"]])[0]
        embed_ms = elapsed_ms(stage)
        self._raise_if_cancelled()
        outcome = self._retrieve_outcome(
            sample,
            document_ids,
            config,
            query,
        )
        dense = outcome.dense_candidates
        ranked = outcome.ranked
        search_ms = outcome.search_ms
        rerank_ms = outcome.rerank_ms
        self._raise_if_cancelled()
        retrieved_documents = unique([
            meta.documentName for meta, _dense, _rerank in ranked if meta.documentName
        ])
        gold_candidates = [
            (meta, dense_score, rerank_score)
            for meta, dense_score, rerank_score in ranked
            if same_document_name(meta.documentName, sample["docId"])
        ]
        retrieved_pages = unique([
            page
            for meta, _dense, _rerank in gold_candidates
            for page in metadata_page_numbers(meta)
        ])
        page_sets = sample.get("evidencePageSets") or [sample["evidencePages"]]
        evaluated_sets = [set(pages) for pages in page_sets if pages]
        # QASPER can have multiple independent human annotations. Retrieval is
        # correct when it satisfies the best matching valid annotation.
        expected_set = max(
            evaluated_sets,
            key=lambda pages: (len(pages.intersection(retrieved_pages)) / len(pages), -len(pages)),
            default=set(),
        )
        expected_pages = sorted(expected_set)
        found = expected_set.intersection(retrieved_pages)
        first_rank = next((
            i for i, (meta, _d, _r) in enumerate(ranked, 1)
            if same_document_name(meta.documentName, sample["docId"])
            and expected_set.intersection(metadata_page_numbers(meta))
        ), None)
        candidates = [
            {
                "rank": i,
                "documentId": meta.documentId,
                "documentName": meta.documentName,
                "isGoldDocument": same_document_name(meta.documentName, sample["docId"]),
                "pageNumber": meta.pageNumber,
                "pageNumbers": metadata_page_numbers(meta),
                "chunkIndex": meta.chunkIndex,
                "denseScore": round(float(dense_score), 6),
                "rerankScore": round(float(rerank_score), 6) if rerank_score is not None else None,
                "excerpt": (meta.content or meta.excerpt or "")[:500],
            }
            for i, (meta, dense_score, rerank_score) in enumerate(ranked, 1)
        ]
        contexts = [(meta, rerank_score if rerank_score is not None else dense_score) for meta, dense_score, rerank_score in ranked]
        result = {
            "docId": sample["docId"],
            "docType": sample["docType"],
            "question": sample["question"],
            "expectedAnswer": sample["answer"],
            "expectedAnswers": sample.get("answers") or [sample["answer"]],
            "answerFormat": sample["answerFormat"],
            "evidencePages": expected_pages,
            "evidenceSources": sample["evidenceSources"],
            "answerable": sample_is_answerable(sample),
            "crossPage": len(expected_pages) > 1,
            "queryComplexity": outcome.query_complexity,
            "effectiveTopK": outcome.effective_candidate_k,
            "effectiveFinalTopK": outcome.effective_final_k,
            "structureVersion": str(getattr(outcome, "structure_version", "flat_v1")),
            "retrievedDocuments": retrieved_documents,
            "documentHitAtK": any(same_document_name(name, sample["docId"]) for name in retrieved_documents),
            "retrievedPages": retrieved_pages,
            "hitAtK": bool(found) if expected_pages else None,
            "recallAtK": round(len(found) / len(expected_set), 4) if expected_set else None,
            "reciprocalRank": round(1 / first_rank, 4) if first_rank else (0.0 if expected_set else None),
            "generatedAnswer": None,
            "prediction": None,
            "answerScore": None,
            "citationPages": [],
            "citationSources": [],
            "citationSource": "retrieved_metadata",
            "modelOutputCitationPages": [],
            "evidenceChunkIds": [],
            "benchmarkOutput": None,
            "citationPrecision": None,
            "citationRecall": None,
            "latencyMs": {
                "embedding": embed_ms,
                "search": search_ms,
                "rerank": rerank_ms,
                "generation": 0,
                "extraction": 0,
                "total": embed_ms + search_ms + rerank_ms,
            },
            "candidates": candidates,
        }
        return result, contexts

    def _retrieve_outcome(
        self,
        sample: dict[str, Any],
        document_ids: list[int],
        config: dict[str, Any],
        query,
    ):
        return self.rag.retrieve_evidence(
            question=sample["question"],
            query_embedding=query,
            user_id=self.benchmark_user,
            document_ids=document_ids,
            candidate_k=config["topK"],
            final_k=config["finalTopK"],
            retrieval_mode=config["retrievalMode"],
            context_strategy=config.get("contextStrategy", "page"),
            adaptive_routing=bool(config.get("adaptiveRouting", False)),
        )

    def _generation_contexts(
        self,
        sample: dict[str, Any],
        retrieved_contexts: list[tuple[Any, float]],
        config: dict[str, Any],
    ) -> list[tuple[Any, float]]:
        if config.get("contextMode") == "gold_evidence":
            raise RuntimeError(f"Gold-evidence oracle is not available for {self.benchmark_name}")
        return retrieved_contexts

    def _generate_answer(
        self,
        sample: dict[str, Any],
        result: dict[str, Any],
        contexts: list[tuple[Any, float]],
    ) -> bool:
        self._raise_if_cancelled()
        prompt_answer_format = benchmark_prompt_answer_format(
            sample["question"], sample["answerFormat"]
        )
        result["promptAnswerFormat"] = prompt_answer_format
        generation_started = perf_counter()
        completion = OllamaStreamCompletion()
        if contexts:
            parts: list[str] = []
            benchmark_stream = getattr(self.rag.llm, "benchmark_answer_stream", None)
            if callable(benchmark_stream):
                stream = benchmark_stream(
                    sample["question"],
                    contexts,
                    prompt_answer_format,
                    on_response=self._register_http_response,
                    abortable=True,
                    should_cancel=self._cancel.is_set,
                    completion=completion,
                )
            else:  # compatibility for lightweight test doubles
                stream = self.rag.llm.answer_stream(
                    sample["question"], contexts, [], False, [],
                    on_response=self._register_http_response, abortable=True,
                )
            try:
                try:
                    for token in stream:
                        if self._cancel.is_set():
                            return False
                        parts.append(token)
                except Exception:
                    if self._cancel.is_set():
                        return False
                    raise
            finally:
                stream.close()
                self._clear_http_response()
            generated_answer = "".join(parts).strip() or UNANSWERABLE
        else:
            generated_answer = UNANSWERABLE
        generation_ms = elapsed_ms(generation_started)
        if self._cancel.is_set():
            return False

        # The generation prompt already requires an answer-only response. A
        # deterministic normalizer avoids a second LLM call and ensures citation
        # syntax can never influence the answer score.
        validated = validate_answer(generated_answer, sample["question"], prompt_answer_format)
        prediction = validated.answer
        citation_sources = benchmark_citation_sources(contexts)
        evidence_chunk_ids = [source["evidenceChunkId"] for source in citation_sources]
        page_references = {
            (str(source.get("documentName") or ""), int(source["pageNumber"]))
            for source in citation_sources
            if source.get("pageNumber") is not None
        }
        citation_pages = unique([page for _document, page in page_references])
        expected_set = set(sample["evidencePages"])
        citation_matches = {
            (document, page)
            for document, page in page_references
            if same_document_name(document, sample["docId"]) and page in expected_set
        }
        citation_found = {page for _document, page in citation_matches}
        result.update(
            generatedAnswer=generated_answer,
            prediction=prediction,
            answerScore=self._score_prediction(sample, prediction),
            citationPages=citation_pages,
            citationSources=citation_sources,
            citationSource="retrieved_metadata",
            modelOutputCitationPages=parse_citation_pages(generated_answer),
            evidenceChunkIds=evidence_chunk_ids,
            benchmarkOutput={
                "answer": prediction,
                "evidenceChunkIds": evidence_chunk_ids,
                "answerType": validated.answer_type,
                "valid": validated.valid,
            },
            answerType=validated.answer_type,
            answerValidated=validated.valid,
            answerChangedByValidator=validated.changed,
            generationDoneReason=completion.done_reason,
            generationEvalCount=completion.eval_count,
            generationPromptEvalCount=completion.prompt_eval_count,
            generationTruncated=completion.done_reason == "length",
            citationPrecision=(
                round(len(citation_matches) / len(page_references), 4) if page_references else None
            ),
            citationRecall=(round(len(citation_found) / len(expected_set), 4) if expected_set else None),
        )
        result["latencyMs"].update(generation=generation_ms, extraction=0)
        result["latencyMs"]["total"] = sum(
            int(result["latencyMs"].get(key) or 0)
            for key in ("embedding", "search", "rerank", "generation", "extraction")
        )
        return True

    def _score_prediction(self, sample: dict[str, Any], prediction: str) -> float:
        return max(
            score_answer(answer, prediction, sample["answerFormat"])
            for answer in (sample.get("answers") or [sample["answer"]])
        )

    def _matches_run_filter(self, sample: dict[str, Any], evidence_filter: str) -> bool:
        return matches_evidence_filter(sample, evidence_filter)

    def _summarize_results(self, results: list[dict[str, Any]]) -> dict[str, Any]:
        summary = summarize_results(results)
        summary["primaryMetric"] = self.primary_metric
        summary["primaryScore"] = summary.get("answerAccuracy")
        return summary

    def _raise_if_cancelled(self) -> None:
        if self._cancel.is_set():
            raise BenchmarkCancelled("Benchmark cancellation requested")

    def _register_http_response(self, response: Any) -> None:
        should_close = False
        with self._lock:
            if self._cancel.is_set():
                should_close = True
            else:
                self._active_http_response = response
        if should_close:
            self._close_http_response(response)

    def _clear_http_response(self) -> None:
        with self._lock:
            self._active_http_response = None

    @staticmethod
    def _close_http_response(response: Any) -> None:
        try:
            abort = getattr(response, "abort", None)
            if callable(abort):
                abort()
                return
            # urllib3's close() alone may wait for a pending recv() on Windows.
            # Shutting down this request's own socket wakes iter_lines()
            # immediately and Ollama observes the client disconnect.
            connection = getattr(getattr(response, "raw", None), "_connection", None)
            active_socket = getattr(connection, "sock", None)
            if active_socket is not None:
                try:
                    active_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            response.close()
        except Exception:
            # Cancellation is best-effort and must never turn the cancel
            # endpoint or the benchmark worker into a secondary failure.
            logger.debug("MMLONGBENCH_CANCEL_RESPONSE_CLOSE_FAILED", exc_info=True)

    def _dataset_info(self) -> dict[str, Any]:
        try:
            samples_path, documents_dir = self._find_dataset_paths()
            samples = parse_samples(samples_path)
            dataset_meta = self._read_json(self.dataset_meta_path, {})
            expected_names = {item["docId"] for item in samples}
            actual_names = {path.name for path in documents_dir.glob("*.pdf")}
            missing_names = sorted(expected_names - actual_names)
            return {
                "ready": not missing_names,
                "questions": len(samples),
                "documents": len(actual_names),
                "expectedDocuments": len(expected_names),
                "missingDocuments": len(missing_names),
                "missingDocumentNames": missing_names[:20],
                "answerableQuestions": sum(1 for item in samples if sample_is_answerable(item)),
                "unanswerableQuestions": sum(1 for item in samples if not sample_is_answerable(item)),
                "samplesPath": str(samples_path),
                "documentsPath": str(documents_dir),
                "revision": dataset_meta.get("revision"),
                "samplesRevision": dataset_meta.get("samplesRevision"),
                "pdfFallbackRevision": dataset_meta.get("pdfFallbackRevision"),
                "validatedDocuments": dataset_meta.get("validatedDocuments"),
                "totalPages": dataset_meta.get("totalPages"),
                "downloadedAt": dataset_meta.get("downloadedAt"),
                "message": (
                    f"Download is incomplete: {len(missing_names)} of {len(expected_names)} referenced PDFs are missing"
                    if missing_names
                    else None
                ),
            }
        except Exception as exc:
            return {"ready": False, "questions": 0, "documents": 0, "message": str(exc)}

    def _load_dataset(self) -> tuple[list[dict[str, Any]], Path]:
        samples_path, documents_dir = self._find_dataset_paths()
        return parse_samples(samples_path), documents_dir

    def _find_dataset_paths(self) -> tuple[Path, Path]:
        candidates = list(self.dataset_dir.rglob("samples.json")) if self.dataset_dir.exists() else []
        if not candidates:
            raise FileNotFoundError("samples.json is missing; download MMLongBench-Doc first")
        samples_path = sorted(candidates, key=lambda path: len(path.parts))[0]
        document_candidates = [samples_path.parent / "documents", self.dataset_dir / "data" / "documents", self.dataset_dir / "documents"]
        documents_dir = next((path for path in document_candidates if path.exists()), None)
        if documents_dir is None:
            raise FileNotFoundError("data/documents directory is missing")
        return samples_path, documents_dir

    @staticmethod
    def _document_id(name: str) -> int:
        return 1_500_000_000 + (zlib.crc32(name.encode("utf-8")) % 500_000_000)

    def _safe_run_path(self, run_id: str, suffix: str) -> Path:
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "", run_id)
        if not safe_id or safe_id != run_id:
            raise ValueError("Invalid run id")
        return self.runs_dir / f"{safe_id}{suffix}"

    @staticmethod
    def _read_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _write_json(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            for attempt in range(8):
                try:
                    os.replace(temporary, path)
                    return
                except PermissionError:
                    if attempt == 7:
                        raise
                    sleep(min(0.05 * (2 ** attempt), 0.5))
        finally:
            if temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    logger.debug("MMLONGBENCH_TEMP_CLEANUP_FAILED path=%s", temporary, exc_info=True)

    def _write_run(self, path: Path, run: dict[str, Any]) -> None:
        self._write_json(path, run)
        self._write_json(
            path.with_suffix(".meta.json"),
            {key: run.get(key) for key in ("id", "status", "createdAt", "finishedAt", "config", "environment", "summary")},
        )

    @staticmethod
    def _write_csv(path: Path, results: list[dict[str, Any]]) -> None:
        fields = [
            "id", "docId", "docType", "question", "expectedAnswer", "prediction", "answerScore",
            "evidencePages", "evidenceSources", "retrievedDocuments", "documentHitAtK",
            "retrievedPages", "hitAtK", "recallAtK", "reciprocalRank",
            "citationPages", "evidenceChunkIds", "citationSource", "citationPrecision", "citationRecall", "totalLatencyMs",
        ]
        with path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for row in results:
                writer.writerow({
                    **{key: row.get(key) for key in fields},
                    "evidencePages": json.dumps(row.get("evidencePages", [])),
                    "evidenceSources": json.dumps(row.get("evidenceSources", []), ensure_ascii=False),
                    "retrievedDocuments": json.dumps(row.get("retrievedDocuments", []), ensure_ascii=False),
                    "retrievedPages": json.dumps(row.get("retrievedPages", [])),
                    "citationPages": json.dumps(row.get("citationPages", [])),
                    "evidenceChunkIds": json.dumps(row.get("evidenceChunkIds", []), ensure_ascii=False),
                    "totalLatencyMs": row.get("latencyMs", {}).get("total"),
                })


def parse_samples(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for item in raw:
        answer = stringify_answer(item.get("answer"))
        answers = [stringify_answer(value) for value in parse_list(item.get("answers"))]
        answers = [value for value in answers if value] or [answer]
        evidence_pages = [int(value) for value in parse_list(item.get("evidence_pages"))]
        evidence_page_sets = [
            [int(value) for value in parse_list(page_set)]
            for page_set in parse_list(item.get("evidence_page_sets"))
        ]
        evidence_page_sets = [values for values in evidence_page_sets if values] or ([evidence_pages] if evidence_pages else [])
        rows.append({
            "sampleId": str(item.get("id") or "").strip(),
            "docId": str(item.get("doc_id") or "").strip(),
            "docType": str(item.get("doc_type") or "Unknown"),
            "question": str(item.get("question") or "").strip(),
            "answer": answer,
            "answers": answers,
            "evidencePages": evidence_pages,
            "evidencePageSets": evidence_page_sets,
            "evidenceSources": [str(value) for value in parse_list(item.get("evidence_sources"))],
            "answerFormat": str(item.get("answer_format") or "Str"),
            "goldEvidenceTexts": [str(value).strip() for value in parse_list(item.get("evidence_texts")) if str(value).strip()],
        })
    return [row for row in rows if row["docId"] and row["question"]]


def parse_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    try:
        parsed = ast.literal_eval(str(value))
        return parsed if isinstance(parsed, list) else [parsed]
    except (ValueError, SyntaxError):
        return []


def stringify_answer(value: Any) -> str:
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    return str(value or "").strip()


def same_document_name(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return False
    return Path(str(left)).name.casefold() == Path(str(right)).name.casefold()


def matches_evidence_filter(sample: dict[str, Any], selected: str) -> bool:
    sources = " ".join(sample["evidenceSources"]).lower()
    if selected == "answerable":
        return sample_is_answerable(sample)
    if selected == "unanswerable":
        return not sample_is_answerable(sample)
    if selected == "text":
        return bool(sources) and all(term not in sources for term in ("chart", "figure", "table", "unmapped"))
    if selected == "table":
        return "table" in sources
    if selected == "visual":
        return "chart" in sources or "figure" in sources
    return True


def sample_is_answerable(sample: dict[str, Any]) -> bool:
    answers = sample.get("answers") or [sample.get("answer", "")]
    return any(str(answer).strip().casefold() != UNANSWERABLE.casefold() for answer in answers)


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    answer_scores = [float(row["answerScore"]) for row in results if row.get("answerScore") is not None]
    page_rows = [row for row in results if row.get("evidencePages")]
    answerable = [row for row in results if row.get("answerable")]
    unanswerable = [row for row in results if not row.get("answerable")]
    non_visual = [
        row for row in results
        if all(term not in " ".join(row.get("evidenceSources") or []).lower() for term in ("chart", "figure", "unmapped"))
    ]
    return {
        "questions": len(results),
        "answeredQuestions": len(answer_scores),
        "answerAccuracy": average_or_none(answer_scores),
        "officialF1": official_f1(results),
        "answerableAccuracy": average_or_none([row["answerScore"] for row in answerable if row.get("answerScore") is not None]),
        "unanswerableAccuracy": average_or_none([row["answerScore"] for row in unanswerable if row.get("answerScore") is not None]),
        "pageHitRate": average([1.0 if row.get("hitAtK") else 0.0 for row in page_rows]),
        "documentHitRate": average([
            1.0 if row.get("documentHitAtK") else 0.0
            for row in results if row.get("documentHitAtK") is not None
        ]),
        "meanPageRecall": average([row["recallAtK"] for row in page_rows if row.get("recallAtK") is not None]),
        "meanReciprocalRank": average([row["reciprocalRank"] for row in page_rows if row.get("reciprocalRank") is not None]),
        "meanCitationPrecision": average_or_none([row["citationPrecision"] for row in results if row.get("citationPrecision") is not None]),
        "meanCitationRecall": average_or_none([row["citationRecall"] for row in results if row.get("citationRecall") is not None]),
        "avgLatencyMs": round(average([row.get("latencyMs", {}).get("total", 0) for row in results]), 1),
        "avgGenerationTokens": average_or_none([
            float(row["generationEvalCount"])
            for row in results if row.get("generationEvalCount") is not None
        ]),
        "generationTruncationRate": average_or_none([
            1.0 if row.get("generationTruncated") else 0.0
            for row in results if row.get("generationDoneReason") is not None
        ]),
        "conclusionQuestions": len(non_visual),
        "conclusionAnswerScore": average_or_none([
            row["answerScore"] for row in non_visual if row.get("answerScore") is not None
        ]),
        "conclusionPageHitRate": average_or_none([
            1.0 if row.get("hitAtK") else 0.0 for row in non_visual if row.get("hitAtK") is not None
        ]),
        "byEvidenceSource": group_scores(results, lambda row: row.get("evidenceSources") or ["Unanswerable"]),
        "byDocumentType": group_scores(results, lambda row: [row.get("docType") or "Unknown"]),
        "byAnswerFormat": group_scores(results, lambda row: [row.get("answerFormat") or "Unknown"]),
        "byPromptAnswerFormat": group_scores(results, lambda row: [row.get("promptAnswerFormat") or "Unknown"]),
        "byQueryComplexity": group_scores(results, lambda row: [row.get("queryComplexity") or "fixed"]),
        "byPageScope": group_scores(results, lambda row: ["Cross-page" if row.get("crossPage") else "Single-page"]),
        "avgEffectiveTopK": average_or_none([
            float(row["effectiveTopK"]) for row in results if row.get("effectiveTopK") is not None
        ]),
        "avgEffectiveFinalTopK": average_or_none([
            float(row["effectiveFinalTopK"]) for row in results if row.get("effectiveFinalTopK") is not None
        ]),
    }


def benchmark_output_token_policy(settings: Settings) -> dict[str, int]:
    if configured_llm_uses_ollama(settings):
        short = max(1, int(getattr(settings, "ollama_benchmark_short_max_output_tokens", 64)))
        normal = max(short, int(getattr(settings, "ollama_benchmark_max_output_tokens", 192)))
        listed = max(normal, int(getattr(settings, "ollama_benchmark_list_max_output_tokens", 384)))
        return {"Boolean/Number/Short": short, "Str": normal, "List": listed}
    remote = max(1, int(getattr(settings, "gemini_benchmark_max_output_tokens", 128)))
    return {"Boolean/Number/Short": remote, "Str": remote, "List": remote}


def group_scores(results: list[dict[str, Any]], keys: Callable[[dict[str, Any]], list[str]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in results:
        for key in keys(row):
            groups.setdefault(str(key), []).append(row)
    return [
        {
            "name": name,
            "questions": len(rows),
            "answerAccuracy": average_or_none([row["answerScore"] for row in rows if row.get("answerScore") is not None]),
            "pageHitRate": average_or_none([
                1.0 if row.get("hitAtK") else 0.0
                for row in rows if row.get("hitAtK") is not None
            ]),
        }
        for name, rows in sorted(groups.items())
    ]


def official_f1(results: list[dict[str, Any]]) -> float | None:
    if not any(row.get("answerScore") is not None for row in results):
        return None
    answerable = [row for row in results if row.get("answerable") and row.get("answerScore") is not None]
    predicted_answerable = [row for row in results if row.get("prediction") and str(row["prediction"]).lower() != UNANSWERABLE.lower() and row.get("answerScore") is not None]
    numerator = sum(float(row["answerScore"]) for row in answerable)
    recall = numerator / len(answerable) if answerable else 0.0
    precision = numerator / len(predicted_answerable) if predicted_answerable else 0.0
    return round(2 * recall * precision / (recall + precision), 4) if recall + precision else 0.0


def score_answer(ground_truth: str, prediction: str | None, answer_format: str) -> float:
    prediction = (prediction or "").strip()
    answer_format = answer_format or "Str"
    if answer_format == "Int":
        try:
            return float(int(float(clean(ground_truth))) == int(float(clean(prediction))))
        except (TypeError, ValueError):
            return 0.0
    if answer_format == "Float":
        try:
            gt = float(clean(ground_truth))
            pred = float(clean(prediction))
            return float(any(isclose(candidate, pred, rel_tol=0.01) for candidate in (gt, gt / 100, gt * 100)))
        except (TypeError, ValueError):
            return 0.0
    if answer_format == "List":
        gt_values = sorted(clean(value) for value in parse_list(ground_truth))
        pred_values = sorted(clean(value) for value in parse_list(prediction))
        if len(gt_values) != len(pred_values) or not gt_values:
            return 0.0
        if is_float_value(gt_values[0]) or exact_match_type(gt_values[0]):
            return float("-".join(gt_values) == "-".join(pred_values))
        return round(min(anls(gt, pred) for gt, pred in zip(gt_values, pred_values)), 4)
    gt = clean(ground_truth)
    pred = clean(prediction)
    if exact_match_type(gt):
        return float(gt == pred)
    return round(anls(gt, pred), 4)


def extract_prediction(answer: str, answer_format: str) -> str:
    # Keep evaluation free/local: remove the RAG citation syntax and prefer a labelled final answer.
    value = re.sub(r"\[[^\]]+?,\s*page\s+\d+\]", "", answer, flags=re.IGNORECASE).strip()
    labelled = re.search(r"(?:final answer|answer)\s*:\s*(.+)$", value, flags=re.IGNORECASE | re.DOTALL)
    if labelled:
        value = labelled.group(1).strip()
    if UNANSWERABLE.lower() in value.lower() or "not found in the provided" in value.lower():
        return UNANSWERABLE
    if answer_format == "Boolean":
        match = re.match(r"\s*(yes|no)\b", value, flags=re.IGNORECASE)
        return match.group(1).capitalize() if match else value
    if answer_format in {"Int", "Float"}:
        match = re.search(r"[-+]?\d[\d,]*(?:\.\d+)?%?", value)
        return match.group(0).replace(",", "") if match else value
    if answer_format == "List":
        match = re.search(r"\[[^\]]*\]", value, re.DOTALL)
        return match.group(0) if match else value
    first_line = next((line.strip() for line in value.splitlines() if line.strip()), value)
    return first_line.strip(" -*\"'")


def benchmark_prompt_answer_format(question: str, answer_format: str) -> str:
    """Infer an output constraint from the question without reading gold labels."""
    configured = str(answer_format or "Str")
    if configured != "Str":
        return configured
    if is_list_question(question):
        return "List"
    if is_short_span_question(question):
        return "Short"
    normalized = re.sub(r"\s+", " ", str(question or "")).strip()
    # Alternative questions request one of the named choices, not a polarity.
    # Example from QASPER: "Is this ... established, or something new?"
    if re.search(r"\bor\b", normalized, flags=re.IGNORECASE):
        return configured
    if re.match(
        r"^(?:do|does|did|is|are|was|were|can|could|would|should|has|have|had|will)\b",
        normalized,
        flags=re.IGNORECASE,
    ):
        return "Boolean"
    return configured


def parse_citation_pages(answer: str) -> list[int]:
    return unique([int(value) for value in re.findall(r"\[[^\]]+?,\s*page\s+(\d+)\]", answer, flags=re.IGNORECASE)])


def benchmark_citation_sources(contexts: list[tuple[Any, float]]) -> list[dict[str, Any]]:
    """Build benchmark citations from selected evidence, never from LLM text."""
    sources: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for metadata, _score in contexts:
        key = (int(metadata.documentId), int(metadata.chunkIndex))
        if key in seen:
            continue
        seen.add(key)
        sources.append({
            "evidenceChunkId": f"{key[0]}:{key[1]}",
            "documentId": key[0],
            "documentName": metadata.documentName,
            "pageNumber": metadata.pageNumber,
            "chunkIndex": key[1],
        })
    return sources


def clean(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = re.sub(r"\s*\([^)]*\)", "", text).strip().strip("'\"")
    return text.lstrip("$").rstrip("%").strip()


def exact_match_type(value: str) -> bool:
    return bool(
        "https://" in value
        or value.endswith((".py", ".ipynb"))
        or value.startswith("page")
        or re.fullmatch(r"\d+(?:-\d+|\s\d+)?", value)
        or "a.m." in value
        or "p.m." in value
        or re.fullmatch(r"\d{4}[- ]\d{2}(?:[- ]\d{2})?", value)
        or re.fullmatch(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", value)
    )


def is_float_value(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


def anls(ground_truth: str, prediction: str, threshold: float = 0.5) -> float:
    length = max(len(ground_truth), len(prediction))
    if not length:
        return 1.0
    score = 1.0 - levenshtein(ground_truth, prediction) / length
    return score if score > threshold else 0.0


def levenshtein(left: str, right: str) -> int:
    if len(left) > len(right):
        left, right = right, left
    distances = list(range(len(left) + 1))
    for right_index, right_char in enumerate(right, 1):
        next_distances = [right_index]
        for left_index, left_char in enumerate(left, 1):
            next_distances.append(min(next_distances[-1] + 1, distances[left_index] + 1, distances[left_index - 1] + (left_char != right_char)))
        distances = next_distances
    return distances[-1]


def normalize_mode(value: Any) -> str:
    normalized = str(value or "dense").strip().lower()
    if normalized in {"dense", "dense_rerank", "hybrid_rrf", "hybrid_rerank"}:
        return normalized
    return "dense"


def normalize_context_strategy(value: Any) -> str:
    normalized = str(value or "page").strip().lower()
    return "page"


def normalize_question_scope(value: Any) -> str:
    normalized = str(value or "all").strip().lower()
    if normalized in {"cross_page", "single_page"}:
        return normalized
    return "all"


def sample_matches_question_scope(sample: dict[str, Any], scope: str) -> bool:
    page_sets = [set(pages) for pages in (sample.get("evidencePageSets") or []) if pages]
    # Reliable cross-page means every valid human annotation requires more
    # than one page. On QASPER text-answerable this yields the documented 139 QA.
    reliable_cross_page = bool(page_sets) and all(len(pages) > 1 for pages in page_sets)
    if scope == "cross_page":
        return reliable_cross_page
    if scope == "single_page":
        return not reliable_cross_page
    return True


def metadata_page_numbers(metadata) -> list[int]:
    values = (metadata.extra or {}).get("pageNumbers") if getattr(metadata, "extra", None) else None
    pages: list[int] = []
    for value in values or []:
        try:
            pages.append(int(value))
        except (TypeError, ValueError):
            continue
    if metadata.pageNumber is not None:
        pages.insert(0, int(metadata.pageNumber))
    return unique(pages)


def clamp(value: Any, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, int(value)))


def average(values: list[float]) -> float:
    return round(sum(values) / len(values), 4) if values else 0.0


def average_or_none(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def select_samples(
    samples: list[dict[str, Any]],
    max_questions: int,
    sampling_mode: str,
    sample_seed: int,
) -> list[dict[str, Any]]:
    if max_questions <= 0 or max_questions >= len(samples):
        return list(samples)
    if sampling_mode == "random":
        return random.Random(sample_seed).sample(samples, max_questions)
    return list(samples[:max_questions])


def unique(values: list[Any]) -> list[Any]:
    return list(dict.fromkeys(values))


def elapsed_ms(started: float) -> int:
    return int((perf_counter() - started) * 1000)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
