from __future__ import annotations
import ast,math,re

def levenshtein_distance(s1,s2):
    if len(s1)>len(s2): s1,s2=s2,s1
    distances=list(range(len(s1)+1))
    for i2,c2 in enumerate(s2):
        nxt=[i2+1]
        for i1,c1 in enumerate(s1): nxt.append(distances[i1] if c1==c2 else 1+min(distances[i1],distances[i1+1],nxt[-1]))
        distances=nxt
    return distances[-1]
def anls_compute(g,p,threshold=.5):
    length=max(len(g.upper()),len(p.upper())); value=0 if length==0 else levenshtein_distance(g,p)/length; score=1-value
    return 0.0 if score<=threshold else score
def clean_string(v):
    text=re.sub(r'\s*\([^)]*\)','',str(v).lower().strip()).strip(); text=re.sub(r'^[\'\"]|[\'\"]$','',text).strip(); return text.lstrip('$').strip().rstrip('%').strip()
def is_exact_match(text):
    return bool('https://' in text or text.endswith('.py') or text.endswith('ipynb') or text.startswith('page') or re.fullmatch(r'\b\d+(-\d+|\s\d+)?\b',text) or 'a.m.' in text or 'p.m.' in text or re.fullmatch(r'\b\d{4}[-\s]\d{2}[-\s]\d{2}\b',text) or re.fullmatch(r'\b\d{4}[-\s]\d{2}\b',text) or re.fullmatch(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',text))
def _float_equal(r,p,percentage=False):
    try: r=float(str(r).strip().rstrip('%').strip()); p=float(str(p).strip().rstrip('%').strip())
    except (TypeError,ValueError): return False
    return any(math.isclose(x,p,rel_tol=.01) for x in ([r/100,r,r*100] if percentage else [r]))
def score_answer(gold,prediction,answer_format):
    if answer_format=='Int':
        try: return float(int(gold)==int(float(str(prediction))))
        except (TypeError,ValueError): return 0.0
    if answer_format=='Float': return float(_float_equal(clean_string(gold),clean_string(prediction),True))
    if answer_format in {'Str','None'}:
        gt,p=clean_string(gold),clean_string(prediction); return float(gt==p) if is_exact_match(gt) else anls_compute(gt,p)
    try:
        gt=ast.literal_eval(gold) if isinstance(gold,str) and gold.startswith('[') else gold; p=ast.literal_eval(prediction) if isinstance(prediction,str) and prediction.startswith('[') else prediction
    except (SyntaxError,ValueError): return 0.0
    gt=gt if isinstance(gt,list) else [gt]; p=p if isinstance(p,list) else [p]
    if len(gt)!=len(p): return 0.0
    gc=sorted(clean_string(x) for x in gt); pc=sorted(clean_string(x) for x in p)
    if not gc: return 1.0
    try: float(gc[0]); numeric=True
    except ValueError: numeric=False
    if numeric or is_exact_match(gc[0]): return float('-'.join(gc)=='-'.join(pc))
    return min(anls_compute(g,p) for g,p in zip(gc,pc))

def aggregate(scored):
    acc=sum(x['score'] for x in scored)/len(scored) if scored else 0.0
    positive=[x for x in scored if x['gold_answer']!='Not answerable']; predicted=[x for x in scored if x['prediction']!='Not answerable']
    num=sum(x['score'] for x in positive); recall=num/len(positive) if positive else 0; precision=num/len(predicted) if predicted else 0
    f1=2*recall*precision/(recall+precision) if recall+precision else 0
    return {'samples':len(scored),'acc':acc,'f1':f1,'precision':precision,'recall':recall}
