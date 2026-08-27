import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from f10.exposure import build_registry
if __name__=="__main__": print(json.dumps({k:v for k,v in build_registry().items() if k in ("total_exposed_documents","total_exposed_samples","registry_canonical_sha256")},indent=2))
