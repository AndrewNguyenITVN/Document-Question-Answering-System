from __future__ import annotations

import json

from r2.r21_analysis import analyze_r21


if __name__ == "__main__":
    result = analyze_r21()
    print(json.dumps({
        "oracle": result["metrics"]["qwen3_gold_page_oracle"],
        "delta": result["metrics"]["oracle_minus_c3"],
        "mcnemar": result["statistics"]["mcnemar"],
    }, indent=2))

