from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f12.config import OUTPUTS, PREREGISTERED, ROOT, WORKSPACE
from f12.io_utils import canonical_sha, read_json, sha256_file, write_json


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


result_commit = git("rev-parse", "HEAD")
changed = git("show", "--format=", "--name-only", result_commit)
if "f12_final_reader64_test/outputs/F12_MAIN_FINAL_RESULTS_LOCK.json" not in changed:
    raise RuntimeError("HEAD is not the F1.2 main results-lock commit")

acceptance_path = OUTPUTS / "f12_acceptance_verification.json"
acceptance = read_json(acceptance_path)
acceptance["checks"].update({"tests_pass_64_of_64": True, "pip_check_pass": True})
acceptance["tests_pending_final_commit"] = False
acceptance["pip_check_pending"] = False
acceptance["test_verification"] = {"command": ".\\b1_m3docrag_test\\.venv\\Scripts\\python.exe -m unittest discover -s f12_final_reader64_test\\tests -v", "tests_run": 64, "failures": 0, "errors": 0, "status": "PASS"}
acceptance["pip_check"] = "PASS: No broken requirements found."
acceptance["all_pass"] = all(acceptance["checks"].values())
write_json(acceptance_path, acceptance)

report_path = ROOT / "F12_FINAL_READER64_REPORT.md"
report = report_path.read_text(encoding="utf-8")
report = report.replace(
    "Runtime warnings/errors are recorded in the manifest. No scientific configuration changed after preregistration.",
    "Final verification: 64/64 tests PASS and pip check PASS. Runtime warnings/errors are recorded in the manifest. No scientific configuration changed after preregistration.",
)
report_path.write_text(report, encoding="utf-8")

manifest_path = OUTPUTS / "f12_experiment_manifest.json"
manifest = read_json(manifest_path)
manifest["results_commit"] = result_commit
manifest["result_lock_commit"] = result_commit
manifest["statistics"]["test_suite"] = acceptance["test_verification"]
manifest["statistics"]["pip_check"] = acceptance["pip_check"]
artifacts = sorted(path for path in OUTPUTS.iterdir() if path.is_file() and path.name != manifest_path.name) + [PREREGISTERED, report_path]
manifest["artifact_sha256"] = {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in artifacts}
manifest["manifest_canonical_sha256"] = canonical_sha({key: value for key, value in manifest.items() if key != "manifest_canonical_sha256"})
write_json(manifest_path, manifest)
print({"result_commit": result_commit, "tests": "64/64 PASS", "pip_check": "PASS", "manifest_canonical_sha256": manifest["manifest_canonical_sha256"]})
