from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f12.evaluator import extract
from f12.generation import generate, lock_raw_predictions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("generate", "extract", "lock-raw"))
    parser.add_argument("system", nargs="?", choices=("C3", "C5", "S3"))
    args = parser.parse_args()
    if args.command == "lock-raw":
        result = lock_raw_predictions()
    elif args.system is None:
        parser.error("system is required")
    elif args.command == "generate":
        result = generate(args.system)
    else:
        result = extract(args.system)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
