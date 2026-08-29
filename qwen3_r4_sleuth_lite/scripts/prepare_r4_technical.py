from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r4tech.prepare import prepare


if __name__ == "__main__":
    result = prepare()
    print(f"prepared {result['population']['n']} non-final150 technical cases")
    print(f"screen_prompt_sha256={result['screen_config']['screen']['prompt_sha256']}")

