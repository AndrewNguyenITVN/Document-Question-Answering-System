import argparse,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/"src"))
from r51.finalize import finalize
a=argparse.ArgumentParser();a.add_argument("--tests-pass",action="store_true");a.add_argument("--pip-pass",action="store_true");x=a.parse_args();print(finalize(x.tests_pass,x.pip_pass)["decision"])
