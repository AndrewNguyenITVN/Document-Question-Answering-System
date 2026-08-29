from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r41a.preregister import prepare


if __name__ == "__main__":
    result = prepare()
    print(f"preregistered population={result['prereg']['population']['n']}")
    print(f"scientific_config_sha256={result['prereg']['scientific_config_sha256']}")

