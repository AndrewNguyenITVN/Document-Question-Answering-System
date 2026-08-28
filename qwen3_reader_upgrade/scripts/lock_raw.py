from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from r1.generation import lock_raw
if len(sys.argv) != 2:
    raise SystemExit("Usage: lock_raw.py C3|C4")
print(lock_raw(sys.argv[1]))

