from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
OCR = ROOT / "hybrid_v2_text_p1e_ocr1" / "outputs"
PRE = ROOT / "hybrid_v2_text_p1e_ocr_pre" / "outputs"
DENSE = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr1\dense")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    expected = {
        OCR / "HYBRID_V2_TEXT_P1E_OCR1_RESULT_LOCK.json": "13816973b89705f80199d83ff5a2f4cec8576490639d72e20456f163fdd31801",
        OCR / "paddle_ocr_raw.jsonl": "42dde298ec15d921484f38c1004d0d72e46f033255a492e77959d8f45f75a0ea",
        OCR / "hybrid_v2_text_p1e_ocr1_paddle_page_text.jsonl": "e7199374ddb64a348520a10769b1ab6d88b3f19e20d92ade5f89acd842bc6cb9",
        OCR / "tesseract_ocr_raw.jsonl": "90a85928a3906f3bc7ac80a8db7c7a6d9bfb867be341b337ae90bf82b2722527",
        OCR / "hybrid_v2_text_p1e_ocr1_tesseract_page_text.jsonl": "fb8e4090d0eeb4117c10e2d90ca98c64cd11539f81dc2ff3284e00b46309ac86",
        OCR / "hybrid_v2_text_p1e_ocr1_paddle_chunk_manifest.jsonl": "d148ef2f057530e39bf1a4b397ecc5a7caf149c824ea7034f1810e2107bb8ccf",
        OCR / "hybrid_v2_text_p1e_ocr1_tesseract_chunk_manifest.jsonl": "c634acf49fcf7c1712035f7f615c8469cf2114a51080878e8997825345599954",
        DENSE / "paddle_ocr_embeddings.npy": "fac1b5c7abc618e2ce694b58a3de8a436e2c37b1f69c16eb9773428c6511893b",
        DENSE / "tesseract_ocr_embeddings.npy": "dc238ea5ab00a5034f6cc768b6b12eb9b8e81a9230e042eeb8d2629294c91892",
    }
    actual = {str(path): sha(path) for path in expected}
    hash_pass = all(actual[str(path)] == digest for path, digest in expected.items())
    pa = np.load(DENSE / "paddle_ocr_embeddings.npy", mmap_mode="r")
    tb = np.load(DENSE / "tesseract_ocr_embeddings.npy", mmap_mode="r")
    pop = read(ROOT / "hybrid_v2_text_p0" / "outputs" / "hybrid_v2_text_p0_audited_population.json")
    r0 = read(PRE / "hybrid_v2_text_p1e_ocr_pre_r0_sample_manifest.json")
    input_verification = {
        "schema_version": 1,
        "status": "PASS" if hash_pass and pa.shape == (394, 1024) and tb.shape == (390, 1024) else "TEXT_A3_V2_P1E_OCR_RANK_PRE_INPUT_IDENTITY_FAIL",
        "starting_commit": "2355e71a15fe506ec953d729edd56ac3f5ca8b90",
        "OCR_1_result_lock_sha256": actual[str(OCR / "HYBRID_V2_TEXT_P1E_OCR1_RESULT_LOCK.json")],
        "OCR_raw_lock_commit": "78665f2f568e0538c102dbc7c02bf81982123c7e",
        "artifact_hashes": [{"path": str(path), "expected": digest, "actual": actual[str(path)], "pass": actual[str(path)] == digest} for path, digest in expected.items()],
        "embedding_shapes": {"PA": list(pa.shape), "TB": list(tb.shape)},
        "C3_manifest_sha256": read(ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_a0_identity.json")["c3_manifest_sha256"],
        "persisted_query_embeddings_found": False,
        "persisted_per_query_rank_lists_found": False,
        "query_state": "QUERY_EMBEDDING_RECOMPUTE_REQUIRED",
        "previous_artifacts_mutated": False
    }
    if input_verification["status"] != "PASS" or input_verification["C3_manifest_sha256"] != "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389":
        raise RuntimeError("TEXT_A3_V2_P1E_OCR_RANK_PRE_INPUT_IDENTITY_FAIL")
    rows = pop["audited_rows"]
    r0_ids = {x["sample_id"] for x in r0["rows"]}
    population = {
        "schema_version": 1,
        "status": "FROZEN",
        "audited_n": len(rows),
        "audited_sample_list_sha256": pop["audited_sample_list_sha256"],
        "R0_n": len(r0_ids),
        "R0_sha256": r0["R0_SAMPLE_LIST_SHA256"],
        "non_R0_n": len(rows) - len(r0_ids),
        "R3_status": "UNRESOLVED_EXCLUDED",
        "rows": [{**x, "population": "R0" if x["sample_id"] in r0_ids else "non_R0"} for x in rows]
    }
    if (population["audited_n"], population["R0_n"], population["non_R0_n"], population["R0_sha256"]) != (838, 198, 640, "cc793b75b6a465b029aeab9a758f4f57a1ecbae27306bfe8906e5cd9c822810f"):
        raise RuntimeError("TEXT_A3_V2_P1E_OCR_RANK_PRE_INPUT_IDENTITY_FAIL")
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_input_verification.json", input_verification)
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json", population)
    print(json.dumps({"status": "PASS", "audited": 838, "R0": 198, "non_R0": 640, "query_state": input_verification["query_state"]}, indent=2))


if __name__ == "__main__":
    main()
