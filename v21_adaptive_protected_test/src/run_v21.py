from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v21.experiment import run

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
