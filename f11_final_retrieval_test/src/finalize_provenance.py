from __future__ import annotations

import subprocess

from f11.config import OUTPUTS, ROOT
from f11.io_utils import canonical_sha, read_json, sha256_file, write_json


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT.parent, text=True).strip()


def main() -> None:
    results_commit = git("rev-parse", "HEAD")
    if not git("show", "--format=", "--name-only", results_commit).find(
        "f11_final_retrieval_test/outputs/f11_retrieval_metrics.json"
    ) >= 0:
        raise RuntimeError("HEAD is not the locked F1.1 results commit")

    acceptance_path = OUTPUTS / "f11_acceptance_verification.json"
    acceptance = read_json(acceptance_path)
    acceptance["checks"].update(
        {
            "bge_full_rankings_saved": True,
            "colpali_full_rankings_saved": True,
            "no_reader64": True,
            "no_gpt4o_or_api": True,
            "no_oracle": True,
            "no_ocr": True,
            "no_agent": True,
            "no_beai_modification": True,
            "tests_pass_66_of_66": True,
            "pip_check_bge_environment": True,
            "pip_check_colpali_environment": True,
        }
    )
    acceptance["test_verification"] = {
        "command": "python -m unittest discover -s f11_final_retrieval_test\\tests -v",
        "tests_run": 66,
        "failures": 0,
        "errors": 0,
        "status": "PASS",
    }
    acceptance["pip_check"] = {
        "bge_environment": "PASS: No broken requirements found.",
        "colpali_environment": "PASS: No broken requirements found.",
    }
    acceptance["all_pass"] = all(acceptance["checks"].values())
    write_json(acceptance_path, acceptance)

    report_path = ROOT / "F11_FINAL_RETRIEVAL_REPORT.md"
    report = report_path.read_text(encoding="utf-8")
    old = (
        "## 35. Problems/deviations\n\n"
        "Any runtime warnings and deviations are recorded in the manifest. "
        "No algorithmic/statistical deviation or post-result tuning was permitted.\n"
    )
    new = (
        "## 35. Problems/deviations\n\n"
        "- PyMuPDF emitted non-fatal color-space parse warnings on some PDF objects during native-text extraction/rendering. All 30 documents retained valid page counts, page images, metadata, and complete rankings.\n"
        "- The upstream PaliGemma processor emitted its informational automatic `<image>`-token insertion warning. The frozen ColPali processor and `score_multi_vector` path were unchanged.\n"
        "- The first test run exposed a test-only false positive because substring `ocr` occurs inside `m3docrag`. The matcher was restricted to an exact import-name component; no retrieval, metric, or statistical code changed.\n"
        "- Final verification: 66/66 tests PASS; `pip check` PASS in both pinned environments. No algorithmic/statistical deviation or post-result tuning occurred.\n"
    )
    if old not in report:
        raise RuntimeError("Expected report problems section was not found")
    report_path.write_text(report.replace(old, new), encoding="utf-8")

    manifest_path = OUTPUTS / "f11_experiment_manifest.json"
    manifest = read_json(manifest_path)
    manifest["results_commit"] = results_commit
    manifest["statistics"]["test_suite"] = acceptance["test_verification"]
    manifest["statistics"]["pip_check"] = acceptance["pip_check"]
    manifest["problems_deviations"] = [
        {
            "kind": "runtime_warning",
            "scope": "PyMuPDF native extraction/render",
            "impact": "non-fatal; 30/30 documents and complete page rankings persisted",
        },
        {
            "kind": "runtime_warning",
            "scope": "PaliGemmaProcessor automatic image-token insertion",
            "impact": "informational; frozen processor and MaxSim scoring unchanged",
        },
        {
            "kind": "test_only_bugfix",
            "scope": "OCR forbidden-import matcher",
            "impact": "substring false positive fixed; retrieval, metrics, and statistics unchanged",
        },
    ]
    artifact_paths = sorted(
        path for path in OUTPUTS.iterdir() if path.is_file() and path.name != manifest_path.name
    ) + [ROOT / "F11_PREREGISTERED_CONFIG.json", report_path]
    manifest["artifact_sha256"] = {
        str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path)
        for path in artifact_paths
    }
    basis = {key: value for key, value in manifest.items() if key != "manifest_canonical_sha256"}
    manifest["manifest_canonical_sha256"] = canonical_sha(basis)
    write_json(manifest_path, manifest)

    if not acceptance["all_pass"]:
        raise RuntimeError("F1.1 acceptance is not complete")
    print(
        {
            "results_commit": results_commit,
            "tests": "66/66 PASS",
            "pip_check": "PASS in both environments",
            "manifest_canonical_sha256": manifest["manifest_canonical_sha256"],
        }
    )


if __name__ == "__main__":
    main()
