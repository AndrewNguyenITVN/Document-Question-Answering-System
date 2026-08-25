from __future__ import annotations
import json,os,re,time
from hashlib import sha256 as text_sha
from .config import ENV_PATH,EXTRACTION_PROMPT,config,extracted_artifact,raw_artifact
from .io_utils import canonical_hash,read_jsonl,sha256,write_jsonl

def parse_extraction(text):
    text=re.sub(r'</?answer>','',text,flags=re.I).strip(); a=re.search(r'Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)',text,re.I|re.S); f=re.search(r'Answer format\s*:\s*([^\r\n]+)',text,re.I)
    answer=(a.group(1) if a else text).strip(); answer=re.split(r'\r?\n\s*Answer format\s*:',answer,maxsplit=1,flags=re.I)[0].strip(); answer=re.sub(r'\r?\n\s*(Integer|Float|String|List)\s*$','',answer,flags=re.I).strip()
    fmt=f.group(1).strip() if f else 'Unknown'
    if re.fullmatch(r'Not answerable[.!]?',answer,re.I): answer='Not answerable'
    elif re.fullmatch(r'Fail to answer[.!]?',answer,re.I): answer='Fail to answer'
    return answer,fmt

def eval_identity(row,cfg): return canonical_hash({'question':row['question'],'raw_prediction':row['prediction'],'model':cfg['requested_model'],'prompt_sha256':cfg['prompt_sha256'],'config':{k:cfg[k] for k in ('temperature','max_tokens','top_p','frequency_penalty','presence_penalty')}})

def _client():
    from dotenv import load_dotenv; from openai import OpenAI
    load_dotenv(ENV_PATH,override=False)
    if not os.getenv('OPENAI_API_KEY'): raise RuntimeError('OPENAI_API_KEY missing')
    return OpenAI(max_retries=0,timeout=60.0)

def extract(system):
    cfg=config()['evaluator']; prompt=EXTRACTION_PROMPT.read_text(encoding='utf-8')
    if text_sha(prompt.encode()).hexdigest()!=cfg['prompt_sha256']: raise ValueError('Extraction prompt drift')
    raw_path=raw_artifact(system); before=sha256(raw_path); raw=read_jsonl(raw_path); out=extracted_artifact(system)
    existing=read_jsonl(out) if out.exists() else []
    for old,source in zip(existing,raw):
        if old['sample_id']!=source['sample_id'] or old['evaluation_input_identity']!=eval_identity(source,cfg): raise ValueError('Extraction resume mismatch')
    parent={}
    if system=='p1' and extracted_artifact('c5').exists(): parent={x['sample_id']:x for x in read_jsonl(extracted_artifact('c5'))}
    if system=='s3':
        c5={x['sample_id']:x for x in read_jsonl(extracted_artifact('c5'))}; p1={x['sample_id']:x for x in read_jsonl(extracted_artifact('p1'))}
        parent={x['sample_id']:(p1 if x['prediction_reuse_source']=='p1' else c5)[x['sample_id']] for x in raw}
    client=None; completed=list(existing)
    for row in raw[len(existing):]:
        identity=eval_identity(row,cfg); prior=parent.get(row['sample_id'])
        if prior and prior['evaluation_input_identity']==identity:
            fields={k:v for k,v in prior.items() if k.startswith('api_')}
            enriched={**row,**fields,'evaluation_input_identity':identity,'evaluation_reused':True,'evaluation_reuse_source':prior['system']}
        else:
            if client is None: client=_client()
            started=time.perf_counter(); last=None
            for attempt in range(1,6):
                try:
                    completion=client.chat.completions.create(model=cfg['requested_model'],messages=[{'role':'user','content':prompt},{'role':'assistant','content':f"\n\nQuestion:{row['question']}\nAnalysis:{row['prediction']}\n"}],temperature=0.0,max_tokens=256,top_p=1,frequency_penalty=0,presence_penalty=0)
                    raw_text=(completion.choices[0].message.content or '').strip(); answer,fmt=parse_extraction(raw_text)
                    if not answer: raise ValueError('Empty parsed answer')
                    usage=completion.usage.model_dump() if completion.usage else None
                    fields={'api_extracted_answer':answer,'api_extracted_format':fmt,'api_extraction_raw':raw_text,
                      'api_extraction_model':completion.model or cfg['requested_model'],'api_extraction_requested_model':cfg['requested_model'],
                      'api_extraction_request_id':completion.id,'api_extraction_usage':usage,'api_extraction_attempts':attempt,
                      'api_extraction_ms':round((time.perf_counter()-started)*1000,2),'api_extraction_prompt_sha256':cfg['prompt_sha256'],
                      'api_extraction_config':{k:cfg[k] for k in ('temperature','max_tokens','top_p','frequency_penalty','presence_penalty')},'api_extraction_error':None}; break
                except Exception as exc:
                    last=exc
                    if attempt==5: raise
                    time.sleep(min(2**attempt,10))
            enriched={**row,**fields,'evaluation_input_identity':identity,'evaluation_reused':False,'evaluation_reuse_source':None}
        completed.append(enriched); write_jsonl(out,completed)
        print(json.dumps({'system':system,'completed':len(completed),'sample_id':row['sample_id'],'answer':enriched['api_extracted_answer'],'reused':enriched['evaluation_reused']},ensure_ascii=False),flush=True)
    if sha256(raw_path)!=before: raise AssertionError('Raw prediction artifact mutated')
    if len(completed)!=150: raise RuntimeError('Extraction incomplete')
    return {'system':system,'rows':150,'api_calls':sum(not x['evaluation_reused'] for x in completed),'reused':sum(x['evaluation_reused'] for x in completed),'raw_sha256_unchanged':True}
