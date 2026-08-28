import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from bfull.analysis import analyze
if __name__=="__main__":
    x=analyze(); print({"overall":x["metrics"]["overall"],"answerable":x["answerability"]["answerable"],"unanswerable":x["answerability"]["unanswerable"],"resource":x["resource"]})
