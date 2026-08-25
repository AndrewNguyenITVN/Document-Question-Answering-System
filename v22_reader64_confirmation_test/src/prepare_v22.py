from __future__ import annotations
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
from v22.prepare import build_pages
if __name__=='__main__': print(json.dumps(build_pages(),indent=2))
