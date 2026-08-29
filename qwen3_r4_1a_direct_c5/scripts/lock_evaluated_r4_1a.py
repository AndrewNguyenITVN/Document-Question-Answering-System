from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r41a.evaluator import lock_evaluated


if __name__ == "__main__":
    print(json.dumps(lock_evaluated(), indent=2))

