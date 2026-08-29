from pathlib import Path
from .config import PROMPT_B
from .io_utils import sha256_file

ARM_A_INSTRUCTION="Answer the question briefly using only the retrieved pages and the supplementary automatic ROI. If the answer is absent, say Not answerable.\nQuestion: {question}"
def prompt_b_sha(): return sha256_file(PROMPT_B)
def arm_a_messages(question,full,roi,meta):
    content=[]
    for i,img in enumerate(full,1): content += [{"type":"text","text":f"Retrieved page rank {i}:"},{"type":"image","image":img}]
    content += [{"type":"text","text":f"Supplementary automatic high-resolution ROI from retrieved page rank {meta['c3_page_rank']}:"},{"type":"image","image":roi},{"type":"text","text":ARM_A_INSTRUCTION.format(question=question)}]
    return [{"role":"user","content":content}]
def arm_b_messages(question,images):
    content=[]
    for i,img in enumerate(images,1): content += [{"type":"text","text":f"Retrieved page rank {i}:"},{"type":"image","image":img}]
    template=PROMPT_B.read_text(encoding="utf-8").strip(); content.append({"type":"text","text":template.replace("{question}",question)})
    return [{"role":"user","content":content}]
