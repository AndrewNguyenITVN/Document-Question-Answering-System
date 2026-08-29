from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r40b.stage_a import run_stage_a

if __name__ == "__main__":
    print(json.dumps(run_stage_a(), indent=2))
