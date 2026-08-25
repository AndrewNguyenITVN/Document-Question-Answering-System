from __future__ import annotations
from pathlib import Path
from .io_utils import canonical_hash, sha256

def ranked_pages(row): return [int(x['page_idx']) for x in row['ranking']]

def action_pages(col,bge,system,text_available):
    c=ranked_pages(col); b=ranked_pages(bge)
    if system=='s3': system='p1' if text_available else 'c5'
    if system=='c3': return c[:3]
    if system=='c5': return c[:5]
    if system!='p1': raise ValueError(system)
    selected=list(c[:3])
    for page in b:
        if len(selected)>=5: break
        if page not in selected: selected.append(page)
    return selected

def page_records(doc_id,ordered_pages,pages_root:Path,hash_cache:dict):
    records=[]
    for page in ordered_pages:
        path=pages_root/doc_id/f'page_{page:04d}.png'
        if not path.is_file(): raise FileNotFoundError(path)
        digest=hash_cache.setdefault(str(path),sha256(path))
        records.append({'page_idx':page,'image_path':str(path.resolve()),'image_sha256':digest})
    return records

def input_identity(sample_id,question,page_images,reader_config_sha):
    return canonical_hash({'sample_id':sample_id,'question':question,'ordered_pages':[x['page_idx'] for x in page_images],
        'page_image_sha256':[x['image_sha256'] for x in page_images],'reader_config_sha256':reader_config_sha})
