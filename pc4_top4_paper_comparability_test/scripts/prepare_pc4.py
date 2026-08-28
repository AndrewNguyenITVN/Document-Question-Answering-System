import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pc4.prepare import build_blind
from pc4.retrieval import evaluate
if __name__=="__main__":
    print(build_blind())
    print(evaluate()["overall"])

