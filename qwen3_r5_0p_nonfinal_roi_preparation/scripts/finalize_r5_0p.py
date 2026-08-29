import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from r50p.finalize import finalize


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tests-pass", action="store_true")
    parser.add_argument("--pip-check-pass", action="store_true")
    args = parser.parse_args()
    print(finalize(args.tests_pass, args.pip_check_pass)["decision"])
