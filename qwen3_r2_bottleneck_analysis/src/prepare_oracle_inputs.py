from __future__ import annotations

import json

from r2.oracle_inputs import prepare_oracle_manifest


if __name__ == "__main__":
    print(json.dumps(prepare_oracle_manifest(), indent=2))

