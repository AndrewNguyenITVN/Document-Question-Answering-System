from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f13.finalize import finalize

print(json.dumps(finalize(), indent=2))

