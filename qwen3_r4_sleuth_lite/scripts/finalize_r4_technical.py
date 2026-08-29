from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r4tech.finalize import finalize


if __name__ == "__main__":
    result = finalize()
    print(json.dumps(result["gate"], indent=2))

