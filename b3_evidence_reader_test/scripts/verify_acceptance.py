from __future__ import annotations

import inspect
import json
import subprocess
import sys
from pathlib import Path

from b3_reader.config import (
    B0_ROOT, B1_ROOT, B2_ROOT, CORRECTION_REGISTRY, DIRECT_CONTROL_MAX_NEW_TOKENS,
    EVIDENCE_EXTRACTION_MAX_NEW_TOKENS, FROZEN_ORACLE, MAX_PIXELS,
    OPENAI_EVALUATOR_MODEL, OUTPUTS_ROOT, PROJECT_ROOT, READER_MODEL,
    SYNTHESIS_MAX_NEW_TOKENS, VISUAL_TOKENS_PER_PAGE, WORKSPACE_ROOT,
)
from b3_reader.evidence import load_prompts
from b3_reader.io_utils import read_jsonl, sha256_file, write_json
from b3_reader.pipeline import run_structured
from b3_reader.reader import FrozenQwenReader


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=WORKSPACE_ROOT, text=True, encoding="utf-8", capture_output=True)


def main() -> None:
    checks: list[dict] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "PASS" if condition else "FAIL", "detail": detail})

    direct = read_jsonl(OUTPUTS_ROOT / "b3_direct_control_predictions.jsonl")
    structured = read_jsonl(OUTPUTS_ROOT / "b3_structured_predictions.jsonl")
    direct_api = read_jsonl(OUTPUTS_ROOT / "b3_direct_control_openai_extracted.jsonl")
    structured_api = read_jsonl(OUTPUTS_ROOT / "b3_structured_openai_extracted.jsonl")
    frozen = read_jsonl(FROZEN_ORACLE)
    manifest = json.loads((OUTPUTS_ROOT / "b3_experiment_manifest.json").read_text(encoding="utf-8"))
    comparison = json.loads((OUTPUTS_ROOT / "b3_direct_vs_structured.json").read_text(encoding="utf-8"))
    registry = json.loads(CORRECTION_REGISTRY.read_text(encoding="utf-8"))

    refs = (("B0", "c282026", "b0-bge-m3-smoke-v1", B0_ROOT),
            ("B1", "7878642", "b1-m3docrag-smoke-v1", B1_ROOT),
            ("B2", "8c02157", "b2-equal-rrf-negative-v1", B2_ROOT))
    for label, commit, tag, root in refs:
        tag_commit = command("git", "rev-list", "-n", "1", tag).stdout.strip()
        check(f"{label} frozen", tag_commit.startswith(commit), tag_commit)
        unchanged = command("git", "diff", "--quiet", commit, "--", str(root.relative_to(WORKSPACE_ROOT))).returncode == 0
        check(f"no {label} artifact overwritten", unchanged)
    check("new branch/project isolated", manifest["branch"] == "b3-evidence-aware-reader" and PROJECT_ROOT.name == "b3_evidence_reader_test")

    ids = [r["sample_id"] for r in frozen]
    check("exact 37 audited Oracle samples", len(ids) == 37 and ids == [r["sample_id"] for r in direct] == [r["sample_id"] for r in structured])
    check("same correction registry", sha256_file(CORRECTION_REGISTRY) == manifest["population"]["correction_registry_sha256"])
    check("same gold pages", [r["audited_gold_pages"] for r in frozen] == [r["audited_gold_pages"] for r in direct] == [r["audited_gold_pages"] for r in structured])

    check("Qwen2.5-VL-3B", all(r["reader_model"] == READER_MODEL for r in direct + structured))
    check("NF4 4-bit", manifest["reader"]["quantization"] == {"load_in_4bit": True, "type": "nf4", "double_quant": True, "compute_dtype": "bfloat16"})
    check("512 visual tokens/page", all(r["visual_tokens_per_page"] == VISUAL_TOKENS_PER_PAGE and r["max_pixels"] == MAX_PIXELS for r in direct))
    check("deterministic", all(r["do_sample"] is False for r in direct) and all(r["evidence_extraction_config"]["do_sample"] is False and r["synthesis_config"]["do_sample"] is False for r in structured))
    check("Direct-Control fairness documented", all(manifest["fairness"].values()))

    page_records = [page for row in structured for page in row["page_evidence"]]
    check("one gold page per evidence extraction call", len(page_records) == sum(len(r["audited_gold_pages"]) for r in structured) and all(r["evidence_extraction_config"]["one_image_per_call"] for r in structured))
    check("structured JSON saved", all("raw_output" in p and "parse_success" in p and "parsed" in p for p in page_records))
    parse_failures = [p for p in page_records if not p["parse_success"]]
    check("parse failures preserved", bool(parse_failures) and all(p["raw_output"] and p["parse_error"] for p in parse_failures), f"{len(parse_failures)}/{len(page_records)}")
    check("synthesis text-only", all(r["synthesis_config"]["text_only"] and r["synthesis_config"]["image_count"] == 0 for r in structured))
    check("no images passed to synthesis", "Image.open" not in inspect.getsource(FrozenQwenReader.synthesize_text))
    extraction_prompt, synthesis_prompt = load_prompts()
    check("no gold answer leakage", "gold_answer" not in extraction_prompt + synthesis_prompt and "gold_answer" not in inspect.getsource(run_structured))

    api_rows = direct_api + structured_api
    check("same GPT-4o evaluator", all(r["api_extraction_requested_model"] == OPENAI_EVALUATOR_MODEL for r in api_rows))
    check("same scoring implementation", len({r["api_extraction_prompt_sha256"] for r in api_rows}) == 1 and all(r.get("api_extracted_score") is not None for r in api_rows))
    required_categories = {"overall", "single_page", "cross_page", "text_layout", "table", "chart_figure"}
    for name in ("frozen_direct_32", "direct_control", "structured"):
        metrics = comparison["metrics"][name]
        check(f"{name} overall/category ACC/F1", set(metrics) == required_categories and all("acc" in value and "f1" in value for value in metrics.values()))

    rescue = json.loads((OUTPUTS_ROOT / "b3_structured_rescue_regression.json").read_text(encoding="utf-8"))
    check("rescue/regression analysis", all(key in rescue for key in ("rescue_count", "regression_count", "net_rescue_minus_regression", "details")))
    check("table diagnostic", len(json.loads((OUTPUTS_ROOT / "b3_table_diagnostic.json").read_text(encoding="utf-8"))) == 19)
    check("cross-page diagnostic", len(json.loads((OUTPUTS_ROOT / "b3_cross_page_diagnostic.json").read_text(encoding="utf-8"))) == 11)
    errors = json.loads((OUTPUTS_ROOT / "b3_error_analysis.json").read_text(encoding="utf-8"))
    check("error taxonomy", len(errors["samples"]) == 37 and bool(errors["counts"]))
    resources = json.loads((OUTPUTS_ROOT / "b3_resource_telemetry.json").read_text(encoding="utf-8"))
    check("resource telemetry", set(resources) >= {"direct_control", "extraction", "synthesis", "total_structured_per_question"})
    check("experiment manifest", (OUTPUTS_ROOT / "b3_experiment_manifest.json").is_file() and len(manifest["artifact_hashes"]) >= 10)

    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=PROJECT_ROOT, text=True, capture_output=True)
    pip_check = subprocess.run([sys.executable, "-m", "pip", "check"], cwd=PROJECT_ROOT, text=True, capture_output=True)
    check("tests pass", tests.returncode == 0, tests.stderr.strip().splitlines()[-1] if tests.stderr.strip() else tests.stdout.strip())
    check("pip check passes", pip_check.returncode == 0, pip_check.stdout.strip())
    check("report written", (PROJECT_ROOT / "B3_EVIDENCE_AWARE_ORACLE_REPORT.md").is_file())

    result = {"milestone": "B3.0 evidence-aware Oracle reader", "overall_status": "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL",
              "passed": sum(c["status"] == "PASS" for c in checks), "total": len(checks), "checks": checks}
    write_json(OUTPUTS_ROOT / "b3_acceptance_verification.json", result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["overall_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
