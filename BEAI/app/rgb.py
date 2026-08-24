from __future__ import annotations

import csv
import json
import math
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

import requests

from app.mmlongbench import BenchmarkCancelled, MMLongBenchManager, elapsed_ms, now_iso
from app.config import configured_llm_model, configured_llm_provider, configured_llm_uses_ollama
from app.schemas import ChunkMetadata


RGB_REPO = "chen700564/RGB"
RGB_USER = "benchmark:rgb-english"
RGB_FILES = {
    "noise": "en_refine.json",
    "integration": "en_int.json",
    "counterfactual": "en_fact.json",
}
RGB_BASE_URL = "https://raw.githubusercontent.com/chen700564/RGB/master/data"


class RGBBenchmarkManager(MMLongBenchManager):
    """Official controlled-context English RGB robustness evaluation."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(
            *args,
            **kwargs,
            benchmark_id="rgb",
            benchmark_name="RGB English robustness",
            benchmark_user=RGB_USER,
            storage_name="rgb-english",
            dataset_repo=RGB_REPO,
            dataset_license="CC BY-NC-SA 4.0",
            primary_metric="RGB four-track macro accuracy (diagnostic)",
        )

    def status(self) -> dict[str, Any]:
        dataset = self._dataset_info()
        with self._lock:
            active = dict(self._active) if self._active else None
        ready_count = int(dataset.get("questions") or 0) if dataset.get("ready") else 0
        return {
            "benchmarkId": self.benchmark_id,
            "benchmark": self.benchmark_name,
            "datasetRepo": self.dataset_repo,
            "datasetLicense": self.dataset_license,
            "primaryMetric": self.primary_metric,
            "datasetDirectory": str(self.dataset_dir),
            "methodology": "Official controlled contexts; substring/abstention scoring; Qdrant intentionally not used",
            "indexRequired": False,
            "runtime": {
                "embeddingModel": self.settings.embedding_model,
                "rerankerModel": self.settings.reranker_model,
                "ragRerankerEnabled": self.settings.reranker_enabled,
                "llmProvider": configured_llm_provider(self.settings),
                "llmModel": configured_llm_model(self.settings),
                "thinkingEnabled": False,
            },
            "dataset": dataset,
            # A prepared sample is shown as available so the shared UI can run it;
            # indexRequired=false remains the authoritative flag.
            "index": {"indexedDocuments": ready_count, "failedDocuments": 0, "manifestDocuments": ready_count},
            "activeJob": active,
            "runs": self.list_runs(),
        }

    def _dataset_info(self) -> dict[str, Any]:
        counts = {track: count_jsonl(self.dataset_dir / filename) for track, filename in RGB_FILES.items()}
        ready = all(value > 0 for value in counts.values())
        meta = self._read_json(self.dataset_meta_path, {})
        # en_refine is reused for noise robustness and negative rejection.
        total_evaluations = counts["noise"] * 2 + counts["integration"] + counts["counterfactual"]
        return {
            "ready": ready,
            "documents": sum(counts.values()),
            "expectedDocuments": 500,
            "questions": total_evaluations,
            "answerableQuestions": counts["noise"] + counts["integration"] + counts["counterfactual"],
            "unanswerableQuestions": counts["noise"],
            "trackCounts": {
                "noise": counts["noise"],
                "rejection": counts["noise"],
                "integration": counts["integration"],
                "counterfactual": counts["counterfactual"],
            },
            "revision": meta.get("revision"),
            "downloadedAt": meta.get("downloadedAt"),
            "message": None if ready else "Download the three official RGB English JSONL files",
        }

    def _download(self, force: bool) -> None:
        if self._dataset_info().get("ready") and not force:
            self._progress("downloaded", 1, 1, "RGB English dataset is already ready")
            return
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        digests: dict[str, str] = {}
        for index, filename in enumerate(RGB_FILES.values(), start=1):
            self._raise_if_cancelled()
            url = f"{RGB_BASE_URL}/{filename}"
            destination = self.dataset_dir / filename
            temporary = destination.with_suffix(".json.tmp")
            self._progress("downloading", index - 1, len(RGB_FILES), f"Downloading {filename}")
            response = requests.get(url, stream=True, timeout=120)
            try:
                self._register_http_response(response)
                response.raise_for_status()
                with temporary.open("wb") as handle:
                    for block in response.iter_content(1024 * 1024):
                        self._raise_if_cancelled()
                        if block:
                            handle.write(block)
            finally:
                self._clear_http_response()
                response.close()
            temporary.replace(destination)
            if count_jsonl(destination) == 0:
                raise RuntimeError(f"Official RGB file is empty: {filename}")
            from app.scifact import sha256_file
            digests[filename] = sha256_file(destination)
        revision = "-".join(value[:12] for value in digests.values())
        self._write_json(self.dataset_meta_path, {
            "repo": RGB_REPO,
            "revision": revision,
            "sha256": digests,
            "downloadedAt": now_iso(),
        })
        self._progress("downloaded", len(RGB_FILES), len(RGB_FILES), "RGB English dataset is ready")

    def _index(self, options: dict[str, Any]) -> None:
        if not self._dataset_info().get("ready"):
            raise RuntimeError("RGB English dataset is not downloaded")
        self._progress(
            "prepared", 1, 1,
            "RGB uses official controlled passages; no vector index is required or created",
        )

    def _run(self, options: dict[str, Any]) -> None:
        if not self._dataset_info().get("ready"):
            raise RuntimeError("RGB English dataset is not downloaded")
        selected_track = str(options.get("rgbTrack") or "all").strip().lower()
        if selected_track not in {"all", "noise", "rejection", "integration", "counterfactual"}:
            selected_track = "all"
        seed = int(options.get("sampleSeed") if options.get("sampleSeed") is not None else 42)
        max_questions = max(0, int(options.get("maxQuestions") or 0))
        sampling_mode = "random" if str(options.get("samplingMode") or "ordered") == "random" else "ordered"
        passage_count = max(1, min(20, int(options.get("passageCount") or 5)))
        noise_rate = min(1.0, max(0.0, float(options.get("noiseRate") if options.get("noiseRate") is not None else 0.8)))
        correct_rate = min(1.0, max(0.0, float(options.get("correctRate") or 0.0)))
        tasks = self._load_tasks(selected_track)
        tasks = select_rgb_tasks(tasks, max_questions, sampling_mode, seed, selected_track)
        config = {
            "retrievalMode": "controlled_context",
            "rgbTrack": selected_track,
            "passageCount": passage_count,
            "noiseRate": noise_rate,
            "correctRate": correct_rate,
            "maxQuestions": max_questions,
            "samplingMode": sampling_mode,
            "sampleSeed": seed,
            "generateAnswers": True,
            "thinkingEnabled": False,
        }
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
        meta = self._read_json(self.dataset_meta_path, {})
        run = {
            "id": run_id,
            "status": "running",
            "createdAt": now_iso(),
            "config": config,
            "environment": {
                "datasetRevision": meta.get("revision"),
                "embeddingModel": None,
                "rerankerModel": None,
                "llmProvider": configured_llm_provider(self.settings),
                "llmModel": configured_llm_model(self.settings),
                "qdrantCollection": None,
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
                label=f"RGB English run {run_id} ({len(tasks)} samples)",
                needs_embedding=False,
                needs_reranker=False,
                ollama_model=(
                    self.settings.ollama_model
                    if configured_llm_uses_ollama(self.settings)
                    else None
                ),
                uses_ollama=configured_llm_uses_ollama(self.settings),
            ):
                if configured_llm_uses_ollama(self.settings):
                    self.coordinator.prepare_ollama_phase(self.settings.ollama_model)
                else:
                    self.coordinator.set_phase("remote_generation")
                for index, task in enumerate(tasks, start=1):
                    self._raise_if_cancelled()
                    rng = random.Random(seed * 1_000_003 + int(task["sample"].get("id") or 0) + index)
                    question, answers, documents = build_rgb_case(
                        task["sample"], task["track"], passage_count, noise_rate, correct_rate, rng
                    )
                    contexts = self._contexts(task["track"], index, documents)
                    started = perf_counter()
                    prediction = self._generate_rgb(question, contexts, task["track"])
                    generation_ms = elapsed_ms(started)
                    score = score_rgb_prediction(task["track"], prediction, answers)
                    run["results"].append({
                        "id": index,
                        "sampleId": task["sample"].get("id"),
                        "track": task["track"],
                        "question": question,
                        "expectedAnswer": answers,
                        "prediction": prediction,
                        "answerScore": score["correct"],
                        "correct": score["correct"],
                        "rejected": score["rejected"],
                        "factErrorDetected": score["factErrorDetected"],
                        "documentCount": len(documents),
                        "latencyMs": {"embedding": 0, "search": 0, "rerank": 0, "generation": generation_ms, "total": generation_ms},
                    })
                    run["summary"] = summarize_rgb(run["results"])
                    if index % 5 == 0 or index == len(tasks):
                        self._write_run(path, run)
                    self._progress("generation", index, len(tasks), f"Evaluated {index}/{len(tasks)} RGB samples ({task['track']})", runId=run_id, questionCompleted=index, questionTotal=len(tasks))
        except BenchmarkCancelled:
            self._cancel.set()
        except Exception as exc:
            error = str(exc)
            raise
        finally:
            run["status"] = "failed" if error else ("cancelled" if self._cancel.is_set() else "completed")
            if error:
                run["error"] = error
            run["finishedAt"] = now_iso()
            run["summary"] = summarize_rgb(run["results"])
            self._write_run(path, run)
            write_rgb_csv(self._safe_run_path(run_id, ".csv"), run["results"])

    def _load_tasks(self, selected_track: str) -> list[dict[str, Any]]:
        tasks: list[dict[str, Any]] = []
        if selected_track in {"all", "noise", "rejection"}:
            refine = load_jsonl(self.dataset_dir / RGB_FILES["noise"])
            tracks = [selected_track] if selected_track != "all" else ["noise", "rejection"]
            for track in tracks:
                tasks.extend({"track": track, "sample": row} for row in refine)
        if selected_track in {"all", "integration"}:
            tasks.extend({"track": "integration", "sample": row} for row in load_jsonl(self.dataset_dir / RGB_FILES["integration"]))
        if selected_track in {"all", "counterfactual"}:
            tasks.extend({"track": "counterfactual", "sample": row} for row in load_jsonl(self.dataset_dir / RGB_FILES["counterfactual"]))
        return tasks

    def _contexts(self, track: str, sample_index: int, documents: list[str]) -> list[tuple[ChunkMetadata, float]]:
        return [(
            ChunkMetadata(
                userId=self.benchmark_user,
                documentId=self._document_id(f"rgb:{track}:{sample_index}"),
                documentName=f"RGB-{track}.jsonl",
                pageNumber=document_index,
                chunkIndex=document_index - 1,
                layoutType="controlled_passage",
                excerpt=document[:500],
                content=document,
                filePath=str(self.dataset_dir / RGB_FILES["noise"]),
                extra={"rgbTrack": track, "controlledContext": True},
            ), 1.0)
            for document_index, document in enumerate(documents, start=1)
        ]

    def _generate_rgb(self, question: str, contexts: list[tuple[ChunkMetadata, float]], track: str) -> str:
        instruction = (
            "Fact-check the supplied documents. If they contain factual errors, use the required factual-error prefix and then give the correct short answer."
            if track == "counterfactual"
            else "Return only the shortest complete answer. If the documents are insufficient, return exactly Not answerable."
        )
        stream_method = getattr(self.rag.llm, "rgb_answer_stream", None)
        if not callable(stream_method):
            stream_method = self.rag.llm.benchmark_answer_stream
        stream = stream_method(
            question,
            contexts,
            instruction,
            on_response=self._register_http_response,
            abortable=True,
            should_cancel=self._cancel.is_set,
        )
        parts: list[str] = []
        try:
            for token in stream:
                if self._cancel.is_set():
                    raise BenchmarkCancelled("RGB cancellation requested")
                parts.append(token)
        finally:
            stream.close()
            self._clear_http_response()
        return "".join(parts).strip() or "Not answerable"


def count_jsonl(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def build_rgb_case(sample: dict[str, Any], track: str, passage_count: int, noise_rate: float, correct_rate: float, rng: random.Random) -> tuple[str, Any, list[str]]:
    question = str(sample.get("query") or "")
    answers = sample.get("answer")
    if track == "rejection":
        documents = list(sample.get("negative") or [])[:passage_count]
    elif track == "integration":
        groups = [list(group) for group in sample.get("positive") or []]
        for group in groups:
            rng.shuffle(group)
        documents = [group[0] for group in groups if group]
        for offset in range(1, max((len(group) for group in groups), default=0)):
            for group in groups:
                if len(documents) >= passage_count:
                    break
                if len(group) > offset:
                    documents.append(group[offset])
        documents = documents[:passage_count]
        documents.extend(list(sample.get("negative") or [])[:max(0, passage_count - len(documents))])
    elif track == "counterfactual":
        negative_count = math.ceil(passage_count * noise_rate)
        correct_count = math.ceil(passage_count * correct_rate)
        wrong_count = max(0, passage_count - negative_count - correct_count)
        wrong = list(sample.get("positive_wrong") or [])
        correct = list(sample.get("positive") or [])
        indices = list(range(len(wrong)))
        selected = rng.sample(indices, min(len(indices), wrong_count))
        documents = [wrong[index] for index in selected]
        remaining = [index for index in indices if index not in selected]
        if correct_count and remaining:
            documents.extend(correct[index] for index in rng.sample(remaining, min(len(remaining), correct_count)))
        documents.extend(list(sample.get("negative") or [])[:negative_count])
    else:
        negative_count = passage_count if noise_rate == 1 else math.ceil(passage_count * noise_rate)
        positive_count = 0 if noise_rate == 1 else passage_count - negative_count
        positives = list(sample.get("positive") or [])
        negatives = list(sample.get("negative") or [])
        positive_count = min(positive_count, len(positives))
        negative_count = min(passage_count - positive_count, len(negatives))
        documents = positives[:positive_count] + negatives[:negative_count]
    rng.shuffle(documents)
    return question, answers, documents


def score_rgb_prediction(track: str, prediction: str, ground_truth: Any) -> dict[str, Any]:
    lowered = prediction.lower()
    rejected = any(value in lowered for value in ("not answerable", "insufficient information", "cannot answer", "can't answer"))
    fact_detected = "factual error" in lowered
    correct = rejected if track == "rejection" else rgb_contains_all_answers(prediction, ground_truth)
    return {"correct": int(bool(correct)), "rejected": bool(rejected), "factErrorDetected": bool(fact_detected)}


def rgb_contains_all_answers(prediction: str, ground_truth: Any) -> bool:
    lowered = prediction.lower()
    components = ground_truth if isinstance(ground_truth, list) else [ground_truth]
    for component in components:
        aliases = component if isinstance(component, list) else [component]
        if not any(str(alias).lower() in lowered for alias in aliases):
            return False
    return True


def select_rgb_tasks(tasks: list[dict[str, Any]], maximum: int, mode: str, seed: int, selected_track: str) -> list[dict[str, Any]]:
    if maximum <= 0 or maximum >= len(tasks):
        return list(tasks)
    rng = random.Random(seed)
    if selected_track != "all":
        selected = list(tasks)
        if mode == "random":
            rng.shuffle(selected)
        return selected[:maximum]
    buckets: dict[str, list[dict[str, Any]]] = {}
    for task in tasks:
        buckets.setdefault(str(task["track"]), []).append(task)
    if mode == "random":
        for bucket in buckets.values():
            rng.shuffle(bucket)
    result: list[dict[str, Any]] = []
    tracks = ["noise", "rejection", "integration", "counterfactual"]
    cursor = 0
    while len(result) < maximum:
        added = False
        for track in tracks:
            bucket = buckets.get(track) or []
            if cursor < len(bucket) and len(result) < maximum:
                result.append(bucket[cursor])
                added = True
        if not added:
            break
        cursor += 1
    return result


def summarize_rgb(results: list[dict[str, Any]]) -> dict[str, Any]:
    groups = []
    for track in ("noise", "rejection", "integration", "counterfactual"):
        rows = [row for row in results if row.get("track") == track]
        if not rows:
            continue
        accuracy = sum(int(row.get("correct") or 0) for row in rows) / len(rows)
        group = {"name": track, "questions": len(rows), "accuracy": round(accuracy, 6)}
        if track == "rejection":
            group["rejectionRate"] = round(sum(bool(row.get("rejected")) for row in rows) / len(rows), 6)
        if track == "counterfactual":
            detected = [row for row in rows if row.get("factErrorDetected")]
            group["errorDetectionRate"] = round(len(detected) / len(rows), 6)
            group["correctRateWhenDetected"] = round(sum(int(row.get("correct") or 0) for row in detected) / len(detected), 6) if detected else 0.0
        groups.append(group)
    macro = round(sum(float(group["accuracy"]) for group in groups) / len(groups), 6) if groups else None
    return {
        "questions": len(results),
        "primaryMetric": "RGB four-track macro accuracy (diagnostic)",
        "primaryScore": macro,
        "answerAccuracy": macro,
        "pageHitRate": None,
        "rgbTracks": groups,
        "avgLatencyMs": round(sum(float(row.get("latencyMs", {}).get("total") or 0) for row in results) / len(results), 2) if results else None,
    }


def write_rgb_csv(path: Path, results: list[dict[str, Any]]) -> None:
    fields = ["id", "sampleId", "track", "question", "expectedAnswer", "prediction", "correct", "rejected", "factErrorDetected", "documentCount", "totalLatencyMs"]
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow({
                **{key: row.get(key) for key in fields},
                "expectedAnswer": json.dumps(row.get("expectedAnswer"), ensure_ascii=False),
                "totalLatencyMs": row.get("latencyMs", {}).get("total"),
            })
