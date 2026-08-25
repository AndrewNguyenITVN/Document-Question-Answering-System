from __future__ import annotations
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
from v22.generation import generate,build_s3
from v22.evaluator import extract
from v22.analysis import run_analysis

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    g=sub.add_parser('generate'); g.add_argument('--system',choices=['c3','c5','p1'],required=True)
    e=sub.add_parser('extract'); e.add_argument('--system',choices=['c3','c5','p1','s3'],required=True)
    sub.add_parser('build-s3'); sub.add_parser('analyze'); args=p.parse_args()
    result=generate(args.system) if args.command=='generate' else extract(args.system) if args.command=='extract' else build_s3() if args.command=='build-s3' else run_analysis()
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
