from __future__ import annotations

import json

from r2.evaluator import evaluate_oracle


if __name__ == "__main__":
    print(json.dumps(evaluate_oracle(), indent=2))

