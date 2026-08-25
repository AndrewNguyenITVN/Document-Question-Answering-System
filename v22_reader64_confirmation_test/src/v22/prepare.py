from __future__ import annotations
import platform, subprocess
from datetime import datetime,timezone
from .config import *
from .io_utils import *
from .policy import action_pages,page_records,input_identity
from .prompt_protocol import prompt_hash,PROTOCOL

def git_blob(path): return subprocess.check_output(['git','hash-object',str(path)],cwd=WORKSPACE,text=True).strip()

def verify_frozen(cfg):
    f=cfg['frozen_inputs']; actual={
      'validation_population_sha256':sha256(POP),'correction_registry_sha256':sha256(REGISTRY),
      'bge_full_ranking_sha256':sha256(BGE),'colpali_full_ranking_sha256':sha256(COL),
      'text_availability_sha256':sha256(TEXT),'p1_full_ranking_sha256':sha256(V20),
      'v21_manifest_sha256':sha256(V21_MANIFEST),
      'b1_reader_git_blob':git_blob(WORKSPACE/'b1_m3docrag_test/src/b1_m3docrag/reader.py'),
      'b3_reader_git_blob':git_blob(WORKSPACE/'b3_evidence_reader_test/src/b3_reader/reader.py')}
    for k,v in actual.items():
        if v!=f[k]: raise ValueError(f'Frozen mismatch {k}: {v}')
    if sha256(EXTRACTION_PROMPT)!=cfg['evaluator']['prompt_sha256']: raise ValueError('Evaluator prompt hash mismatch')
    if prompt_hash()!=cfg['reader']['reader_prompt_sha256']: raise ValueError('Reader prompt hash mismatch')
    reader_no_hash={k:v for k,v in cfg['reader'].items() if k!='reader_config_sha256'}
    if canonical_hash(reader_no_hash)!=cfg['reader']['reader_config_sha256']: raise ValueError('Reader config hash mismatch')
    return actual

def build_pages():
    cfg=config(); hashes=verify_frozen(cfg); pop=read_json(POP); col=read_jsonl(COL); bge=read_jsonl(BGE); p1=read_jsonl(V20)
    no_text=set(read_json(TEXT)['groups']['no_extractable_text']['doc_ids']); expected=[x['sample_id'] for x in pop]
    if len(expected)!=150 or [x['sample_id'] for x in col]!=expected or [x['sample_id'] for x in bge]!=expected or [x['sample_id'] for x in p1]!=expected: raise ValueError('Population order mismatch')
    image_hash_cache={}; artifacts={s:[] for s in SYSTEMS}
    for meta,c,b,old in zip(pop,col,bge,p1):
        text_available=meta['doc_id'] not in no_text
        for system in SYSTEMS:
            ordered=action_pages(c,b,system,text_available)
            if system=='p1' and ordered!=old['p1_top5']: raise ValueError('P1 mismatch')
            imgs=page_records(meta['doc_id'],ordered,PAGES,image_hash_cache)
            artifacts[system].append({'sample_id':meta['sample_id'],'doc_id':meta['doc_id'],'question':meta['question'],
              'text_available':text_available,'ordered_pages':ordered,'page_images':imgs,'page_count':len(ordered),
              'reader_config_sha256':cfg['reader']['reader_config_sha256'],
              'reader_input_identity':input_identity(meta['sample_id'],meta['question'],imgs,cfg['reader']['reader_config_sha256'])})
    for s,rows in artifacts.items(): write_jsonl(pages_artifact(s),rows)
    eq=[]
    for i,row in enumerate(artifacts['s3']):
        source='p1' if row['text_available'] else 'c5'; parent=artifacts[source][i]
        ok=(row['ordered_pages']==parent['ordered_pages'] and row['page_images']==parent['page_images'] and
            row['reader_input_identity']==parent['reader_input_identity'])
        eq.append({'sample_id':row['sample_id'],'text_available':row['text_available'],'reuse_source':source,
                   'ordered_pages_equal':row['ordered_pages']==parent['ordered_pages'],'page_images_equal':row['page_images']==parent['page_images'],
                   'reader_input_identity_equal':row['reader_input_identity']==parent['reader_input_identity'],'cache_equivalent':ok})
    if not all(x['cache_equivalent'] for x in eq): raise AssertionError('S3 cache equivalence failed')
    cross=[]
    for i,row in enumerate(artifacts['p1']):
        if row['reader_input_identity']==artifacts['c5'][i]['reader_input_identity']: cross.append(row['sample_id'])
    equivalence={'definition':'complete Reader64 input identity equality','s3_rows':eq,
      's3_reuse_counts':{'c5_no_text':sum(x['reuse_source']=='c5' for x in eq),'p1_text_bearing':sum(x['reuse_source']=='p1' for x in eq)},
      'p1_equals_c5_sample_ids':cross,'p1_equals_c5_count':len(cross),'all_s3_equivalent':all(x['cache_equivalent'] for x in eq)}
    write_json(OUTPUTS/'v22_page_set_equivalence.json',equivalence)
    protocol={'created_utc':datetime.now(timezone.utc).isoformat(),'development_only':True,'frozen_hashes':hashes,
      'reader_prompt_protocol':PROTOCOL,'reader_prompt_sha256':prompt_hash(),'reader':cfg['reader'],'evaluator':cfg['evaluator'],
      'page_image_unique_files_hashed':len(image_hash_cache),'page_artifact_hashes':{s:sha256(pages_artifact(s)) for s in SYSTEMS},
      'equivalence_sha256':sha256(OUTPUTS/'v22_page_set_equivalence.json'),'python':platform.python_version(),
      'generation_started':False,'gold_used_for_page_selection':False,'p2_excluded':True,'oracle_excluded':True}
    write_json(OUTPUTS/'v22_protocol_audit.json',protocol)
    return {'samples':150,'documents':len({x['doc_id'] for x in pop}),'unique_images_hashed':len(image_hash_cache),
            's3_reuse_counts':equivalence['s3_reuse_counts'],'p1_equals_c5':len(cross),'reader_prompt_sha256':prompt_hash()}
