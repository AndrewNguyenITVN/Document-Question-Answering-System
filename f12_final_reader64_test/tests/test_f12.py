from __future__ import annotations

import ast
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from f12.analysis import bootstrap, in_category, mcnemar, transitions
from f12.config import (
    CORRECTIONS,
    EXTRACTION_PROMPT,
    F11_MANIFEST,
    OUTPUTS,
    PAGE_ROOT,
    POPULATION,
    PREREGISTERED,
    PROTOCOL,
    SYSTEMS,
    config,
    extracted_predictions,
    f11_pages,
    metrics_path,
    page_inputs,
    raw_predictions,
)
from f12.evaluator import evaluation_identity
from f12.frozen import verify_frozen
from f12.io_utils import canonical_sha, read_json, read_jsonl, sha256_file
from f12.prompt_protocol import prompt_hash
from f12.scoring import aggregate, score_answer


class F12Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = config()
        cls.frozen = verify_frozen()

    def _require(self, path: Path):
        if not path.exists():
            self.skipTest(f"artifact not generated yet: {path.name}")

    def _imports(self) -> list[str]:
        modules = []
        for path in (ROOT / "src").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules.extend(alias.name.lower() for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    modules.append((node.module or "").lower())
        return modules

    def test_01_protocol_hash_exact(self): self.assertEqual(sha256_file(PROTOCOL), self.cfg["frozen_inputs"]["protocol_sha256"])
    def test_02_population_hash_exact(self): self.assertEqual(sha256_file(POPULATION), self.cfg["frozen_inputs"]["population_sha256"])
    def test_03_correction_hash_exact(self): self.assertEqual(sha256_file(CORRECTIONS), self.cfg["frozen_inputs"]["correction_sha256"])
    def test_04_f11_tag_hash_verified(self): self.assertEqual(self.frozen["f11_tag_commit"], self.cfg["frozen_inputs"]["f11_tag_commit"])
    def test_05_exact_150_ids_order(self):
        ids = [row["sample_id"] for row in read_json(POPULATION)]
        self.assertEqual(len(ids), 150)
        for system in SYSTEMS: self.assertEqual([row["sample_id"] for row in read_jsonl(f11_pages(system))], ids)
    def test_06_exact_30_docs(self): self.assertEqual(len({row["doc_id"] for row in read_json(POPULATION)}), 30)

    def test_07_c3_page_artifact_exact(self): self.assertEqual(sha256_file(f11_pages("C3")), self.cfg["frozen_inputs"]["f11_c3_pages_sha256"])
    def test_08_c5_page_artifact_exact(self): self.assertEqual(sha256_file(f11_pages("C5")), self.cfg["frozen_inputs"]["f11_c5_pages_sha256"])
    def test_09_s3_page_artifact_exact(self): self.assertEqual(sha256_file(f11_pages("S3")), self.cfg["frozen_inputs"]["f11_s3_pages_sha256"])
    def test_10_exact_page_ordering(self):
        for system in SYSTEMS:
            self._require(page_inputs(system)); self.assertEqual([x["ordered_pages"] for x in read_jsonl(page_inputs(system))], [x["selected_pages"] for x in read_jsonl(f11_pages(system))])
    def test_11_valid_page_idx(self):
        for system in SYSTEMS:
            self._require(page_inputs(system)); self.assertTrue(all(all(0 <= page < source["page_count"] for page in row["ordered_pages"]) for row, source in zip(read_jsonl(page_inputs(system)), read_jsonl(f11_pages(system)))))
    def test_12_no_duplicate_page(self):
        for system in SYSTEMS:
            self._require(page_inputs(system)); self.assertTrue(all(len(row["ordered_pages"]) == len(set(row["ordered_pages"])) for row in read_jsonl(page_inputs(system))))
    def test_13_png_hash_persisted(self):
        for system in SYSTEMS:
            self._require(page_inputs(system)); self.assertTrue(all(len(row["page_image_sha256"]) == len(row["ordered_pages"]) and all(len(x) == 64 for x in row["page_image_sha256"]) for row in read_jsonl(page_inputs(system))))

    def test_14_exact_model_revision(self): self.assertEqual(self.cfg["reader"]["revision"], "66285546d2b821cf421d4f5eb2576359d3770cd3")
    def test_15_nf4_exact_config(self): self.assertTrue(self.cfg["reader"]["quantization"]["load_in_4bit"]); self.assertEqual(self.cfg["reader"]["quantization"]["bnb_4bit_quant_type"], "nf4")
    def test_16_double_quant_exact(self): self.assertTrue(self.cfg["reader"]["quantization"]["bnb_4bit_use_double_quant"])
    def test_17_bf16_exact(self): self.assertEqual(self.cfg["reader"]["torch_dtype"], "bfloat16"); self.assertEqual(self.cfg["reader"]["quantization"]["bnb_4bit_compute_dtype"], "bfloat16")
    def test_18_max_pixels_exact(self): self.assertEqual(self.cfg["reader"]["processor"], {"min_pixels": 200704, "max_pixels": 401408, "use_fast": False})
    def test_19_visual_token_budget_exact(self): self.assertEqual(self.cfg["reader"]["visual_tokens_per_page"], 512)
    def test_20_max_new_tokens_64(self): self.assertEqual(self.cfg["reader"]["max_new_tokens"], 64)
    def test_21_do_sample_false(self): self.assertFalse(self.cfg["reader"]["do_sample"])
    def test_22_prompt_sha_exact(self): self.assertEqual(prompt_hash(), self.cfg["reader"]["reader_prompt_sha256"])
    def test_23_config_sha_exact(self): self.assertEqual(canonical_sha({k: v for k, v in self.cfg["reader"].items() if k != "reader_config_sha256"}), self.cfg["reader"]["reader_config_sha256"])
    def test_24_no_cpu_parameter_offload(self): self.assertFalse(self.cfg["reader"]["cpu_parameter_offload_allowed"])

    def test_25_reuse_full_identity_only(self):
        self._require(raw_predictions("S3")); c5={x["sample_id"]:x for x in read_jsonl(raw_predictions("C5"))}
        for row in read_jsonl(raw_predictions("S3")):
            if row["prediction_reuse_source"] == "C5": self.assertEqual(row["reader_input_identity"], c5[row["sample_id"]]["reader_input_identity"])
    def test_26_s3_no_text_c5_equivalence(self):
        self._require(OUTPUTS / "f12_page_input_verification.json"); value=read_json(OUTPUTS / "f12_page_input_verification.json")["s3_identity"]; self.assertEqual(value["no_text_count"], 15); self.assertEqual(value["no_text_identical_to_c5"], 15)
    def test_27_reused_raw_prediction_byte_identity(self):
        self._require(raw_predictions("S3")); c5={x["sample_id"]:x for x in read_jsonl(raw_predictions("C5"))}
        for row in read_jsonl(raw_predictions("S3")):
            if row["prediction_reuse_source"] == "C5": self.assertEqual(row["raw_prediction"].encode(), c5[row["sample_id"]]["raw_prediction"].encode())

    def test_28_three_systems_150_predictions(self):
        for system in SYSTEMS: self._require(raw_predictions(system)); self.assertEqual(len(read_jsonl(raw_predictions(system))), 150)
    def test_29_raw_files_immutable(self):
        lock=OUTPUTS / "F12_RAW_PREDICTIONS_LOCK.json"; self._require(lock); value=read_json(lock)
        for system in SYSTEMS: self.assertEqual(sha256_file(raw_predictions(system)), value["systems"][system]["raw_sha256"])
    def test_30_raw_hashes_locked_before_gpt(self):
        lock=OUTPUTS / "F12_RAW_PREDICTIONS_LOCK.json"; self._require(lock); relative=str(lock.relative_to(WORKSPACE)).replace("\\","/"); commits=subprocess.check_output(["git","log","--format=%H","--",relative],cwd=WORKSPACE,text=True).strip(); self.assertTrue(commits)

    def test_31_requested_gpt_snapshot_exact(self): self.assertEqual(self.cfg["evaluator"]["requested_model"], "gpt-4o-2024-08-06")
    def test_32_evaluator_prompt_sha_exact(self): self.assertEqual(sha256_file(EXTRACTION_PROMPT), self.cfg["evaluator"]["prompt_sha256"])
    def test_33_temperature_zero(self): self.assertEqual(self.cfg["evaluator"]["temperature"], 0.0)
    def test_34_max_tokens_256(self): self.assertEqual(self.cfg["evaluator"]["max_tokens"], 256)
    def test_35_top_p_one(self): self.assertEqual(self.cfg["evaluator"]["top_p"], 1)
    def test_36_penalties_zero(self): self.assertEqual((self.cfg["evaluator"]["frequency_penalty"], self.cfg["evaluator"]["presence_penalty"]), (0, 0))
    def test_37_retry_at_most_five(self): self.assertEqual(self.cfg["evaluator"]["maximum_attempts"], 5)
    def test_38_no_manual_score_replacement(self): self.assertNotIn("manual_score", (ROOT / "src" / "f12" / "evaluator.py").read_text(encoding="utf-8").lower())

    def test_39_frozen_answer_eval_implementation(self): self.assertEqual(self.frozen["frozen_answer_eval_source_sha256"], self.cfg["frozen_inputs"]["frozen_answer_eval_source_sha256"])
    def test_40_acc_correctness(self): self.assertEqual(score_answer("5", "5", "Int"), 1.0); self.assertEqual(score_answer("5", "6", "Int"), 0.0)
    def test_41_f1_correctness(self):
        rows=[{"official_score":1.0,"gold_answer":"a","api_extracted_answer":"a"},{"official_score":0.0,"gold_answer":"b","api_extracted_answer":"Not answerable"}]
        self.assertAlmostEqual(aggregate(rows)["f1"], 2/3)
    def test_42_category_metrics_correctness(self): self.assertTrue(in_category({"category_tags":["cross_page","table"]}, "cross_page")); self.assertFalse(in_category({"category_tags":["single_page"]}, "table"))
    def test_43_transition_analysis_correctness(self):
        base={"sample_id":"x","doc_id":"d","question":"q","gold_answer":"a","audited_gold_pages":[0],"ordered_pages":[0],"raw_prediction":"","api_extracted_answer":""}
        value=transitions([{**base,"official_score":0}], [{**base,"official_score":1}], "A", "B"); self.assertEqual(value["classes"]["RESCUE"]["count"],1)

    def _fake_rows(self):
        return [{"official_score":float(i%2),"gold_answer":"a","api_extracted_answer":"a","doc_id":f"d{i//2}","category_tags":["cross_page"]} for i in range(8)]
    def test_44_paired_bootstrap_deterministic(self):
        a=self._fake_rows(); b=[{**x,"official_score":1-x["official_score"]} for x in a]; self.assertEqual(bootstrap(a,b,"acc",7,100),bootstrap(a,b,"acc",7,100))
    def test_45_mcnemar_exact(self):
        a=self._fake_rows(); b=[{**x,"official_score":1-x["official_score"]} for x in a]; self.assertEqual(mcnemar(a,b)["discordant"],8)
    def test_46_document_cluster_bootstrap_deterministic(self):
        a=self._fake_rows(); b=[{**x,"official_score":1-x["official_score"]} for x in a]; self.assertEqual(bootstrap(a,b,"acc",8,100,cluster=True),bootstrap(a,b,"acc",8,100,cluster=True))

    def test_47_latency_captured(self):
        self._require(raw_predictions("C3")); self.assertTrue(all(row["latency_ms"]>0 for row in read_jsonl(raw_predictions("C3"))))
    def test_48_cuda_telemetry_captured(self):
        self._require(raw_predictions("C3")); self.assertTrue(all(row["cuda_telemetry"]["max_reserved_mb"]>0 for row in read_jsonl(raw_predictions("C3"))))
    def test_49_oom_failure_persisted(self):
        self._require(raw_predictions("C3")); self.assertTrue(all("oom" in row and "error" in row and "status" in row for row in read_jsonl(raw_predictions("C3"))))
    def test_50_restart_checkpoint_works(self):
        self._require(OUTPUTS / "f12_generation_runs.jsonl"); events=read_jsonl(OUTPUTS / "f12_generation_runs.jsonl"); self.assertTrue(all(any(x["system"]==s and x["event"]=="completed" for x in events) for s in SYSTEMS))

    def test_51_no_retrieval_rerun_modification(self):
        source="\n".join(path.read_text(encoding="utf-8") for path in (ROOT/"src").rglob("*.py")); self.assertNotIn("ColPaliRuntime",source); self.assertNotIn("BGERuntime",source); self.assertNotIn("score_multi_vector",source)
    def test_52_no_oracle64(self): self.assertFalse(any("oracle" in part for module in self._imports() for part in module.replace("_",".").split(".")))
    def test_53_no_ocr(self): self.assertFalse(any("ocr" == part for module in self._imports() for part in module.replace("_",".").split(".")))
    def test_54_no_agent(self): self.assertFalse(any("agent" == part for module in self._imports() for part in module.replace("_",".").split(".")))
    def test_55_no_prompt_tuning(self): self.assertEqual(prompt_hash(), "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac")
    def test_56_no_model_tuning(self): self.assertEqual(self.cfg["reader"]["model"], "Qwen/Qwen2.5-VL-3B-Instruct")
    def test_57_no_page_budget_tuning(self):
        for system in SYSTEMS:
            self._require(page_inputs(system)); self.assertTrue(all(len(row["ordered_pages"])==(3 if system=="C3" else 5) for row in read_jsonl(page_inputs(system))))
    def test_58_no_beai_modification(self): self.assertFalse(subprocess.check_output(["git","diff","--name-only","f11-final-retrieval-v1","--","BEAI","BE","FE"],cwd=WORKSPACE,text=True).strip())
    def test_59_no_winner_reselection(self): self.assertNotIn("SELECT_", "\n".join(path.read_text(encoding="utf-8") for path in (ROOT/"src").rglob("*.py")))
    def test_60_previous_milestones_immutable(self): self.assertFalse(subprocess.check_output(["git","diff","--name-only","f11-final-retrieval-v1","--","f11_final_retrieval_test","final_heldout_population_f10","v20_protected_fixed_test","v21_adaptive_protected_test","v22_reader64_confirmation_test"],cwd=WORKSPACE,text=True).strip())

    def test_61_required_artifacts_present(self):
        self._require(ROOT/"F12_FINAL_READER64_REPORT.md")
        required=[ROOT/"F12_PREREGISTERED_CONFIG.json",ROOT/"F12_FINAL_READER64_REPORT.md",OUTPUTS/"f12_page_input_verification.json",OUTPUTS/"f12_prediction_reuse_audit.json",OUTPUTS/"F12_RAW_PREDICTIONS_LOCK.json",OUTPUTS/"f12_primary_s3_vs_c5.json",OUTPUTS/"f12_c3_vs_c5.json",OUTPUTS/"f12_c3_vs_s3.json",OUTPUTS/"f12_s3_vs_c5_qa_transitions.json",OUTPUTS/"f12_c3_context_transitions.json",OUTPUTS/"f12_category_metrics.json",OUTPUTS/"f12_significance.json",OUTPUTS/"f12_resource_telemetry.json",OUTPUTS/"f12_deployment_cost_summary.json",OUTPUTS/"f12_answer_schema_example.json",OUTPUTS/"F12_MAIN_FINAL_RESULTS_LOCK.json",OUTPUTS/"f12_experiment_manifest.json",OUTPUTS/"f12_acceptance_verification.json"]+[raw_predictions(s) for s in SYSTEMS]+[extracted_predictions(s) for s in SYSTEMS]+[metrics_path(s) for s in SYSTEMS]
        missing=[str(path) for path in required if not path.is_file()]; self.assertFalse(missing)
    def test_62_json_jsonl_valid(self):
        for path in OUTPUTS.glob("*.json"): json.loads(path.read_text(encoding="utf-8"))
        for path in OUTPUTS.glob("*.jsonl"):
            for line in path.read_text(encoding="utf-8").splitlines(): json.loads(line)
    def test_63_tests_acceptance_pass(self):
        path=OUTPUTS/"f12_acceptance_verification.json"; self._require(path); value=read_json(path); self.assertTrue(value["all_pass"]); self.assertEqual(value.get("test_verification",{}).get("status"),"PASS")
    def test_64_pip_check(self): subprocess.check_call([sys.executable,"-m","pip","check"])


if __name__ == "__main__":
    unittest.main()
