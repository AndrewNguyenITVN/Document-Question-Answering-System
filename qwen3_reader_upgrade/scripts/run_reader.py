from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from r1.generation import generate
if len(sys.argv) != 2:
    raise SystemExit("Usage: run_reader.py C3|C4")
print(generate(sys.argv[1]))

