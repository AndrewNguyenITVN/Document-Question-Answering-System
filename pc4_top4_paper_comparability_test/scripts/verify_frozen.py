import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pc4.frozen import verify_frozen
if __name__=="__main__": print(verify_frozen())
