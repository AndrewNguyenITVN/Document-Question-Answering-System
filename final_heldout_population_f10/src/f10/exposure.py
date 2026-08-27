from __future__ import annotations
import json,re
from collections import defaultdict
from pathlib import Path
from .config import *
from .dataset import load_samples, verify_dataset
from .io_utils import canonical_json_sha, write_json

SAMPLE_RE=re.compile(r"mmlb-\d{4}-[0-9a-f]{10}")
TEXT_SUFFIXES={".md",".py",".html",".txt",".json",".jsonl"}

def _semantic_ids(value, sample_ids:set[str], doc_ids:set[str], key:str=""):
    if isinstance(value,dict):
        for k,v in value.items():
            kl=k.lower()
            if kl in {"pdf_sha256","artifact_sha256"}: continue
            if kl=="doc_id" and isinstance(v,str): doc_ids.add(v)
            elif kl in {"doc_ids","selected_document_pool","selected_doc_ids","document_ids"} and isinstance(v,list): doc_ids.update(x for x in v if isinstance(x,str))
            if "sample_id" in kl:
                if isinstance(v,str): sample_ids.add(v)
                elif isinstance(v,list): sample_ids.update(x for x in v if isinstance(x,str))
            _semantic_ids(v,sample_ids,doc_ids,kl)
    elif isinstance(value,list):
        for item in value: _semantic_ids(item,sample_ids,doc_ids,key)

def build_registry() -> dict:
    dataset=verify_dataset(); samples=load_samples(); by_sample={x.sample_id:x.doc_id for x in samples}; canonical={x.doc_id.lower():x.doc_id for x in samples}
    sources=defaultdict(set); selected=defaultdict(bool); inspected=defaultdict(bool); exposed_samples=set(); used_files=[]; uncertain=[]
    for root_name in PRIOR_ROOTS:
        root=WORKSPACE/root_name
        for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES and "data\\MMLongBench-Doc" not in str(p)):
            rel=str(path.relative_to(WORKSPACE)).replace("\\","/"); local_samples=set(); local_docs=set(); text=""
            try: text=path.read_text(encoding="utf-8",errors="replace")
            except OSError: continue
            if path.suffix.lower() in {".json",".jsonl"}:
                try:
                    values=[json.loads(line) for line in text.splitlines() if line.strip()] if path.suffix.lower()==".jsonl" else [json.loads(text)]
                    for value in values: _semantic_ids(value,local_samples,local_docs)
                except (json.JSONDecodeError,ValueError): pass
            local_samples.update(SAMPLE_RE.findall(text))
            if path.suffix.lower() not in {".json",".jsonl"}:
                lower=text.lower()
                local_docs.update(name for key,name in canonical.items() if key in lower)
            for sid in list(local_samples):
                if sid in by_sample: local_docs.add(by_sample[sid]); exposed_samples.add(sid)
            valid=[]
            for doc in local_docs:
                name=canonical.get(doc.lower())
                if name: valid.append(name)
                else: uncertain.append({"source":rel,"unresolved_doc_reference":doc})
            if not valid: continue
            used_files.append(rel); lower_rel=rel.lower(); is_manual=any(x in lower_rel for x in ("audit","error_analysis","diagnostic","qualitative","report")); is_selected=any(x in lower_rel for x in ("population","prediction","retrieval","ranking","sample_ids","selection","metrics","oracle"))
            for doc in valid:
                sources[doc].add(rel); selected[doc]=selected[doc] or is_selected; inspected[doc]=inspected[doc] or is_manual
    records=[{"doc_id":doc,"exposure_sources":sorted(sources[doc]),"selected_in_prior_population":bool(selected[doc]),"manually_inspected":bool(inspected[doc])} for doc in sorted(sources)]
    registry={"schema_version":1,"construction_policy":"Conservative union of canonical doc_id and stable sample_id references in all prior thesis project artifacts; uncertain exposure is excluded from final eligibility.","dataset":dataset,"total_exposed_documents":len(records),"total_exposed_samples":len(exposed_samples),"sources_used":sorted(set(used_files)),"uncertain_references":uncertain,"records":records,"exposed_sample_ids":sorted(exposed_samples)}
    registry["registry_canonical_sha256"]=canonical_json_sha({k:v for k,v in registry.items() if k!="registry_canonical_sha256"})
    write_json(EXPOSURE_REGISTRY,registry); return registry
