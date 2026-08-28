import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from bfull.dataset import verify_dataset
from bfull.frozen import verify
if __name__=="__main__": print({"frozen":verify(),"dataset":verify_dataset()})
