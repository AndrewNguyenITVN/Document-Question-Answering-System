from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f12.finalize import finalize


if __name__ == "__main__":
    print(json.dumps(finalize(), ensure_ascii=False, indent=2))
