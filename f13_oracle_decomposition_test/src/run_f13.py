from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f13.evaluator import extract
from f13.generation import generate, lock_raw

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=("generate", "lock-raw", "extract"))
args = parser.parse_args()
result = generate() if args.command == "generate" else lock_raw() if args.command == "lock-raw" else extract()
print(json.dumps(result, indent=2))

