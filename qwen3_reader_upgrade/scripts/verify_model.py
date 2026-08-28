from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from r1.model_verify import download_and_verify
print(download_and_verify())

