from __future__ import annotations
import hashlib,random
from collections import Counter,defaultdict
from .config import EXPOSURE_REGISTRY,SELECTION_CONFIG
from .dataset import Sample,load_samples,tags,verify_dataset
from .io_utils import read_json,write_json

def _rng_for_doc(seed:int,doc_id:str)->random.Random:
    salt=int(hashlib.sha256(doc_id.encode()).hexdigest()[:16],16)
    return random.Random(seed ^ salt)

def _round_robin(queues:dict[str,list[Sample]],doc_order:list[str],limit:int,cap:int,already:Counter|None=None)->list[Sample]:
    counts=Counter() if already is None else Counter(already); out=[]; active=list(doc_order)
    while active and len(out)<limit:
        nxt=[]
        for doc in active:
            if len(out)>=limit: break
            if counts[doc]>=cap or not queues.get(doc): continue
            out.append(queues[doc].pop(0)); counts[doc]+=1
            if queues[doc] and counts[doc]<cap: nxt.append(doc)
        active=nxt
    return out

def build_candidate_plan(output_path) -> dict:
    cfg=read_json(SELECTION_CONFIG); registry=read_json(EXPOSURE_REGISTRY); dataset=verify_dataset(); samples=load_samples()
    exposed_docs={r["doc_id"] for r in registry["records"]}; exposed_samples=set(registry["exposed_sample_ids"])
    by_doc=defaultdict(list)
    for sample in samples:
        if sample.doc_id in exposed_docs or sample.sample_id in exposed_samples: continue
        if not sample.raw_evidence_pages: continue
        by_doc[sample.doc_id].append(sample)
    eligible_docs=sorted(by_doc); rng=random.Random(int(cfg["seed"])); rng.shuffle(eligible_docs)
    doc_order=[]; capacity=0
    for doc in eligible_docs:
        doc_order.append(doc); capacity+=min(len(by_doc[doc]),int(cfg["qa_per_document_cap"]))
        if len(doc_order)>=int(cfg["target_documents"]) and capacity>=int(cfg["target_qa"]): break
    if capacity<int(cfg["target_qa"]): raise RuntimeError(f"Eligible capped capacity {capacity} below target")
    queues={doc:list(rows) for doc,rows in by_doc.items()}
    for doc,queue in queues.items(): _rng_for_doc(int(cfg["seed"]),doc).shuffle(queue)
    primary=_round_robin(queues,doc_order,int(cfg["target_qa"]),int(cfg["qa_per_document_cap"]))
    counts=Counter(x.doc_id for x in primary)
    reserve=_round_robin(queues,doc_order,int(cfg["reserve_qa"]),int(cfg["qa_per_document_cap"]),counts)
    if len(reserve)<int(cfg["reserve_qa"]):
        remaining=[d for d in eligible_docs if d not in doc_order]
        reserve.extend(_round_robin(queues,remaining,int(cfg["reserve_qa"])-len(reserve),int(cfg["qa_per_document_cap"])))
    def row(x,role,order): return {**x.to_dict(),"candidate_role":role,"candidate_order":order,"category_tags":tags(x)}
    plan={"schema_version":1,"dataset":dataset,"seed":cfg["seed"],"algorithm":cfg["selection_algorithm"],"answerable_only":True,"document_first":True,"text_available_used":False,"retrieval_outputs_used":False,"category_optimization":False,"qa_per_document_cap":cfg["qa_per_document_cap"],"target_qa":cfg["target_qa"],"target_documents":cfg["target_documents"],"eligible_document_count":len(eligible_docs),"eligible_qa_count":sum(len(v) for v in by_doc.values()),"exposed_document_count":len(exposed_docs),"selected_document_order":doc_order,"initial_primary":[row(x,"PRIMARY",i) for i,x in enumerate(primary)],"reserve":[row(x,"RESERVE",i) for i,x in enumerate(reserve)]}
    write_json(output_path,plan); return plan
