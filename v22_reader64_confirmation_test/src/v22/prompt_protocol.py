from __future__ import annotations
from .io_utils import canonical_hash

PROTOCOL={"role":"user","content_pattern":[
    {"repeat_for_each_page":[{"type":"text","text":"Retrieved page rank {rank_1_based}:"},{"type":"image"}]},
    {"type":"text","text":"Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"}]}

def prompt_hash(): return canonical_hash(PROTOCOL)
def messages(question:str,page_count:int):
    content=[]
    for rank in range(page_count): content.extend([{"type":"text","text":f"Retrieved page rank {rank+1}:"},{"type":"image"}])
    content.append({"type":"text","text":f"Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"})
    return [{"role":"user","content":content}]
