from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f12.config import OUTPUTS, PREREGISTERED, WORKSPACE
from f12.io_utils import sha256_file, write_json


commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=WORKSPACE, text=True).strip()
changed = subprocess.check_output(["git", "show", "--format=", "--name-only", commit], cwd=WORKSPACE, text=True)
if "f12_final_reader64_test/F12_PREREGISTERED_CONFIG.json" not in changed:
    raise RuntimeError("HEAD is not the F1.2 preregistration commit")
write_json(OUTPUTS / "f12_preregistration_record.json", {"commit": commit, "config_sha256": sha256_file(PREREGISTERED), "generation_started": False})
print(commit)

