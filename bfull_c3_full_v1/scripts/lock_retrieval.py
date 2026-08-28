import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from bfull.indexing import lock_retrieval
if __name__=="__main__": print(lock_retrieval())
