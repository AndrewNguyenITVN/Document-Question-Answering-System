import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
from f10.audit import create_audit_package
from f10.config import OUTPUTS
from f10.selection import build_candidate_plan

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("command",choices=("select","audit-package")); p.add_argument("--no-render",action="store_true"); a=p.parse_args(); plan=OUTPUTS/"final_candidate_plan.json"
    result=build_candidate_plan(plan) if a.command=="select" else create_audit_package(plan,not a.no_render)
    print(json.dumps({"command":a.command,"primary":len(result.get("initial_primary",[])),"reserve":len(result.get("reserve",[])),"audit_records":result.get("record_count")},indent=2))
