from __future__ import annotations
import hashlib,json,os
from pathlib import Path
def sha256_file(path:Path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda:f.read(1024*1024),b""): h.update(c)
    return h.hexdigest()
def canonical_sha(v): return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def text_sha(v): return hashlib.sha256(v.encode()).hexdigest()
def read_json(p): return json.loads(p.read_text(encoding="utf-8"))
def read_jsonl(p): return [] if not p.exists() else [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def write_json(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+".tmp"); t.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); os.replace(t,p)
def write_jsonl(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+".tmp"); t.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8"); os.replace(t,p)
def append_jsonl(p,row):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("a",encoding="utf-8",newline="\n") as f: f.write(json.dumps(row,ensure_ascii=False)+"\n"); f.flush(); os.fsync(f.fileno())

