import argparse
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
from r50r.finalize import finalize

parser = argparse.ArgumentParser()
parser.add_argument("--tests-pass", action="store_true")
parser.add_argument("--pip-check-pass", action="store_true")
args = parser.parse_args()
print(finalize(args.tests_pass, args.pip_check_pass)["decision"])
