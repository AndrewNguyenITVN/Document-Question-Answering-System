from __future__ import annotations

import json

from r2.feasibility import run_feasibility


if __name__ == "__main__":
    result = run_feasibility()
    print(json.dumps(result, indent=2))
    if result["status"] != "PASS_1_TO_6_PAGES":
        raise SystemExit(2)
