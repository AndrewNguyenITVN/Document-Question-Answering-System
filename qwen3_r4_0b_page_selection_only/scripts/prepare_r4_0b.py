from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r40b.prepare import prepare

if __name__ == "__main__":
    print(json.dumps(prepare(), indent=2))
