from __future__ import annotations

import json

from r2.generation import generate_oracle


if __name__ == "__main__":
    print(json.dumps(generate_oracle(), indent=2))

