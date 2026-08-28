from __future__ import annotations
import statistics
from .config import C4_PAGES, F11O, OUTPUTS, POPULATION
from .io_utils import read_json, read_jsonl, write_json

CATEGORIES = ("single_page", "cross_page", "text_layout", "table", "chart_figure")
def in_category(row, cat): return cat in set(row["category_tags"])

def metric(rows, budget=4):
    def one(row, k):
        got, gold = row["ordered_pages"][:k], set(row["audited_gold_pages"])
        found = gold.intersection(got)
        return bool(found), len(found)/len(gold), gold.issubset(got)
    out = {"samples": len(rows), "selected_page_budget": budget}
    for k in (1,3,4):
        vals = [one(r,k) for r in rows]
        out[f"hit@{k}"] = statistics.fmean(x[0] for x in vals)
        out[f"recall@{k}"] = statistics.fmean(x[1] for x in vals)
        out[f"all_evidence_recall@{k}"] = statistics.fmean(x[2] for x in vals)
    rr=[]
    for r in rows:
        gold=set(r["audited_gold_pages"]); rank=next((i for i,p in enumerate(r["ordered_pages"][:4],1) if p in gold),None); rr.append(0 if rank is None else 1/rank)
    out["mrr@4"] = statistics.fmean(rr)
    return out

def evaluate():
    pop=read_json(POPULATION); pages=read_jsonl(C4_PAGES)
    if len(pages)!=150: raise RuntimeError("C4 page artifact incomplete")
    rows=[]
    for meta,page in zip(pop,pages):
        if meta["sample_id"]!=page["sample_id"]: raise RuntimeError("Population order mismatch")
        rows.append({**page,"audited_gold_pages":meta["audited_evidence_pages"],"category_tags":meta["category_tags"]})
    c4={"overall":metric(rows),"categories":{c:metric([r for r in rows if in_category(r,c)]) for c in CATEGORIES}}
    frozen=read_json(F11O/"f11_retrieval_metrics.json")
    table={s:{"pages":3 if s=="C3" else 5,"hit":frozen[s]["overall"][f"hit@{3 if s=='C3' else 5}"],"recall":frozen[s]["overall"][f"recall@{3 if s=='C3' else 5}"],"all_evidence":frozen[s]["overall"][f"all_evidence_recall@{3 if s=='C3' else 5}"],"mrr":frozen[s]["overall"][f"mrr@{3 if s=='C3' else 5}"]} for s in ("C3","C5")}
    table["C4"]={"pages":4,"hit":c4["overall"]["hit@4"],"recall":c4["overall"]["recall@4"],"all_evidence":c4["overall"]["all_evidence_recall@4"],"mrr":c4["overall"]["mrr@4"]}
    table={k:table[k] for k in ("C3","C4","C5")}
    result={"system":"C4","gold_loaded_only_after_c4_pages_frozen":True,**c4,"selected_budget_table":table}
    write_json(OUTPUTS/"pc4_c4_retrieval_metrics.json",result); return result

