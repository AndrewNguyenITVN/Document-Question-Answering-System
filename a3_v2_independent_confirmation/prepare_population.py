from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
SEED = 20260904
SCIEGQA_ROOT = ROOT / "hybrid_p1a_sciegqa"
SCIEGQA_JSONL = SCIEGQA_ROOT / "source" / "downloads" / "SciEGQA_Bench.jsonl"
SCIEGQA_PDFS = SCIEGQA_ROOT / "source" / "pdfs" / "PDF"
MMLB_JSON = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
MMLB_PDFS = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "documents"
QASPER_JSON = ROOT / "BEAI" / "storage" / "benchmarks" / "qasper" / "dataset" / "samples.json"
QASPER_PDFS = ROOT / "BEAI" / "storage" / "benchmarks" / "qasper" / "dataset" / "documents"


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def norm_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def norm_title(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def arxiv_ids(value: str) -> set[str]:
    return set(re.findall(r"(?<!\d)(\d{4}\.\d{4,5})(?:v\d+)?(?!\d)", value.casefold()))


def doi_ids(value: str) -> set[str]:
    return {x.rstrip(".,;:)]}").casefold() for x in re.findall(r"10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+", value)}


def bottom_k_shingles(text: str, k: int = 128) -> list[str]:
    tokens = norm_text(text).split()[:30000]
    if len(tokens) < 5:
        return []
    hashes = {
        hashlib.blake2b(" ".join(tokens[i : i + 5]).encode("utf-8"), digest_size=8).hexdigest()
        for i in range(len(tokens) - 4)
    }
    return sorted(hashes)[:k]


def jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def pdf_identity(path: Path, doc_id: str, corpus: str) -> dict:
    with fitz.open(path) as pdf:
        metadata = pdf.metadata or {}
        pages = [page.get_text("text", sort=True) for page in pdf]
    full_text = "\n".join(pages)
    normalized = norm_text(full_text)
    title = metadata.get("title") or path.stem
    id_source = " ".join([doc_id, path.name, title, full_text[:12000]])
    return {
        "corpus": corpus,
        "doc_id": doc_id,
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "pdf_sha256": sha_file(path),
        "pages": len(pages),
        "title": title,
        "normalized_title": norm_title(title),
        "arxiv_ids": sorted(arxiv_ids(id_source)),
        "doi_ids": sorted(doi_ids(id_source)),
        "normalized_text_sha256": sha_text(normalized),
        "normalized_chars": len(normalized),
        "bottom_k_5gram_sketch": bottom_k_shingles(normalized),
    }


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def qhash(question: str) -> str:
    return sha_text(norm_text(question))


def main() -> None:
    assert git("rev-parse", "a3-v2-structure-rerank-smoke-v1") == "5ce7931da74f396ec36a2897a48d7e231f183d68"
    assert git("rev-parse", "2e007c8") == "2e007c89660bdda3b3aeff0331650fcc91067c9c"
    old_lock = json.loads(git("show", "2e007c8:hybrid_p1a_sciegqa/outputs/SCIEGQA_HYBRID_POPULATION_LOCK.json"))
    assert old_lock["a0_a1_a2_a3_scientific_calls"] == 0
    assert old_lock["external_evaluator_calls"] == 0
    assert old_lock["quality_metrics_calculated"] == []
    assert old_lock["v1_independence_status"] == "PASS_NO_DOCUMENT_OVERLAP"
    assert sha_file(SCIEGQA_JSONL) == old_lock["jsonl_sha256"]

    rows = read_jsonl(SCIEGQA_JSONL)
    mmlb_rows = read_json(MMLB_JSON)
    qasper_rows = read_json(QASPER_JSON)
    historical_question_hashes = {
        "MMLongBench-Doc_V1": {qhash(row["question"]) for row in mmlb_rows},
        "QASPER_exposed": {qhash(row["question"]) for row in qasper_rows},
    }

    by_doc: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for source_index, row in enumerate(rows):
        by_doc[(row["category"], row["doc_name"])].append({"source_index": source_index, **row})
    assert len(rows) == 1623 and len(by_doc) == 80

    sciegqa_pdf_map: dict[tuple[str, str], Path] = {}
    for category, doc_name in by_doc:
        matches = sorted((SCIEGQA_PDFS / category).glob(f"{doc_name}_*.pdf"))
        assert len(matches) == 1, (category, doc_name, matches)
        sciegqa_pdf_map[(category, doc_name)] = matches[0]

    candidate_docs = [pdf_identity(path, doc_name, "SciEGQA") | {"category": category}
                      for (category, doc_name), path in sorted(sciegqa_pdf_map.items())]
    historical_docs = []
    for path in sorted(MMLB_PDFS.glob("*.pdf")):
        historical_docs.append(pdf_identity(path, path.name, "MMLongBench-Doc_V1"))
    for path in sorted(QASPER_PDFS.glob("*.pdf")):
        historical_docs.append(pdf_identity(path, path.name, "QASPER_exposed"))

    exact_pdf, exact_text, stable_id, exact_title, near = [], [], [], [], []
    for candidate in candidate_docs:
        c_arxiv, c_doi = set(candidate["arxiv_ids"]), set(candidate["doi_ids"])
        for historical in historical_docs:
            pair = {"candidate": candidate["doc_id"], "candidate_category": candidate["category"],
                    "historical_corpus": historical["corpus"], "historical_doc": historical["doc_id"]}
            if candidate["pdf_sha256"] == historical["pdf_sha256"]:
                exact_pdf.append(pair)
            if candidate["normalized_text_sha256"] == historical["normalized_text_sha256"]:
                exact_text.append(pair)
            common_arxiv = sorted(c_arxiv & set(historical["arxiv_ids"]))
            common_doi = sorted(c_doi & set(historical["doi_ids"]))
            if common_arxiv or common_doi:
                stable_id.append(pair | {"arxiv": common_arxiv, "doi": common_doi})
            if (len(candidate["normalized_title"]) >= 20 and
                    candidate["normalized_title"] == historical["normalized_title"]):
                exact_title.append(pair | {"normalized_title": candidate["normalized_title"]})
            title_score = jaccard(set(candidate["normalized_title"].split()), set(historical["normalized_title"].split()))
            sketch_score = jaccard(set(candidate["bottom_k_5gram_sketch"]), set(historical["bottom_k_5gram_sketch"]))
            if ((len(candidate["normalized_title"].split()) >= 4 and title_score >= 0.90) or
                    (len(candidate["bottom_k_5gram_sketch"]) >= 64 and
                     len(historical["bottom_k_5gram_sketch"]) >= 64 and sketch_score >= 0.80)):
                near.append(pair | {"normalized_title_token_jaccard": title_score,
                                    "bottom_k_5gram_sketch_jaccard": sketch_score})

    question_overlap = []
    for source_index, row in enumerate(rows):
        fingerprint = qhash(row["query"])
        for corpus, fingerprints in historical_question_hashes.items():
            if fingerprint in fingerprints:
                question_overlap.append({"source_index": source_index, "doc_name": row["doc_name"],
                                         "historical_corpus": corpus, "question_sha256": fingerprint})

    overlap_doc_names = {x["candidate"] for group in (exact_pdf, exact_text, stable_id, exact_title, near) for x in group}
    unresolved = []
    eligible_docs = [x for x in candidate_docs if x["doc_id"] not in overlap_doc_names]
    eligible_keys = {(x["category"], x["doc_id"]) for x in eligible_docs}
    eligible_rows = [row for key, group in by_doc.items() if key in eligible_keys for row in group]
    status = "PASS_GENUINELY_INDEPENDENT" if len(eligible_docs) >= 30 and len(eligible_rows) >= 230 and not unresolved else "FAIL"

    audit = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "candidate": {"dataset": "SciEGQA", "revision": old_lock["dataset_revision"],
                      "qa": len(rows), "documents": len(candidate_docs)},
        "historical_registries": {
            "MMLongBench-Doc_V1": {"qa": len(mmlb_rows), "documents": sum(x["corpus"] == "MMLongBench-Doc_V1" for x in historical_docs), "exposure": "BFULL and all historical thesis cohorts"},
            "QASPER": {"qa": len(qasper_rows), "documents": sum(x["corpus"] == "QASPER_exposed" for x in historical_docs), "exposure": "application development/evaluation and ablations"},
        },
        "checks": {
            "exact_pdf_sha256_overlaps": exact_pdf,
            "stable_arxiv_or_doi_overlaps": stable_id,
            "exact_normalized_title_overlaps": exact_title,
            "exact_normalized_full_text_overlaps": exact_text,
            "near_duplicate_title_or_bottom_k_shingle_flags": near,
            "exact_normalized_question_overlaps": question_overlap,
            "unresolved_identity_cases": unresolved,
        },
        "exclusions": sorted(overlap_doc_names),
        "eligible": {"documents": len(eligible_docs), "qa": len(eligible_rows)},
        "authoritative_prior_audit": {"commit": "2e007c89660bdda3b3aeff0331650fcc91067c9c",
                                      "status": old_lock["v1_independence_status"],
                                      "scientific_calls": old_lock["a0_a1_a2_a3_scientific_calls"],
                                      "quality_metrics": old_lock["quality_metrics_calculated"]},
        "method": {"normalized_text": "NFKC + casefold + whitespace collapse; exact SHA-256",
                   "near_duplicate": "normalized-title token Jaccard >=0.90 (minimum four tokens) or 128-value bottom-k BLAKE2b sketch Jaccard >=0.80 over normalized 5-token shingles from first 30,000 tokens",
                   "question": "NFKC + casefold + whitespace collapse; exact SHA-256",
                   "selection_outcome_dependency": False},
    }
    write_json(OUT / "INDEPENDENCE_AUDIT.json", audit)

    if status != "PASS_GENUINELY_INDEPENDENT":
        raise SystemExit("NO_INDEPENDENT_POPULATION_AVAILABLE")

    categories = sorted({category for category, _ in eligible_keys})
    dev_doc_keys, test_doc_keys = [], []
    for category in categories:
        docs = sorted([key for key in eligible_keys if key[0] == category],
                      key=lambda key: sha_text(f"{SEED}|doc|{key[0]}|{key[1]}"))
        assert len(docs) >= 3
        dev_doc_keys.extend(docs[:2])
        test_doc_keys.extend(docs[2:])

    def manifest(split: str, doc_keys: list[tuple[str, str]]) -> dict:
        samples = []
        for category, doc_name in sorted(doc_keys):
            selected = sorted(by_doc[(category, doc_name)],
                              key=lambda row: sha_text(f"{SEED}|qa|{category}|{doc_name}|{row['source_index']}|{norm_text(row['query'])}"))[:5]
            assert len(selected) == 5
            pdf = sciegqa_pdf_map[(category, doc_name)]
            for row in selected:
                sid = f"sciegqa-{row['source_index']:04d}-{sha_text(category+'|'+doc_name+'|'+norm_text(row['query']))[:10]}"
                samples.append({
                    "sample_id": sid,
                    "source_index": row["source_index"],
                    "doc_id": doc_name,
                    "category": category,
                    "question": row["query"],
                    "question_sha256": qhash(row["query"]),
                    "pdf_relative_path": str(pdf.relative_to(ROOT)).replace("\\", "/"),
                    "pdf_sha256": next(x["pdf_sha256"] for x in eligible_docs if x["doc_id"] == doc_name),
                    "selection_hash": sha_text(f"{SEED}|qa|{category}|{doc_name}|{row['source_index']}|{norm_text(row['query'])}"),
                })
        samples.sort(key=lambda row: (row["category"], row["doc_id"], row["selection_hash"]))
        return {"schema_version": 1, "status": f"{split}_SEALED_NO_GOLD", "dataset": "SciEGQA",
                "dataset_revision": old_lock["dataset_revision"], "seed": SEED, "split": split,
                "documents": len(doc_keys), "qa": len(samples), "gold_fields_present": False,
                "document_keys": [{"category": c, "doc_id": d} for c, d in sorted(doc_keys)], "samples": samples}

    dev_manifest = manifest("DEV", dev_doc_keys)
    test_manifest = manifest("TEST", test_doc_keys)
    assert dev_manifest["documents"] == 16 and dev_manifest["qa"] == 80
    assert test_manifest["documents"] == 64 and test_manifest["qa"] == 320
    assert not ({x["doc_id"] for x in dev_manifest["samples"]} & {x["doc_id"] for x in test_manifest["samples"]})
    write_json(OUT / "dev_manifest.json", dev_manifest)
    write_json(OUT / "test_manifest.json", test_manifest)

    dataset_selection = """# Dataset Selection\n\n## Candidates considered\n\n| Candidate | Local | Long/multi-page PDF | Answer labels | Page evidence | Independence | Decision |\n|---|---|---|---|---|---|---|\n| SciEGQA pinned snapshot | Yes | Yes: 80 PDFs, median 18 pages | Yes | Yes, 1-based pages and boxes | No prior scientific outputs; extended audit passes | Selected |\n| MMLongBench-Doc V1 | Yes | Yes | Yes | Partly audited | All 1,091 QA/135 PDFs exposed by BFULL and earlier milestones | Reject |\n| MMLongBench-Doc V2 | No usable local snapshot | Unknown locally | Unknown locally | Unknown locally | V1/V2 overlap cannot be established | Reject |\n| QASPER | Yes | Scientific PDFs | Yes | Text evidence; local page overlays | Heavily used for application development/evaluation | Reject |\n| BEIR SciFact | Yes | No: abstract/passage corpus | Yes | Passage qrels | Wrong document modality and already benchmarked | Reject |\n| RGB English | Yes | No: supplied passage contexts | Yes | Dataset-specific | Wrong long-PDF task and already benchmarked | Reject |\n\n## Selection\n\nSciEGQA is selected objectively because it is the only local population satisfying the task shape and minimum size while having no prior model outcomes. It contains 1,623 answerable QA across 80 scientific PDFs with one- or two-page evidence labels. The frozen acquisition audit recorded 80/80 readable PDFs and 1,823 physical pages.\n\nThe upstream dataset is publicly downloadable and explicitly intended for research/citation, but its pinned card/repository did not state an explicit license. This remains `LICENSE_NOT_EXPLICITLY_STATED`; public availability is not represented as an explicit redistribution license, and this milestone does not redistribute source PDFs or dataset rows.\n\nThe split is deterministic, category-balanced at document level, and outcome-blind: 16 DEV documents/80 QA and 64 TEST documents/320 QA, exactly five hash-selected QA per document.\n"""
    (OUT / "DATASET_SELECTION.md").write_text(dataset_selection, encoding="utf-8")

    audit_md = f"""# Independence Audit\n\nStatus: **{status}**\n\nSciEGQA candidate: {len(rows)} QA / {len(candidate_docs)} documents. Eligible after audit: {len(eligible_rows)} QA / {len(eligible_docs)} documents.\n\nHistorical comparison covered {len(mmlb_rows)} MMLongBench-Doc V1 questions/{sum(x['corpus']=='MMLongBench-Doc_V1' for x in historical_docs)} PDFs and {len(qasper_rows)} exposed QASPER questions/{sum(x['corpus']=='QASPER_exposed' for x in historical_docs)} PDFs.\n\n- Exact PDF SHA-256 overlaps: {len(exact_pdf)}.\n- Stable arXiv/DOI overlaps: {len(stable_id)}.\n- Exact normalized-title overlaps: {len(exact_title)}.\n- Exact normalized full-text overlaps: {len(exact_text)}.\n- Conservative title/bottom-k-shingle near-duplicate flags: {len(near)}.\n- Exact normalized-question overlaps: {len(question_overlap)}.\n- Unresolved identity cases: {len(unresolved)}.\n- Document exclusions: {len(overlap_doc_names)}.\n\nThe earlier locked SciEGQA acquisition audit at `2e007c89660bdda3b3aeff0331650fcc91067c9c` independently found no overlap with MMLongBench V1 and recorded zero scientific generation/evaluator calls and zero quality metrics. This audit extends the registry to the exposed local QASPER corpus.\n\nThe practical near-duplicate diagnostic flags normalized-title token Jaccard >=0.90 or bottom-k five-token-shingle sketch Jaccard >=0.80. It is intentionally conservative and is supplementary to exact hashes, stable IDs, titles, and exact normalized text. No semantic model or outcome-tuned threshold is used.\n"""
    (OUT / "INDEPENDENCE_AUDIT.md").write_text(audit_md, encoding="utf-8")

    lock = {
        "schema_version": 1,
        "status": "POPULATION_AND_INDEPENDENCE_LOCKED_BEFORE_RESULTS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "independence_status": status,
        "dev": {"qa": 80, "documents": 16, "sha256": sha_file(OUT / "dev_manifest.json")},
        "test": {"qa": 320, "documents": 64, "sha256": sha_file(OUT / "test_manifest.json")},
        "independence_audit_sha256": sha_file(OUT / "INDEPENDENCE_AUDIT.json"),
        "dataset_selection_sha256": sha_file(OUT / "DATASET_SELECTION.md"),
        "source_jsonl_sha256": sha_file(SCIEGQA_JSONL),
        "gold_in_manifests": False,
        "model_results_inspected": False,
        "external_calls": 0,
    }
    write_json(OUT / "POPULATION_LOCK.json", lock)
    print(json.dumps({"status": status, "dev": [80, 16], "test": [320, 64],
                      "overlaps": {"pdf": len(exact_pdf), "stable_id": len(stable_id), "title": len(exact_title),
                                   "text": len(exact_text), "near": len(near), "question": len(question_overlap)}}, indent=2))


if __name__ == "__main__":
    main()
