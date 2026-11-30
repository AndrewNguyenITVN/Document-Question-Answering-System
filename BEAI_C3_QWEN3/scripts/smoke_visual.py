"""Real CUDA smoke on a generated PDF, independent of research populations."""
import json
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fitz
from app.config import Settings
from app.visual_rag import VisualWorker

root = Path(__file__).resolve().parents[1]
output = root / 'validation'
output.mkdir(exist_ok=True)
pdf_path = output / 'integration-fixture.pdf'
pdf = fitz.open()
for text in ['PROJECT ATLAS\nThe access code for Project Atlas is 7319.\nThe project manager is Alice Nguyen.',
             'PROJECT BOREAL\nThe access code for Project Boreal is 2468.\nThe project manager is Bob Tran.',
             'PROJECT CORAL\nThe access code for Project Coral is 9052.\nThe project manager is Carol Pham.']:
    page = pdf.new_page()
    page.insert_text((60, 90), text, fontsize=18)
pdf.save(pdf_path)
pdf.close()
worker = VisualWorker(Settings(ai_storage_dir=output / 'smoke-storage'))
report = {}
try:
    start = perf_counter()
    index = worker.call('index', filePath=str(pdf_path), cacheDir=str(output / 'smoke-cache'), pages=[1, 2, 3])
    report['indexSeconds'] = perf_counter() - start
    print(json.dumps({'stage': 'index', **report}), flush=True)
    pages = [{**page, 'documentId': 910001} for page in index['pages']]
    question = 'What is the access code for Project Atlas?'
    start = perf_counter()
    result = worker.call('retrieve', question=question, pages=pages)
    report['retrieveSeconds'] = perf_counter() - start
    report['rankedPages'] = [p['pageNumber'] for p in result['pages']]
    print(json.dumps({'stage': 'retrieve', **report}), flush=True)
    start = perf_counter()
    report['answer'] = worker.call('answer', question=question, pages=result['pages'])
    report['coldAnswerSeconds'] = perf_counter() - start
    print(json.dumps({'stage': 'answer', **report}), flush=True)
    start = perf_counter()
    report['warmAnswer'] = worker.call('answer', question=question, pages=result['pages'])
    report['warmAnswerSeconds'] = perf_counter() - start
    report['passed'] = '7319' in report['answer']['answer'] and '7319' in report['warmAnswer']['answer']
    assert report['passed'], report
finally:
    worker.close()
    (output / 'gpu-smoke.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report), flush=True)
