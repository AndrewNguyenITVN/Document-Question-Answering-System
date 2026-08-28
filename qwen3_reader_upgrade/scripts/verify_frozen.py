from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from r1.frozen import verify_frozen
print(verify_frozen())

