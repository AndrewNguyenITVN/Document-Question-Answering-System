from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r41a.finalize import finalize


if __name__ == "__main__":
    outcome = finalize()
    print(
        json.dumps(
            {
                "decision": outcome["result"]["decision"],
                "metrics": outcome["result"]["metrics"],
                "acceptance": {"passed": outcome["acceptance"]["passed"], "required": outcome["acceptance"]["required"]},
                "main_lock_sha256": outcome["main_lock_sha256"],
            },
            indent=2,
        )
    )

