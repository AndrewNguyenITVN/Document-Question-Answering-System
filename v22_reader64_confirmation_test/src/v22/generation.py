from __future__ import annotations
import json
from .config import OUTPUTS,config,pages_artifact,raw_artifact
from .io_utils import read_jsonl,write_jsonl
from .reader import FrozenReader64

def _validate_existing(existing,pages,cfg,system):
    if len(existing)>len(pages): raise ValueError('Too many existing rows')
    for old,page in zip(existing,pages):
        if old['sample_id']!=page['sample_id'] or old['reader_input_identity']!=page['reader_input_identity']: raise ValueError('Resume identity mismatch')
        if old['reader_config_sha256']!=cfg['reader_config_sha256'] or old['system']!=system: raise ValueError('Resume config mismatch')

def generate(system):
    if system not in ('c3','c5','p1'): raise ValueError('Only c3/c5/p1 require generation')
    cfg=config()['reader']; page_rows=read_jsonl(pages_artifact(system)); out=raw_artifact(system)
    existing=read_jsonl(out) if out.exists() else []; _validate_existing(existing,page_rows,cfg,system)
    c5_by_id={x['sample_id']:x for x in read_jsonl(raw_artifact('c5'))} if system=='p1' and raw_artifact('c5').exists() else {}
    reader=None; completed=list(existing)
    for page in page_rows[len(existing):]:
        source=c5_by_id.get(page['sample_id'])
        if source and source['reader_input_identity']==page['reader_input_identity']:
            row={**source,'system':system,'prediction_reused':True,'prediction_reuse_source':'c5',
                 'original_generation_system':source.get('original_generation_system','c5')}
        else:
            if reader is None: reader=FrozenReader64(cfg)
            base={'sample_id':page['sample_id'],'doc_id':page['doc_id'],'question':page['question'],'system':system,
                'ordered_pages':page['ordered_pages'],'page_images':page['page_images'],'reader_input_identity':page['reader_input_identity'],
                'reader_config_sha256':cfg['reader_config_sha256'],'reader_model':cfg['model'],'reader_revision':cfg['revision'],
                'quantization':cfg['quantization'],'visual_tokens_per_page':cfg['visual_tokens_per_page'],
                'max_pixels':cfg['processor']['max_pixels'],'max_new_tokens':cfg['max_new_tokens'],'do_sample':False,
                'model_parameter_devices':reader.devices,'prediction':'','error':None,'oom':False,
                'prediction_reused':False,'prediction_reuse_source':None,'original_generation_system':system}
            try:
                pred,tel=reader.answer(page['question'],[x['image_path'] for x in page['page_images']],cfg); row={**base,'prediction':pred,**tel}
            except RuntimeError as exc:
                row={**base,'error':f'{type(exc).__name__}: {exc}','oom':'out of memory' in str(exc).lower(),
                     'generation_ms':0.0,'max_cuda_memory_allocated_mb':0.0,'max_cuda_memory_reserved_mb':0.0}
        completed.append(row); write_jsonl(out,completed)
        print(json.dumps({'system':system,'completed':len(completed),'sample_id':row['sample_id'],'reused':row['prediction_reused'],'error':row['error']},ensure_ascii=False),flush=True)
    if len(completed)!=150 or any(x['error'] for x in completed): raise RuntimeError(f'{system} incomplete or failed')
    return {'system':system,'rows':len(completed),'unique_generation_calls':sum(not x['prediction_reused'] for x in completed),
            'reused':sum(x['prediction_reused'] for x in completed)}

def build_s3():
    cfg=config()['reader']; pages=read_jsonl(pages_artifact('s3')); c5={x['sample_id']:x for x in read_jsonl(raw_artifact('c5'))}; p1={x['sample_id']:x for x in read_jsonl(raw_artifact('p1'))}
    rows=[]
    for page in pages:
        source_name='p1' if page['text_available'] else 'c5'; source=(p1 if source_name=='p1' else c5)[page['sample_id']]
        if source['reader_input_identity']!=page['reader_input_identity'] or source['ordered_pages']!=page['ordered_pages'] or source['page_images']!=page['page_images']: raise ValueError('S3 reuse identity failure')
        rows.append({**source,'system':'s3','prediction_reused':True,'prediction_reuse_source':source_name})
    write_jsonl(raw_artifact('s3'),rows)
    return {'rows':len(rows),'unique_generation_calls':0,'reused_from_c5':sum(x['prediction_reuse_source']=='c5' for x in rows),
            'reused_from_p1':sum(x['prediction_reuse_source']=='p1' for x in rows)}
