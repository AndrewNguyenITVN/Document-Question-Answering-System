from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f13.config import OUTPUTS
from f13.frozen import git
from f13.io_utils import write_json

write_json(OUTPUTS / "f13_preregistration_record.json", {"commit": git("rev-parse", "HEAD"), "recorded_utc": datetime.now(timezone.utc).isoformat()})

