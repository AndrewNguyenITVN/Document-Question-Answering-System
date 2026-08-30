import sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(P/"src"))
from r51.generation import run_generation
print(run_generation())
