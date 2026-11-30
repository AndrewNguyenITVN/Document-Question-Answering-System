"""Transport tests with explicit fakes; real GPU/Java tests are separate scripts."""
import base64
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import main, markdown_translation, pdf_translation
from app.config import Settings
from app.mmlongbench import MMLongBenchManager
from app.rag import RagService
from app.schemas import ChunkMetadata, ChunkResponse, RagAskRequest, RagAskResponse, ProcessDocumentRequest
from app.task_coordinator import GpuTaskCoordinator
from app.visual_rag import VisualRagService


@pytest.fixture
def client(monkeypatch, tmp_path):
    coordinator = GpuTaskCoordinator()
    settings = Settings(ai_storage_dir=tmp_path, warmup_on_startup=False)
    monkeypatch.setattr(main, 'get_settings', lambda: settings)
    monkeypatch.setattr(main, 'gpu_task_coordinator', coordinator)
    monkeypatch.setattr(markdown_translation, 'gpu_task_coordinator', coordinator)
    monkeypatch.setattr(pdf_translation, 'gpu_task_coordinator', coordinator)
    monkeypatch.setattr(pdf_translation, 'get_ollama_models', lambda: ['translategemma:4b'])
    monkeypatch.setattr(markdown_translation, '_output_dir', tmp_path)
    monkeypatch.setattr(pdf_translation, '_output_dir', tmp_path)
    store = MagicMock(total_vectors=1)
    store.debug_stats.return_value = {'vectors': 1}
    store.delete_documents.return_value = 1
    processor = MagicMock()
    processor.count_pages.return_value = 1
    processor.process.return_value = ([SimpleNamespace(page_number=1)],
        [ChunkResponse(chunkIndex=0, content='test content', pageNumber=1)], [])
    embeddings = MagicMock()
    embeddings.encode.return_value = np.zeros((1, 1024), dtype=np.float32)
    rag = MagicMock()
    rag.ask.return_value = RagAskResponse(answer='answer')
    rag.ask_stream.side_effect = lambda request: iter([
        {'type': 'token', 'text': 'answer'}, {'type': 'sources', 'sources': []}, {'type': 'done'}])
    services = {'settings': settings, 'store': store, 'processor': processor,
                'embeddings': embeddings, 'reranker': MagicMock(), 'rag': rag}
    for suite in ('mmlongbench', 'qasper', 'qasper-v2', 'scifact', 'rgb'):
        manager = MagicMock(spec=MMLongBenchManager)
        for method in ('status', 'start_download', 'start_index', 'start_run', 'start_resume', 'cancel', 'get_run'):
            getattr(manager, method).return_value = {'status': 'ready'}
        manager.list_runs.return_value = []
        export = tmp_path / f'{suite}.json'
        export.write_text('{}')
        manager.export_path.return_value = export
        services[suite] = manager
    monkeypatch.setattr(main, 'services', services)
    main.cancelled_documents.clear()
    # No lifespan: infrastructure is deliberately replaced above.
    return TestClient(main.app)


def test_openapi_is_identical():
    original = json.loads((Path(__file__).resolve().parents[1] / 'validation/openapi-original.json').read_text(encoding='utf-8'))
    assert main.app.openapi() == original
    assert sum(len(methods) for methods in original['paths'].values()) == 23


@pytest.mark.parametrize('path', ['/ai/health', '/ai/debug/index', '/ai/gpu/status',
    '/ai/pdf/translation-services', '/ai/pdf/translation-services/google/models'])
def test_read_endpoints(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize('suite', ['mmlongbench', 'qasper', 'qasper-v2', 'scifact', 'rgb'])
def test_every_benchmark_operation(client, suite):
    base = f'/ai/benchmarks/{suite}'
    for path in ['/status', '/runs', '/runs/demo', '/runs/demo/export?format=json']:
        assert client.get(base + path).status_code == 200
    for path in ['/download', '/index', '/runs', '/runs/demo/resume']:
        assert client.post(base + path, json={}).status_code == 202
    assert client.post(base + '/cancel').status_code == 200
    assert client.get('/ai/benchmarks/unknown/status').status_code == 404


def test_process_delete_and_java_payload_aliases(client):
    result = client.post('/ai/documents/process', json={'documentId': 71, 'userId': 2,
        'filePath': 'a.pdf', 'filename': 'a.pdf', 'contentType': 'application/pdf',
        'pageStart': 1, 'pageEnd': 5, 'chunkIndexOffset': 0, 'sectionState': {}})
    assert result.status_code == 200 and result.json()['status'] == 'READY'
    for payload in [dict(userId=2, documentIds=[71], question='what', chatSessionId=3, chatHistory=[]),
                    dict(user_id=2, document_ids=['71'], question='what', top_k='3')]:
        assert client.post('/ai/rag/ask', json=payload).json() == {'answer': 'answer', 'sources': []}
        response = client.post('/ai/rag/ask-stream', json=payload)
        assert response.headers['content-type'].startswith('application/x-ndjson')
        assert [json.loads(line)['type'] for line in response.text.splitlines()] == ['token', 'sources', 'done']
    response = client.post('/ai/documents/delete-index', json={'userId': 2, 'documentId': 71, 'cancelProcessing': True})
    assert response.json() == {'deleted': 1, 'remaining': 1}
    assert 71 in main.cancelled_documents


def test_errors_and_gpu_busy(client):
    assert client.post('/ai/documents/process', json={}).status_code == 422
    main.services['processor'].process.side_effect = RuntimeError('processing error')
    result = client.post('/ai/documents/process', json={'documentId': 1, 'filePath': 'missing.pdf'})
    assert result.status_code == 200 and result.json()['status'] == 'FAILED'
    main.services['rag'].ask.side_effect = RuntimeError('reader unavailable')
    assert client.post('/ai/rag/ask', json={'question': 'x'}).status_code == 502
    main.services['rag'].ask_stream.side_effect = RuntimeError('reader unavailable')
    assert client.post('/ai/rag/ask-stream', json={'question': 'x'}).json()['type'] == 'error'
    with main.gpu_task_coordinator.acquire('translation', label='test'):
        for path in ['/ai/rag/ask', '/ai/rag/ask-stream']:
            result = client.post(path, json={'question': 'x'})
            assert result.status_code == 409
            assert result.json()['detail']['code'] == 'GPU_TASK_BUSY'
    assert not main.gpu_task_coordinator.status()['busy']


def test_retrieval_endpoint(client, monkeypatch):
    from app.schemas import RetrievalEvaluationResponse, RetrievalEvaluationSummary
    summary = RetrievalEvaluationSummary(totalQuestions=0, answerHitCount=0, answerHitRate=0,
        pageGroundTruthCount=0, pageHitCount=0, pageHitRate=0, meanRecallAtK=0,
        meanReciprocalRank=0, avgTotalLatencyMs=0, avgEmbedLatencyMs=0, avgSearchLatencyMs=0, avgRerankLatencyMs=0)
    monkeypatch.setattr(main, 'run_retrieval_evaluation', lambda *args: RetrievalEvaluationResponse(
        retrievalMode='dense', documentIds=[], topK=3, finalTopK=3, summary=summary, results=[]))
    assert client.post('/ai/evaluations/retrieval', json={'questions': [], 'retrievalMode': 'dense'}).status_code == 200


@pytest.mark.parametrize('kind', ['markdown', 'pdf'])
def test_translation_upload_and_download(client, monkeypatch, kind):
    translator = SimpleNamespace(translate=lambda text: 'translated ' + text)
    monkeypatch.setattr(markdown_translation, 'build_translator', lambda *args: translator)
    monkeypatch.setattr(pdf_translation, 'build_translator', lambda *args: translator)
    monkeypatch.setattr(pdf_translation, 'get_layout_model', lambda: object())
    monkeypatch.setattr(pdf_translation, 'translate_stream', lambda **kwargs: (b'%PDF-mono', b'%PDF-dual'))
    filename, data = ('test.md', b'# Hello') if kind == 'markdown' else ('test.pdf', b'%PDF-input')
    for return_type in ['base64', 'url']:
        result = client.post(f'/ai/{kind}/translate', files={'file': (filename, data)},
            data={'service': 'google', 'lang_in': 'en', 'lang_out': 'vi', 'return_type': return_type})
        assert result.status_code == 200, result.text
        for value in result.json().values():
            if return_type == 'url':
                assert client.get(value).status_code == 200
            else:
                assert base64.b64decode(value)
    extension = 'md' if kind == 'markdown' else 'pdf'
    assert client.get(f'/ai/{kind}/download/missing.{extension}').status_code == 404


def make_visual(tmp_path):
    settings = Settings(ai_storage_dir=tmp_path)
    service = VisualRagService(settings, MagicMock(), MagicMock(), MagicMock(), MagicMock())
    service.worker = MagicMock()
    return service


def test_visual_tenant_filter_rank_and_stream(tmp_path):
    service = make_visual(tmp_path)
    metadata = ChunkMetadata(userId='owner', documentId=5, documentName='doc.pdf', pageNumber=8,
        chunkIndex=19, layoutType='text', excerpt='quoted', filePath='doc.pdf')
    service.store.list_chunks.return_value = [metadata]
    page = {'pageNumber': 8, 'imagePath': '8.png', 'embeddingPath': '8.pt',
            'documentId': 5, 'metadata': metadata.model_dump(), 'score': 12.5}
    def call(operation, **kwargs):
        return {'index': {'pages': [page]}, 'retrieve': {'pages': [page]},
                'answer': {'answer': 'answer', 'tokens': 3}}[operation]
    service.worker.call.side_effect = call
    service.worker.stream.return_value = iter([
        {'type': 'token', 'text': 'answer'},
        {'type': 'result', 'answer': 'answer', 'tokens': 3},
    ])
    request = RagAskRequest(userId='owner', documentIds=[5], question='q', topK=99, thinking=True)
    answer = service.ask(request)
    assert answer.sources[0].chunkIndex == 19 and answer.sources[0].pageNumber == 8
    answer_call = next(call for call in service.worker.call.call_args_list if call.args[0] == 'answer')
    assert answer_call.kwargs['maxNewTokens'] == 1024
    service.store.list_chunks.assert_called_with('owner', [5], limit=1_000_000)
    events = list(service.ask_stream(request))
    assert events[-1] == {'type': 'done'}
    assert events[-2]['sources'][0]['documentId'] == 5
    assert service._cache_dir('../../other', 5) != service._cache_dir('owner', 5)


def test_fast_mode_uses_original_text_rag_and_releases_visual_worker(tmp_path, monkeypatch):
    service = make_visual(tmp_path)
    expected = RagAskResponse(answer='fast text answer', sources=[])
    monkeypatch.setattr(RagService, 'ask', lambda self, request: expected)
    request = RagAskRequest(userId='owner', documentIds=[5], question='q', thinking=False)

    assert service.ask(request) is expected
    service.worker.close.assert_called_once()
    service.worker.call.assert_not_called()


def test_visual_reader_model_path_is_configurable(tmp_path):
    configured = tmp_path / 'reader'
    retriever = tmp_path / 'retriever'
    adapter = tmp_path / 'adapter'
    settings = Settings(ai_storage_dir=tmp_path, visual_reader_model_path=configured,
        visual_retriever_backbone_path=retriever, visual_retriever_adapter_path=adapter)
    assert settings.visual_reader_model_path == configured
    assert settings.visual_retriever_backbone_path == retriever
    assert settings.visual_retriever_adapter_path == adapter


def test_image_only_page_has_citation_identity(tmp_path):
    chunks, metas = [], []
    request = ProcessDocumentRequest(documentId=3, userId=7, filePath='image.pdf', pageStart=6, chunkIndexOffset=11)
    VisualRagService.ensure_page_anchors(request, [''], chunks, metas)
    assert chunks[0].chunkIndex == 11 and metas[0].pageNumber == 6
    assert metas[0].userId == '7'


def test_cancel_before_visual_write(tmp_path):
    from app.document_processor import DocumentProcessingCancelled
    service = make_visual(tmp_path)
    meta = ChunkMetadata(userId='x', documentId=1, pageNumber=1, chunkIndex=0,
        layoutType='text', excerpt='x', filePath='doc.pdf')
    with pytest.raises(DocumentProcessingCancelled):
        service._index_chunks([meta], lambda: True)
    service.worker.call.assert_not_called()


def test_translation_releases_visual_gpu():
    coordinator = GpuTaskCoordinator()
    coordinator.visual_release = MagicMock()
    with coordinator.acquire('translation', label='test'):
        coordinator.visual_release.assert_called_once()
