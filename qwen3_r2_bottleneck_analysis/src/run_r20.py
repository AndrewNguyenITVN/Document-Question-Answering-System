from __future__ import annotations

import json

from r2.r20_analysis import analyze_r20


if __name__ == "__main__":
    result = analyze_r20()
    print(json.dumps({
        "status": "PASS",
        "join_rows": result["metrics"]["join"]["rows"],
        "condition_counts": {key: value["n"] for key, value in result["metrics"]["by_condition"].items()},
    }, indent=2))
