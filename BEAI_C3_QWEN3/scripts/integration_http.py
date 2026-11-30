"""HTTP integration against real Java, FE, Qdrant, ColPali and Qwen3.

Run only with start_validation.ps1's isolated database and collection.
No test result claims external translation/benchmark providers were exercised.
"""
import json
from pathlib import Path
import sys
import time

import requests

root = Path(__file__).resolve().parents[1]
folder = root / 'validation'
report = {'checks': [], 'scope': 'real local services; isolated database and collection'}
session = requests.Session()
session.trust_env = False
ai = 'http://127.0.0.1:8000'
java = 'http://127.0.0.1:8080'


def check(name, condition, **details):
    report['checks'].append({'name': name, 'passed': bool(condition), **details})
    (folder / 'integration-http.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report['checks'][-1], ensure_ascii=False), flush=True)
    assert condition, name


def get(path):
    response = session.get(java + path, timeout=30)
    response.raise_for_status()
    return response.json()


for url in [ai + '/ai/health', java + '/v3/api-docs', 'http://127.0.0.1:3000/login']:
    deadline = time.monotonic() + 120
    while True:
        try:
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                break
        except requests.RequestException:
            pass
        if time.monotonic() > deadline:
            raise RuntimeError(f'Service not ready: {url}')
        time.sleep(2)
    check('service ready', response.status_code == 200, url=url)

original = json.loads((folder / 'openapi-original.json').read_text(encoding='utf-8'))
schema = session.get(ai + '/openapi.json', timeout=10).json()
check('live OpenAPI equals BEAI', schema == original)
health = session.get(ai + '/ai/health', timeout=10).json()
check('visual model selected', health['llmModel'] == 'Qwen/Qwen3-VL-8B-Instruct', health=health)
cors = session.options(ai + '/ai/rag/ask', headers={'Origin': 'http://localhost:3000',
    'Access-Control-Request-Method': 'POST'}, timeout=10)
check('FE direct AI CORS preflight', cors.status_code == 200 and 'access-control-allow-origin' in cors.headers)
credentials = json.loads((folder / 'test-credentials.local.json').read_text(encoding='utf-8-sig'))
login = session.post(java + '/api/auth/login', json=credentials, timeout=30)
check('Java authentication', login.status_code == 200)
session.headers['Authorization'] = 'Bearer ' + login.json()['token']
user = get('/api/auth/me')
check('Java authenticated user', user['username'] == credentials['usernameOrEmail'])

document_id = chat_id = None
try:
    with (folder / 'integration-fixture.pdf').open('rb') as stream:
        upload = session.post(java + '/api/documents', files={'file': ('integration-fixture.pdf', stream, 'application/pdf')},
            data={'title': 'C3 integration fixture'}, timeout=30)
    check('Java document upload', upload.status_code == 200)
    document_id = upload.json()['id']
    deadline = time.monotonic() + 600
    while True:
        document = get(f'/api/documents/{document_id}')
        if document['status'] == 'READY':
            break
        if document['status'] in ['FAILED', 'CANCELLED'] or time.monotonic() > deadline:
            raise RuntimeError(f'Document processing did not complete: {document}')
        time.sleep(2)
    chunks = get(f'/api/documents/{document_id}/chunks')
    check('Java to AI process and persistence', bool(chunks), pages=sorted({c['pageNumber'] for c in chunks}))
    download = session.get(java + f'/api/documents/{document_id}/download', timeout=20)
    check('FE document download', download.status_code == 200 and download.content.startswith(b'%PDF'))
    created = session.post(java + '/api/chats', json={'title': 'C3 integration', 'documentIds': [document_id]}, timeout=20)
    created.raise_for_status()
    chat_id = created.json()['id']
    question = 'What is the access code for Project Atlas?'
    start = time.monotonic()
    answer = session.post(java + f'/api/chats/{chat_id}/ask', json={'question': question}, timeout=600)
    check('Java to AI ask', answer.status_code == 200, seconds=round(time.monotonic() - start, 2))
    response = answer.json()
    check('real reader answer and source persistence', '7319' in response['content'] and bool(response['sources']),
          answer=response['content'], sources=response['sources'])
    check('citation resolves Java chunk', all(s['documentId'] == document_id and s['chunkId'] is not None for s in response['sources']))
    streamed = session.post(java + f'/api/chats/{chat_id}/ask-stream', json={'question': question}, stream=True, timeout=600)
    events = [json.loads(line) for line in streamed.iter_lines() if line]
    text = ''.join(event.get('text', '') for event in events if event.get('type') == 'token')
    check('FE-compatible Java NDJSON stream', streamed.status_code == 200 and '7319' in text
        and events[-1]['type'] == 'done' and any(event['type'] == 'message' for event in events),
        eventTypes=[event['type'] for event in events], tokenText=text)
    direct = session.post(ai + '/ai/rag/ask', json={'userId': 'unrelated-user', 'documentIds': [document_id],
        'question': question}, timeout=30)
    check('cross-user isolation', direct.status_code == 200 and direct.json()['sources'] == []
        and '7319' not in direct.json()['answer'])
    check('Java translation service proxy', bool(get('/api/translations/services')['services']))
    for suite in ['mmlongbench', 'qasper', 'qasper-v2', 'scifact', 'rgb']:
        response = session.get(java + f'/api/admin/benchmarks/{suite}/status', timeout=30)
        check('Java benchmark status proxy', response.status_code == 200, suite=suite)
    gpu = session.get(ai + '/ai/gpu/status', timeout=10).json()
    check('GPU lease released after stream', not gpu['busy'])
finally:
    if chat_id is not None:
        deletion = session.delete(java + f'/api/chats/{chat_id}', timeout=30)
        check('Java chat cleanup', deletion.status_code in [200, 204])
    if document_id is not None:
        deletion = session.delete(java + f'/api/documents/{document_id}', timeout=60)
        check('Java document and AI index cleanup', deletion.status_code in [200, 204])
        stats = session.get(ai + '/ai/debug/index', timeout=20).json()
        check('no orphaned vectors', stats['vectors'] == 0, stats=stats)
report['passed'] = all(item['passed'] for item in report['checks'])
(folder / 'integration-http.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
