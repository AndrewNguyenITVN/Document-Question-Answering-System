from __future__ import annotations

import json
import math
import re
import textwrap
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import fitz
import numpy as np
import requests
from huggingface_hub import HfApi

from app.mmlongbench import (
    MMLongBenchManager,
    UNANSWERABLE,
    now_iso,
    normalize_question_scope,
    parse_samples,
    sample_matches_question_scope,
    sample_is_answerable,
    select_samples,
    summarize_results,
)
from app.llm import select_question_focused_text
from app.retrieval_pipeline import RetrievalOutcome
from app.schemas import ChunkMetadata
from app.context_selector import select_structured_contexts
from app.query_router import route_query


QASPER_REPO = "allenai/qasper"
QASPER_SPLIT = "validation"
QASPER_USER = "benchmark:qasper"
QASPER_V2_USER = "benchmark:qasper:v2"


class QasperBenchmarkManager(MMLongBenchManager):
    """QASPER validation runner using deterministic text PDFs.

    QASPER distributes structured paper text rather than the original PDF files.
    We therefore render every paper to a stable, paginated PDF and retain a
    paragraph-to-page map. The resulting benchmark exercises the application's
    real PDF/chunk/retrieval/generation path without pretending to measure OCR.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(
            *args,
            **kwargs,
            benchmark_id="qasper",
            benchmark_name="QASPER (validation, text PDF)",
            benchmark_user=QASPER_USER,
            storage_name="qasper",
            dataset_repo=QASPER_REPO,
            dataset_license="CC BY 4.0",
            primary_metric="QASPER token-level F1 (max over annotations)",
        )
    def status(self) -> dict[str, Any]:
        result = super().status()
        result["datasetSplit"] = QASPER_SPLIT
        result["methodology"] = "Official structured full_text rendered locally as deterministic text PDFs"
        result["recommendedSubset"] = "text"
        return result

    def _download(self, force: bool) -> None:
        self._progress("downloading", 0, 100, "Reading QASPER validation split from Hugging Face")
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        documents_dir = self.dataset_dir / "documents"
        documents_dir.mkdir(parents=True, exist_ok=True)
        revision = HfApi().dataset_info(QASPER_REPO).sha
        meta = self._read_json(self.dataset_meta_path, {})
        if not force and meta.get("revision") == revision and self._dataset_info().get("ready"):
            info = self._dataset_info()
            self._progress("downloaded", 100, 100, f"Dataset already ready: {info['documents']} papers, {info['questions']} QA")
            return

        papers = self._download_rows()
        source_path = self.dataset_dir / f"source-{QASPER_SPLIT}.json"
        source_temporary = source_path.with_suffix(".json.tmp")
        source_temporary.write_text(json.dumps(papers, ensure_ascii=False), encoding="utf-8")
        source_temporary.replace(source_path)
        samples: list[dict[str, Any]] = []
        total_pages = 0
        for paper_index, paper in enumerate(papers, start=1):
            self._raise_if_cancelled()
            filename = safe_pdf_name(paper.get("id"), paper_index)
            destination = documents_dir / filename
            paragraph_pages = render_paper_pdf(paper, destination)
            total_pages += max((max(values) for values in paragraph_pages.values() if values), default=0)
            samples.extend(convert_questions(paper, filename, paragraph_pages))
            progress = 45 + int(paper_index / len(papers) * 50)
            self._progress(
                "rendering_pdfs",
                progress,
                100,
                f"Rendered {paper_index}/{len(papers)} QASPER papers",
                currentDocument=filename,
            )

        samples_path = self.dataset_dir / "samples.json"
        temporary = samples_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(samples, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(samples_path)
        parse_samples(samples_path)
        self._write_json(
            self.dataset_meta_path,
            {
                "repo": QASPER_REPO,
                "revision": revision,
                "split": QASPER_SPLIT,
                "sourceFormat": "Hugging Face structured full_text",
                "pdfFormat": "deterministic text-only PDF generated locally",
                "validatedDocuments": len(papers),
                "totalPages": total_pages,
                "downloadedAt": now_iso(),
            },
        )
        self._progress("downloaded", 100, 100, f"Prepared {len(papers)} papers and {len(samples)} QA")

    def _download_rows(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        offset = 0
        total: int | None = None
        while total is None or offset < total:
            self._raise_if_cancelled()
            response = requests.get(
                "https://datasets-server.huggingface.co/rows",
                params={
                    "dataset": QASPER_REPO,
                    "config": "qasper",
                    "split": QASPER_SPLIT,
                    "offset": offset,
                    "length": 100,
                },
                timeout=90,
            )
            try:
                self._register_http_response(response)
                response.raise_for_status()
                payload = response.json()
            finally:
                self._clear_http_response()
                response.close()
            total = int(payload.get("num_rows_total") or 0)
            batch = [entry.get("row", {}) for entry in payload.get("rows", [])]
            if not batch:
                break
            rows.extend(batch)
            offset += len(batch)
            progress = int(min(offset, total) / max(total, 1) * 40)
            self._progress("downloading", progress, 100, f"Downloaded {min(offset, total)}/{total} papers")
        if total is None or len(rows) != total:
            raise RuntimeError(f"Expected {total or '?'} QASPER papers but received {len(rows)}")
        return rows

    def _score_prediction(self, sample: dict[str, Any], prediction: str) -> float:
        return max(qasper_token_f1(prediction, answer) for answer in (sample.get("answers") or [sample["answer"]]))

    def _matches_run_filter(self, sample: dict[str, Any], evidence_filter: str) -> bool:
        matches = super()._matches_run_filter(sample, evidence_filter)
        # The thesis primary population is text-answerable QASPER. QASPER also
        # contains unanswerable annotations carrying text-like metadata; those
        # remain available through the explicit "all"/"unanswerable" filters.
        if evidence_filter == "text":
            return matches and sample_is_answerable(sample)
        return matches

    def _load_dataset(self) -> tuple[list[dict[str, Any]], Path]:
        samples, documents_dir = super()._load_dataset()
        evidence_by_id = self._gold_evidence_map()
        for sample in samples:
            if not sample.get("goldEvidenceTexts"):
                sample["goldEvidenceTexts"] = evidence_by_id.get(sample.get("sampleId", ""), [])
        return samples, documents_dir

    def _gold_evidence_map(self) -> dict[str, list[str]]:
        cached = getattr(self, "_cached_gold_evidence", None)
        if cached is not None:
            return cached
        source_path = self.dataset_dir / f"source-{QASPER_SPLIT}.json"
        if not source_path.exists():
            return {}
        papers = json.loads(source_path.read_text(encoding="utf-8"))
        result: dict[str, list[str]] = {}
        for paper in papers:
            qas = paper.get("qas") or {}
            ids = qas.get("question_id") or []
            groups = qas.get("answers") or []
            for index, question_id in enumerate(ids):
                group = groups[index] if index < len(groups) else {}
                result[str(question_id)] = qasper_evidence_texts(group.get("answer") or [])
        self._cached_gold_evidence = result
        return result

    def _generation_contexts(
        self,
        sample: dict[str, Any],
        retrieved_contexts: list[tuple[Any, float]],
        config: dict[str, Any],
    ) -> list[tuple[Any, float]]:
        if config.get("contextMode") != "gold_evidence":
            return retrieved_contexts
        evidence_texts = [str(value).strip() for value in sample.get("goldEvidenceTexts") or [] if str(value).strip()]
        if not evidence_texts:
            if sample_is_answerable(sample):
                raise RuntimeError(f"Gold evidence is missing for QASPER sample {sample.get('sampleId') or sample['question']}")
            return []

        pages = sample.get("evidencePages") or [None]
        contexts: list[tuple[ChunkMetadata, float]] = []
        oracle_index = 0
        for evidence_index, evidence in enumerate(evidence_texts):
            page_number = pages[min(evidence_index, len(pages) - 1)]
            for fragment in split_oracle_evidence(evidence):
                contexts.append((ChunkMetadata(
                    userId=self.benchmark_user,
                    documentId=self._document_id(sample["docId"]),
                    documentName=sample["docId"],
                    pageNumber=page_number,
                    chunkIndex=2_000_000 + oracle_index,
                    layoutType="gold_evidence",
                    excerpt=fragment[:500],
                    content=fragment,
                    filePath=str(self.dataset_dir / "documents" / sample["docId"]),
                    sectionTitle="QASPER gold evidence",
                    extra={"oracle": True, "evidenceIndex": evidence_index},
                ), 1.0))
                oracle_index += 1
        return contexts

    def _retrieve_question(
        self,
        sample: dict[str, Any],
        document_ids: list[int],
        config: dict[str, Any],
    ) -> tuple[dict[str, Any], list[tuple[Any, float]]]:
        result, contexts = super()._retrieve_question(sample, document_ids, config)
        result.update(evidence_context_metrics(
            sample.get("goldEvidenceTexts") or [],
            contexts,
            sample["question"],
            self.settings.context_chunk_max_chars,
        ))
        return result, contexts

    def _summarize_results(self, results: list[dict[str, Any]]) -> dict[str, Any]:
        summary = summarize_results(results)
        scores = [float(row["answerScore"]) for row in results if row.get("answerScore") is not None]
        token_f1 = round(sum(scores) / len(scores), 4) if scores else None
        summary.update(
            primaryMetric=self.primary_metric,
            primaryScore=token_f1,
            qasperTokenF1=token_f1,
            # Keep this compatibility field for the existing report table.
            officialF1=token_f1,
            meanEvidenceTokenRecall=average_metric(results, "evidenceTokenRecall"),
            meanPromptEvidenceTokenRecall=average_metric(results, "promptEvidenceTokenRecall"),
            evidenceParagraphHitRate=average_metric(results, "evidenceParagraphHit"),
            meanTruncationLoss=average_metric(results, "evidenceTruncationLoss"),
        )
        return summary


class QasperV2BenchmarkManager(QasperBenchmarkManager):
    """Isolated paragraph/section index with parent-child context selection."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        storage_root = (self.settings.ai_storage_dir / "benchmarks").resolve()
        self.benchmark_id = "qasper-v2"
        self.benchmark_name = "QASPER v2 paragraph/section"
        self.benchmark_user = QASPER_V2_USER
        self.root = storage_root / "qasper-v2"
        self.dataset_dir = storage_root / "qasper" / "dataset"
        self.runs_dir = self.root / "runs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "manifest.json"
        self.dataset_meta_path = storage_root / "qasper" / "dataset-meta.json"

    def status(self) -> dict[str, Any]:
        result = super().status()
        manifest = self._read_json(self.manifest_path, {})
        cohort_documents = set(manifest.get("cohortDocuments") or [])
        if cohort_documents:
            cohort_rows = [
                row for name, row in (manifest.get("documents") or {}).items()
                if name in cohort_documents
            ]
            result["index"] = {
                "indexedDocuments": sum(row.get("status") == "indexed" for row in cohort_rows),
                "failedDocuments": sum(row.get("status") == "failed" for row in cohort_rows),
                "manifestDocuments": len(cohort_rows),
            }
            result["cohortDocuments"] = len(cohort_documents)
        result["indexVersion"] = "paragraph_section_v2"
        result["structureAudit"] = manifest.get("audit") or {}
        result["baselineSuite"] = "qasper"
        return result

    def _download(self, force: bool) -> None:
        if not self._dataset_info().get("ready"):
            raise RuntimeError("Download the shared QASPER dataset from the baseline suite first")
        self._progress("downloaded", 100, 100, "QASPER v2 reuses the verified baseline dataset")

    def _index(self, options: dict[str, Any]) -> None:
        source_path = self.dataset_dir / f"source-{QASPER_SPLIT}.json"
        if not source_path.exists():
            raise RuntimeError("QASPER structured source is missing; download the baseline dataset first")
        papers = json.loads(source_path.read_text(encoding="utf-8"))
        index_question_scope = normalize_question_scope(options.get("questionScope"))
        index_max_questions = max(0, int(options.get("maxQuestions") or 0))
        if index_question_scope != "all" and index_max_questions:
            samples, _documents_dir = self._load_dataset()
            scoped_samples = [
                sample for sample in samples
                if self._matches_run_filter(sample, "text")
                and sample_matches_question_scope(sample, index_question_scope)
            ]
            selected = select_samples(
                scoped_samples,
                index_max_questions,
                "random" if str(options.get("samplingMode") or "random").lower() == "random" else "ordered",
                int(options.get("sampleSeed") if options.get("sampleSeed") is not None else 42),
            )
            selected_documents = {sample["docId"] for sample in selected}
            papers = [
                paper for paper_index, paper in enumerate(papers, start=1)
                if safe_pdf_name(paper.get("id"), paper_index) in selected_documents
            ]
        max_documents = max(0, int(options.get("maxDocuments") or 0))
        if max_documents:
            papers = papers[:max_documents]
        force = bool(options.get("force", False))
        manifest = self._read_json(self.manifest_path, {
            "benchmarkUser": self.benchmark_user,
            "indexVersion": "paragraph_section_v2",
            "documents": {},
        })
        manifest.setdefault("documents", {})
        manifest["cohortDocuments"] = [
            safe_pdf_name(paper.get("id"), paper_index)
            for paper_index, paper in enumerate(papers, start=1)
        ]
        manifest["updatedAt"] = now_iso()
        self._write_json(self.manifest_path, manifest)
        totals = {"chunks": 0, "sectionChunks": 0, "parents": 0, "documents": 0}
        pending: list[tuple[int, str, int, list[ChunkMetadata], int]] = []
        pending_chunks = 0

        def flush_pending() -> None:
            nonlocal pending_chunks
            if not pending:
                return
            self._raise_if_cancelled()
            texts = [chunk.content or "" for _i, _n, _d, chunks, _p in pending for chunk in chunks]
            self._progress(
                "indexing",
                pending[0][0] - 1,
                len(papers),
                f"Embedding {len(texts)} paragraph windows from {len(pending)} papers",
            )
            vectors = self.embeddings.encode(texts)
            offset = 0
            for paper_index, name, document_id, chunks, parent_count in pending:
                self._raise_if_cancelled()
                document_vectors = vectors[offset:offset + len(chunks)]
                offset += len(chunks)
                try:
                    self.store.add_document(document_vectors, chunks, replace_existing=True)
                    section_chunks = sum(bool(chunk.sectionKey) for chunk in chunks)
                    manifest["documents"][name] = {
                        "documentId": document_id,
                        "status": "indexed",
                        "chunks": len(chunks),
                        "sectionChunks": section_chunks,
                        "parents": parent_count,
                        "updatedAt": now_iso(),
                    }
                    totals["chunks"] += len(chunks)
                    totals["sectionChunks"] += section_chunks
                    totals["parents"] += parent_count
                    totals["documents"] += 1
                except Exception as exc:
                    manifest["documents"][name] = {
                        "documentId": document_id,
                        "status": "failed",
                        "error": str(exc),
                        "updatedAt": now_iso(),
                    }
                manifest["updatedAt"] = now_iso()
                manifest["audit"] = structure_audit(totals)
                self._write_json(self.manifest_path, manifest)
                self._progress(
                    "indexing", paper_index, len(papers), f"Indexed {paper_index}/{len(papers)} papers"
                )
            pending.clear()
            pending_chunks = 0

        with self.coordinator.acquire(
            "indexing",
            label=f"{self.benchmark_name} indexing ({len(papers)} papers)",
            needs_embedding=True,
        ):
            for paper_index, paper in enumerate(papers, start=1):
                self._raise_if_cancelled()
                name = safe_pdf_name(paper.get("id"), paper_index)
                existing = manifest["documents"].get(name, {})
                if existing.get("status") == "indexed" and not force:
                    totals["chunks"] += int(existing.get("chunks") or 0)
                    totals["sectionChunks"] += int(existing.get("sectionChunks") or 0)
                    totals["parents"] += int(existing.get("parents") or 0)
                    totals["documents"] += 1
                    self._progress("indexing", paper_index, len(papers), f"Skipped indexed paper {name}")
                    continue
                document_id = self._document_id(name)
                file_path = self.dataset_dir / "documents" / name
                self._progress(
                    "indexing", paper_index - 1, len(papers), f"Building paragraph index {name}", currentDocument=name
                )
                try:
                    chunks, parent_count = build_qasper_v2_chunks(
                        paper, name, document_id, self.benchmark_user, file_path
                    )
                    if not chunks:
                        raise RuntimeError("No paragraph chunks were produced")
                    pending.append((paper_index, name, document_id, chunks, parent_count))
                    pending_chunks += len(chunks)
                    if pending_chunks >= 384:
                        flush_pending()
                except Exception as exc:
                    manifest["documents"][name] = {
                        "documentId": document_id,
                        "status": "failed",
                        "error": str(exc),
                        "updatedAt": now_iso(),
                    }
                    manifest["updatedAt"] = now_iso()
                    manifest["audit"] = structure_audit(totals)
                    self._write_json(self.manifest_path, manifest)
            flush_pending()
            # A fully cached cohort has no pending embedding batch. Persist the
            # recomputed cohort audit as well, otherwise status shows totals
            # from the previous (possibly smaller) cohort.
            manifest["updatedAt"] = now_iso()
            manifest["audit"] = structure_audit(totals)
            self._write_json(self.manifest_path, manifest)

    def _retrieve_outcome(
        self,
        sample: dict[str, Any],
        document_ids: list[int],
        config: dict[str, Any],
        query,
    ) -> RetrievalOutcome:
        # Retrieve more child windows first, then collapse them to paragraph parents.
        raw = self.rag.retrieve_evidence(
            question=sample["question"],
            query_embedding=query,
            user_id=self.benchmark_user,
            document_ids=document_ids,
            candidate_k=max(config["topK"], config["finalTopK"]),
            final_k=max(config["topK"], config["finalTopK"]),
            retrieval_mode=config["retrievalMode"],
            context_strategy="page",
            adaptive_routing=False,
        )
        plan = route_query(sample["question"], config["topK"], config["finalTopK"])
        selection = select_structured_contexts(
            raw.ranked,
            config["finalTopK"],
            intent=plan.intent,
        )
        ranked = selection.ranked
        raw.ranked = ranked
        raw.rank_mode = f"{raw.rank_mode}:paragraph_section_v2:parent_dedup"
        raw.query_complexity = plan.intent
        raw.effective_candidate_k = config["topK"]
        raw.effective_final_k = len(ranked)
        raw.structure_version = "paragraph_section_v2"
        raw.collapsed_children = selection.collapsed_children
        raw.removed_duplicates = selection.removed_duplicates
        raw.distinct_sections = selection.distinct_sections
        return raw


def structure_audit(totals: dict[str, int]) -> dict[str, Any]:
    chunks = int(totals.get("chunks") or 0)
    section_chunks = int(totals.get("sectionChunks") or 0)
    return {
        **totals,
        "sectionCoverage": round(section_chunks / chunks, 4) if chunks else 0.0,
        "headingContinuity": "structured_source_single_pass",
    }


def build_qasper_v2_chunks(
    paper: dict[str, Any],
    document_name: str,
    document_id: int,
    user_id: str,
    file_path: Path,
) -> tuple[list[ChunkMetadata], int]:
    parents, _children = build_qasper_paragraph_index(
        paper, document_name, document_id, user_id, file_path
    )
    chunks: list[ChunkMetadata] = []
    chunk_index = 0
    for parent_index, parent in enumerate(parents):
        windows = split_child_windows(parent.content or "")
        for child_index, child_text in enumerate(windows):
            chunks.append(parent.model_copy(update={
                "chunkIndex": chunk_index,
                "layoutType": "paragraph_child",
                "excerpt": child_text[:500],
                "content": child_text,
                "extra": {
                    **(parent.extra or {}),
                    "parentIndex": parent_index,
                    "childIndex": child_index,
                    "parentContent": parent.content or "",
                    "benchmarkContext": "paragraph_section_v2",
                },
            }))
            chunk_index += 1
    return chunks, len(parents)


def build_qasper_paragraph_index(
    paper: dict[str, Any],
    document_name: str,
    document_id: int,
    user_id: str,
    file_path: Path,
) -> tuple[list[ChunkMetadata], list[dict[str, Any]]]:
    """Recreate the deterministic PDF pagination and retain paragraph parents."""
    line_number = 0
    page_number = 0
    max_lines = 54
    parents: list[ChunkMetadata] = []

    def place(text: str, *, prefix: str = "", blank_after: bool = False) -> list[int]:
        nonlocal line_number, page_number
        wrapped = textwrap.wrap(
            ascii_pdf_text(f"{prefix}{text}"),
            width=105,
            replace_whitespace=True,
            drop_whitespace=True,
        ) or [""]
        pages: list[int] = []
        for _index, _line in enumerate(wrapped):
            if page_number == 0 or line_number >= max_lines:
                page_number += 1
                line_number = 0
            pages.append(page_number)
            line_number += 1
        if blank_after:
            line_number += 1
        return unique_values(pages)

    place(str(paper.get("title") or "Untitled paper"), prefix="TITLE: ", blank_after=True)
    abstract = str(paper.get("abstract") or "").strip()
    if abstract:
        place("ABSTRACT")
        pages = place(abstract, blank_after=True)
        parents.append(paragraph_metadata(
            user_id, document_id, document_name, file_path, len(parents),
            abstract, pages, "Abstract", ["Abstract"], "abstract", "0",
        ))

    full_text = paper.get("full_text") or {}
    sections = full_text.get("section_name") or []
    paragraphs_by_section = full_text.get("paragraphs") or []
    heading_numbers: dict[tuple[str, ...], str] = {}
    sibling_counts: dict[tuple[str, ...], int] = {}
    for section_index, paragraphs in enumerate(paragraphs_by_section):
        section = str(
            sections[section_index]
            if section_index < len(sections)
            else f"Section {section_index + 1}"
        )
        heading_path = qasper_heading_path(section)
        parent_path = tuple(heading_path[:-1])
        sibling_counts[parent_path] = sibling_counts.get(parent_path, 0) + 1
        parent_number = heading_numbers.get(parent_path, "")
        section_number = ".".join(filter(None, (parent_number, str(sibling_counts[parent_path]))))
        heading_numbers[tuple(heading_path)] = section_number
        section_key = qasper_section_key(heading_path)
        place(section, prefix="SECTION: ", blank_after=True)
        for paragraph in paragraphs or []:
            value = str(paragraph or "").strip()
            if not value:
                continue
            pages = place(value, blank_after=True)
            parents.append(paragraph_metadata(
                user_id, document_id, document_name, file_path, len(parents),
                value, pages, heading_path[-1], heading_path, section_key, section_number,
            ))

    children: list[dict[str, Any]] = []
    for parent_index, parent in enumerate(parents):
        for child_text in split_child_windows(parent.content or ""):
            children.append({
                "parentIndex": parent_index,
                "text": child_text,
                "tokens": retrieval_tokens(child_text),
            })
    return parents, children


def paragraph_metadata(
    user_id: str,
    document_id: int,
    document_name: str,
    file_path: Path,
    parent_index: int,
    content: str,
    page_numbers: list[int],
    section: str,
    heading_path: list[str],
    section_key: str,
    section_number: str,
) -> ChunkMetadata:
    page_number = page_numbers[0] if page_numbers else None
    return ChunkMetadata(
        userId=user_id,
        documentId=document_id,
        documentName=document_name,
        pageNumber=page_number,
        chunkIndex=3_000_000 + parent_index,
        layoutType="paragraph_parent",
        excerpt=content[:500],
        content=content,
        filePath=str(file_path),
        sectionNumber=section_number,
        sectionTitle=section,
        headingPath=heading_path,
        sectionKey=section_key,
        sectionChunkIndex=parent_index,
        extra={
            "parentIndex": parent_index,
            "pageNumbers": page_numbers,
            "benchmarkContext": "parent_child",
        },
    )


def qasper_heading_path(section: str) -> list[str]:
    path = [part.strip().rstrip(".") for part in str(section or "").split(":::")]
    return [part for part in path if part] or ["Untitled section"]


def qasper_section_key(heading_path: list[str]) -> str:
    normalized = " / ".join(heading_path).casefold()
    normalized = unicodedata.normalize("NFKD", normalized)
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", normalized).strip("-") or "untitled-section"


def split_child_windows(text: str, max_words: int = 220, overlap: int = 40) -> list[str]:
    words = str(text or "").split()
    if not words:
        return []
    if len(words) <= max_words:
        return [" ".join(words)]
    windows: list[str] = []
    start = 0
    step = max(1, max_words - overlap)
    while start < len(words):
        windows.append(" ".join(words[start:start + max_words]))
        if start + max_words >= len(words):
            break
        start += step
    return windows


def retrieve_paragraph_contexts(
    index: dict[str, Any],
    query_embedding: np.ndarray,
    question: str,
    *,
    top_k: int,
    final_k: int,
    hybrid: bool,
    select_evidence: bool,
) -> list[tuple[ChunkMetadata, float]]:
    children = index["children"]
    parents: list[ChunkMetadata] = index["parents"]
    embeddings: np.ndarray = index["embeddings"]
    if not children:
        return []
    dense_scores = embeddings @ np.asarray(query_embedding, dtype="float32")
    dense_order = list(np.argsort(-dense_scores))
    if hybrid:
        lexical_scores = bm25_scores(children, retrieval_tokens(question))
        lexical_order = sorted(range(len(children)), key=lambda idx: (-lexical_scores[idx], idx))
        dense_rank = {child: rank for rank, child in enumerate(dense_order, start=1)}
        lexical_rank = {child: rank for rank, child in enumerate(lexical_order, start=1)}
        child_scores = [
            0.45 / (60 + dense_rank[index]) + 0.55 / (60 + lexical_rank[index])
            for index in range(len(children))
        ]
        child_order = sorted(range(len(children)), key=lambda idx: (-child_scores[idx], idx))
    else:
        child_scores = [float(value) for value in dense_scores]
        child_order = dense_order

    parent_scores: dict[int, float] = {}
    for child_index in child_order[:max(top_k, final_k)]:
        parent_index = int(children[child_index]["parentIndex"])
        parent_scores[parent_index] = max(
            parent_scores.get(parent_index, float("-inf")), float(child_scores[child_index])
        )
    ranked_parents = sorted(parent_scores, key=lambda idx: (-parent_scores[idx], idx))[:final_k]
    contexts: list[tuple[ChunkMetadata, float]] = []
    seen: set[str] = set()
    for parent_index in ranked_parents:
        metadata = parents[parent_index]
        normalized = normalize_evidence(metadata.content or "")
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        if select_evidence:
            selected = select_evidence_sentences(metadata.content or "", question)
            metadata = metadata.model_copy(update={
                "content": selected,
                "excerpt": selected[:500],
                "layoutType": "paragraph_evidence",
                "extra": {**(metadata.extra or {}), "evidenceSelected": True},
            })
        contexts.append((metadata, parent_scores[parent_index]))
    return contexts


def bm25_scores(children: list[dict[str, Any]], query_tokens: list[str]) -> list[float]:
    if not children or not query_tokens:
        return [0.0] * len(children)
    documents = [child["tokens"] for child in children]
    average_length = sum(len(tokens) for tokens in documents) / max(len(documents), 1)
    document_frequency = Counter()
    for tokens in documents:
        document_frequency.update(set(tokens))
    scores: list[float] = []
    for tokens in documents:
        counts = Counter(tokens)
        score = 0.0
        for term in set(query_tokens):
            frequency = counts.get(term, 0)
            if not frequency:
                continue
            df = document_frequency.get(term, 0)
            inverse = math.log(1 + (len(documents) - df + 0.5) / (df + 0.5))
            denominator = frequency + 1.5 * (1 - 0.75 + 0.75 * len(tokens) / max(average_length, 1))
            score += inverse * frequency * 2.5 / denominator
        scores.append(score)
    return scores


def select_evidence_sentences(text: str, question: str, max_chars: int = 2000) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= max_chars:
        return value
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\s*\n\s*", value) if part.strip()]
    if len(sentences) <= 2:
        return value[:max_chars].rsplit(" ", 1)[0]
    query = set(retrieval_tokens(question))
    scored = []
    for index, sentence in enumerate(sentences):
        tokens = retrieval_tokens(sentence)
        overlap = sum(1 for token in set(tokens) if token in query)
        scored.append((overlap / max(len(query), 1), index))
    best = [index for _score, index in sorted(scored, key=lambda item: (-item[0], item[1]))[:4]]
    selected_indices = sorted({neighbor for index in best for neighbor in (index - 1, index, index + 1) if 0 <= neighbor < len(sentences)})
    selected = " ".join(sentences[index] for index in selected_indices)
    return selected[:max_chars].rsplit(" ", 1)[0].strip()


def select_page_contexts(
    contexts: list[tuple[ChunkMetadata, float]],
    question: str,
    max_chars: int,
) -> list[tuple[ChunkMetadata, float]]:
    selected_contexts: list[tuple[ChunkMetadata, float]] = []
    seen: set[str] = set()
    for metadata, score in contexts:
        selected = select_evidence_sentences(
            metadata.content or metadata.excerpt or "", question, max_chars
        )
        normalized = normalize_evidence(selected)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        selected_contexts.append((metadata.model_copy(update={
            "content": selected,
            "excerpt": selected[:500],
            "extra": {**(metadata.extra or {}), "evidenceSelected": True},
        }), score))
    return selected_contexts


def evidence_context_metrics(
    evidence_texts: list[str],
    contexts: list[tuple[Any, float]],
    question: str,
    prompt_limit: int,
) -> dict[str, Any]:
    evidence = [text for text in evidence_texts if str(text).strip()]
    if not evidence:
        return {
            "evidenceTokenRecall": None,
            "promptEvidenceTokenRecall": None,
            "evidenceParagraphHit": None,
            "evidenceTruncationLoss": None,
        }
    full_text = " ".join(str(meta.content or meta.excerpt or "") for meta, _score in contexts)
    prompt_text = " ".join(
        select_question_focused_text(meta.content or meta.excerpt or "", question, prompt_limit)
        for meta, _score in contexts
    )
    full_recalls = [token_recall(text, full_text) for text in evidence]
    prompt_recalls = [token_recall(text, prompt_text) for text in evidence]
    full_recall = max(full_recalls, default=0.0)
    prompt_recall = max(prompt_recalls, default=0.0)
    normalized_context = normalize_evidence(full_text)
    paragraph_hit = any(
        normalize_evidence(text) in normalized_context
        for text in evidence if normalize_evidence(text)
    )
    return {
        "evidenceTokenRecall": round(full_recall, 4),
        "promptEvidenceTokenRecall": round(prompt_recall, 4),
        "evidenceParagraphHit": float(paragraph_hit),
        "evidenceTruncationLoss": round(max(0.0, full_recall - prompt_recall), 4),
    }


def token_recall(reference: str, candidate: str) -> float:
    reference_counts = Counter(retrieval_tokens(reference))
    candidate_counts = Counter(retrieval_tokens(candidate))
    if not reference_counts:
        return 0.0
    overlap = sum(min(count, candidate_counts.get(token, 0)) for token, count in reference_counts.items())
    return overlap / sum(reference_counts.values())


def retrieval_tokens(text: str) -> list[str]:
    stop_words = {
        "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does", "for",
        "from", "has", "have", "how", "in", "is", "it", "of", "on", "or", "that", "the",
        "their", "they", "this", "to", "was", "were", "what", "when", "where", "which", "who",
        "why", "with",
    }
    return [token for token in re.findall(r"[a-z0-9]+", str(text or "").casefold()) if token not in stop_words]


def unique_values(values: list[Any]) -> list[Any]:
    return list(dict.fromkeys(value for value in values if value is not None))


def average_metric(results: list[dict[str, Any]], key: str) -> float | None:
    values = [float(row[key]) for row in results if row.get(key) is not None]
    return round(sum(values) / len(values), 4) if values else None


def render_paper_pdf(paper: dict[str, Any], destination: Path) -> dict[str, list[int]]:
    document = fitz.open()
    page: fitz.Page | None = None
    line_number = 0
    paragraph_pages: dict[str, list[int]] = {}
    max_lines = 54

    def new_page() -> None:
        nonlocal page, line_number
        page = document.new_page(width=595, height=842)
        line_number = 0

    def write_lines(text: str, *, prefix: str = "", blank_after: bool = False) -> list[int]:
        nonlocal line_number, page
        clean_text = ascii_pdf_text(text)
        wrapped = textwrap.wrap(clean_text, width=105, replace_whitespace=True, drop_whitespace=True) or [""]
        pages: list[int] = []
        for idx, line in enumerate(wrapped):
            if page is None or line_number >= max_lines:
                new_page()
            assert page is not None
            page_number = document.page_count
            pages.append(page_number)
            shown = (prefix if idx == 0 else "") + line
            page.insert_text((42, 42 + line_number * 14), shown[:115], fontsize=9, fontname="helv")
            line_number += 1
        if blank_after:
            line_number += 1
        return sorted(set(pages))

    write_lines(str(paper.get("title") or "Untitled paper"), prefix="TITLE: ", blank_after=True)
    abstract = str(paper.get("abstract") or "").strip()
    if abstract:
        write_lines("ABSTRACT", blank_after=False)
        paragraph_pages[normalize_evidence(abstract)] = write_lines(abstract, blank_after=True)

    full_text = paper.get("full_text") or {}
    sections = full_text.get("section_name") or []
    paragraphs_by_section = full_text.get("paragraphs") or []
    for section_index, paragraphs in enumerate(paragraphs_by_section):
        section = str(sections[section_index] if section_index < len(sections) else f"Section {section_index + 1}")
        write_lines(section, prefix="SECTION: ", blank_after=True)
        for paragraph in paragraphs or []:
            value = str(paragraph or "").strip()
            if not value:
                continue
            pages = write_lines(value, blank_after=True)
            paragraph_pages[normalize_evidence(value)] = pages

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.stem}.tmp.pdf")
    document.set_metadata({"title": str(paper.get("title") or ""), "subject": "QASPER text-only benchmark"})
    document.save(temporary, garbage=4, deflate=True)
    document.close()
    temporary.replace(destination)
    return paragraph_pages


def convert_questions(paper: dict[str, Any], filename: str, paragraph_pages: dict[str, list[int]]) -> list[dict[str, Any]]:
    qas = paper.get("qas") or {}
    questions = qas.get("question") or []
    question_ids = qas.get("question_id") or []
    answer_groups = qas.get("answers") or []
    rows: list[dict[str, Any]] = []
    for index, question in enumerate(questions):
        group = answer_groups[index] if index < len(answer_groups) else {}
        annotations = group.get("answer") or []
        answers: list[str] = []
        page_sets: list[list[int]] = []
        has_float_evidence = False
        for annotation in annotations:
            answers.append(qasper_answer(annotation))
            evidence = [str(value) for value in annotation.get("evidence") or []]
            has_float = any("FLOAT SELECTED" in value.upper() for value in evidence)
            has_float_evidence = has_float_evidence or has_float
            pages: set[int] = set()
            for value in evidence:
                if "FLOAT SELECTED" in value.upper():
                    continue
                pages.update(match_evidence_pages(value, paragraph_pages))
            if pages:
                page_sets.append(sorted(pages))
        answers = list(dict.fromkeys(value for value in answers if value)) or [UNANSWERABLE]
        page_sets = unique_page_sets(page_sets)
        answerable = any(value.casefold() != UNANSWERABLE.casefold() for value in answers)
        if has_float_evidence:
            sources = ["QASPER Figure/Table"]
        elif page_sets:
            sources = ["QASPER Text"]
        elif answerable:
            sources = ["QASPER Unmapped Evidence"]
        else:
            sources = ["Unanswerable"]
        rows.append(
            {
                "id": str(question_ids[index] if index < len(question_ids) else f"{paper.get('id')}-{index}"),
                "doc_id": filename,
                "doc_type": "Scientific paper",
                "question": str(question),
                "answer": answers[0],
                "answers": answers,
                "answer_format": "Str",
                "evidence_pages": page_sets[0] if page_sets else [],
                "evidence_page_sets": page_sets,
                "evidence_sources": sources,
                "evidence_texts": qasper_evidence_texts(annotations),
            }
        )
    return rows


def qasper_answer(annotation: dict[str, Any]) -> str:
    if annotation.get("unanswerable"):
        return UNANSWERABLE
    yes_no = annotation.get("yes_no")
    if yes_no is not None:
        return "Yes" if bool(yes_no) else "No"
    free_form = str(annotation.get("free_form_answer") or "").strip()
    if free_form:
        return free_form
    spans = [str(value).strip() for value in annotation.get("extractive_spans") or [] if str(value).strip()]
    return "; ".join(spans) if spans else UNANSWERABLE


def qasper_evidence_texts(annotations: list[dict[str, Any]]) -> list[str]:
    values: list[str] = []
    for annotation in annotations:
        for evidence in annotation.get("evidence") or []:
            text = str(evidence or "").strip()
            if text and "FLOAT SELECTED" not in text.upper() and text not in values:
                values.append(text)
    return values


def split_oracle_evidence(text: str, max_chars: int = 1800, overlap: int = 180) -> list[str]:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if not value:
        return []
    if len(value) <= max_chars:
        return [value]
    fragments: list[str] = []
    start = 0
    while start < len(value):
        end = min(start + max_chars, len(value))
        if end < len(value):
            boundary = value.rfind(" ", start, end)
            if boundary > start + max_chars // 2:
                end = boundary
        fragments.append(value[start:end].strip())
        if end >= len(value):
            break
        start = max(start + 1, end - overlap)
    return fragments


def match_evidence_pages(evidence: str, paragraph_pages: dict[str, list[int]]) -> list[int]:
    target = normalize_evidence(evidence)
    if not target:
        return []
    exact = paragraph_pages.get(target)
    if exact:
        return exact
    for paragraph, pages in paragraph_pages.items():
        if target in paragraph or (len(paragraph) >= 80 and paragraph in target):
            return pages
    return []


def normalize_evidence(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(value))).strip().casefold()


def ascii_pdf_text(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value))
    value = value.replace("\u2192", "->").replace("\u2190", "<-").replace("\u2013", "-").replace("\u2014", "-")
    return value.encode("ascii", "replace").decode("ascii")


def safe_pdf_name(paper_id: Any, index: int) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", str(paper_id or index)).strip("._")
    return f"qasper-{safe or index}.pdf"


def unique_page_sets(values: list[list[int]]) -> list[list[int]]:
    seen: set[tuple[int, ...]] = set()
    result: list[list[int]] = []
    for value in values:
        key = tuple(sorted(set(value)))
        if key and key not in seen:
            seen.add(key)
            result.append(list(key))
    return result


def qasper_token_f1(prediction: str, ground_truth: str) -> float:
    prediction_tokens = normalize_answer(prediction).split()
    ground_tokens = normalize_answer(ground_truth).split()
    if not prediction_tokens or not ground_tokens:
        return float(prediction_tokens == ground_tokens)
    common = 0
    remaining = list(ground_tokens)
    for token in prediction_tokens:
        if token in remaining:
            common += 1
            remaining.remove(token)
    if common == 0:
        return 0.0
    precision = common / len(prediction_tokens)
    recall = common / len(ground_tokens)
    return round(2 * precision * recall / (precision + recall), 4)


def normalize_answer(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    value = re.sub(r"\b(a|an|the)\b", " ", value)
    return re.sub(r"\s+", " ", value).strip()
