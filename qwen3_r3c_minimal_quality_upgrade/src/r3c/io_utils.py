import hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
def now(): return datetime.now(timezone.utc).isoformat()
def read_json(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def read_jsonl(p):
    p=Path(p); return [] if not p.is_file() else [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def write_json(p,v): p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def write_jsonl(p,rows): p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows),encoding="utf-8")
def append_jsonl(p,r): p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); f=p.open("a",encoding="utf-8",newline="\n"); f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n"); f.close()
def sha256_file(p):
    h=hashlib.sha256(); f=Path(p).open("rb")
    for c in iter(lambda:f.read(1048576),b""): h.update(c)
    f.close(); return h.hexdigest()
def canonical_sha(v): return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def git(*args):
    from .config import WORKSPACE
    return subprocess.run(["git",*args],cwd=WORKSPACE,text=True,capture_output=True,check=True).stdout.strip()
