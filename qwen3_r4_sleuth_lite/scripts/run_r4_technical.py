from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r4tech.run import run


if __name__ == "__main__":
    result = run()
    print(f"completed sleuth={len(result['sleuth'])} direct={len(result['direct'])}")

