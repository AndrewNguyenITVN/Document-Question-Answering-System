from __future__ import annotations

import re
import subprocess
import sys

from .config import OUTPUTS, ROOT
from .io_utils import read_json, sha256, write_json


def finalize() -> dict:
    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-v"],
                           cwd=ROOT.parent, text=True, capture_output=True)
    pip = subprocess.run([sys.executable, "-m", "pip", "check"], cwd=ROOT.parent, text=True, capture_output=True)
    if tests.returncode or pip.returncode:
        raise RuntimeError(f"Verification failed\n{tests.stdout}\n{tests.stderr}\n{pip.stdout}\n{pip.stderr}")
    acceptance_path = OUTPUTS / "v21_acceptance_verification.json"
    acceptance = read_json(acceptance_path)
    acceptance["checks"]["tests_pass"] = True
    acceptance["checks"]["pip_check_pass"] = True
    acceptance["tests_pass"] = True; acceptance["pip_check_pass"] = True
    acceptance["test_count"] = tests.stderr.count(" ... ok") + tests.stdout.count(" ... ok")
    acceptance["all_pass"] = all(acceptance["checks"].values())
    write_json(acceptance_path, acceptance)
    report_path = ROOT / "V21_ADAPTIVE_PROTECTED_REPORT.md"
    report = report_path.read_text(encoding="utf-8")
    passed, total = sum(acceptance["checks"].values()), len(acceptance["checks"])
    report = re.sub(r"Acceptance: \d+/\d+ checks passed\.", f"Acceptance: {passed}/{total} checks passed; {acceptance['test_count']} tests and pip check passed.", report)
    report_path.write_text(report, encoding="utf-8")
    manifest_path = OUTPUTS / "v21_experiment_manifest.json"; manifest = read_json(manifest_path)
    artifact_paths = sorted(path for path in OUTPUTS.iterdir() if path.is_file() and path.name != manifest_path.name) + [report_path]
    manifest["verification"] = {"tests_pass": True, "test_count": acceptance["test_count"], "pip_check_pass": True}
    manifest["artifact_sha256"] = {str(path.relative_to(ROOT)): sha256(path) for path in artifact_paths}
    write_json(manifest_path, manifest)
    return {"tests_pass": True, "test_count": acceptance["test_count"], "pip_check_pass": True,
            "acceptance_pass": acceptance["all_pass"]}
