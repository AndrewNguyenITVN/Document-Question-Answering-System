from __future__ import annotations
from collections import Counter
from pathlib import Path
from .audit import ACCEPTED,EXCLUDED,validate_audit
from .config import *
from .dataset import load_samples,tags,verify_dataset
from .io_utils import canonical_json_sha,read_json,sha256,write_json

def freeze_population(plan_path:Path)->dict:
    plan=read_json(plan_path); registry=read_json(AUDIT/"final_heldout_page_corrections.json"); validate_audit(registry)
    if any(r["status"]=="PENDING" for r in registry["records"]): raise RuntimeError("Audit is incomplete")
    audits={r["sample_id"]:r for r in registry["records"]}; cfg=read_json(SELECTION_CONFIG); original_sha=sha256(SAMPLES); exposed=read_json(EXPOSURE_REGISTRY); exposed_docs={r["doc_id"] for r in exposed["records"]}; exposed_samples=set(exposed["exposed_sample_ids"])
    selected=[]; exclusions=[]; replacements=[]; counts=Counter(); reserve_iter=iter(plan["reserve"])
    def include(candidate,replacement_for=None):
        audit=audits[candidate["sample_id"]]
        if audit["status"] not in ACCEPTED: return False
        if counts[candidate["doc_id"]]>=int(cfg["qa_per_document_cap"]): return False
        row={k:candidate[k] for k in ("sample_id","source_index","doc_id","question","answer","answer_format","raw_evidence_pages","evidence_sources","doc_type","category_tags")}; row["audited_evidence_pages"]=audit["audited_evidence_pages"]; row["audit_status"]=audit["status"]; row["replacement_for"]=replacement_for
        selected.append(row); counts[candidate["doc_id"]]+=1; audit["included_final"]=True; audit["replacement_for"]=replacement_for
        if replacement_for: replacements.append({"replacement_for":replacement_for,"replacement_sample_id":candidate["sample_id"]})
        return True
    for primary in plan["initial_primary"]:
        audit=audits[primary["sample_id"]]
        if include(primary): continue
        exclusions.append({"sample_id":primary["sample_id"],"doc_id":primary["doc_id"],"status":audit["status"],"reason":audit["reason"],"candidate_role":"PRIMARY"})
        replaced=False
        for reserve in reserve_iter:
            ra=audits[reserve["sample_id"]]
            if include(reserve,primary["sample_id"]): replaced=True; break
            exclusions.append({"sample_id":reserve["sample_id"],"doc_id":reserve["doc_id"],"status":ra["status"],"reason":ra["reason"],"candidate_role":"RESERVE"})
        if not replaced: break
    remaining_reserve=[]
    for reserve in reserve_iter:
        audit=audits[reserve["sample_id"]]
        remaining_reserve.append({"sample_id":reserve["sample_id"],"doc_id":reserve["doc_id"],"status":audit["status"],"audited_evidence_pages":audit["audited_evidence_pages"]})
    docs=sorted({x["doc_id"] for x in selected}); decision="FINAL_HELDOUT_POPULATION_FROZEN" if len(selected)>=int(cfg["target_qa"]) and len(docs)>=int(cfg["minimum_documents"]) else "FINAL_POPULATION_TARGET_NOT_REACHED"
    if set(docs)&exposed_docs or {x["sample_id"] for x in selected}&exposed_samples: raise RuntimeError("Exposure overlap")
    if sha256(SAMPLES)!=original_sha or original_sha!=EXPECTED_QA_SHA256: raise RuntimeError("Dataset mutation detected")
    registry["records"]=[audits[r["sample_id"]] for r in registry["records"]]; registry["audit_canonical_sha256"]=canonical_json_sha({k:v for k,v in registry.items() if k!="audit_canonical_sha256"}); write_json(AUDIT/"final_heldout_page_corrections.json",registry)
    write_json(OUTPUTS/"final_heldout_population.json",selected); write_json(OUTPUTS/"final_heldout_exclusions.json",{"records":exclusions,"replacements":replacements}); write_json(OUTPUTS/"final_heldout_reserve.json",remaining_reserve); write_json(OUTPUTS/"final_heldout_document_list.json",docs)
    result={"decision":decision,"qa_count":len(selected),"document_count":len(docs),"qa_per_document":{"min":min(counts.values()) if counts else 0,"average":sum(counts.values())/len(counts) if counts else 0,"max":max(counts.values()) if counts else 0},"exclusion_count":len(exclusions),"replacement_count":len(replacements),"dataset":verify_dataset()}
    return result
