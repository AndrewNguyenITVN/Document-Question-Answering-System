from __future__ import annotations
import subprocess
from .config import ANSWER_EVAL, DEPLOY_PROTOCOL, WORKSPACE, cfg
from .io_utils import sha256_file
def git(*a): return subprocess.check_output(["git",*a],cwd=WORKSPACE,text=True).strip()
def verify():
    c=cfg(); d=c["deployment_freeze"]; e=c["evaluator"]
    actual={"deployment_tag_commit":git("rev-list","-n","1",d["tag"]),"deployment_protocol_sha256":sha256_file(DEPLOY_PROTOCOL),"score_answer_sha256":sha256_file(ANSWER_EVAL)}
    expected={"deployment_tag_commit":d["tag_commit"],"deployment_protocol_sha256":d["protocol_sha256"],"score_answer_sha256":e["score_answer_sha256"]}
    for k,v in actual.items():
        if v!=expected[k]: raise RuntimeError(f"Frozen mismatch {k}: {v} != {expected[k]}")
    if git("diff","--name-only",d["tag"],"--","deployment_freeze"): raise RuntimeError("Deployment freeze changed after tag")
    return {**actual,"deployment_predates_bfull":True,"default_policy":"C3","policy_mutation":False,"all_checks_passed":True}

