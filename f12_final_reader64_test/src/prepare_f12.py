from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from f12.page_inputs import build_page_inputs


if __name__ == "__main__":
    result = build_page_inputs()
    print(json.dumps({"status": "PASS", "unique_png_files_hashed": result["unique_png_files_hashed"], "s3_identity": {k: v for k, v in result["s3_identity"].items() if k != "records"}}, indent=2))
