"""C3 adapter preserving BEAI response models and NDJSON event contracts."""
from __future__ import annotations

import atexit
import hashlib
import json
import logging
import os
from pathlib import Path
import queue
import subprocess
import threading

from app.rag import RagService, no_info_message, OUTPUT_LENGTH_WARNING
from app.schemas import Citation, RagAskResponse, ChunkMetadata, ChunkResponse

logger = logging.getLogger('dqas-ai')


class _RpcWorker:
    def __init__(self, settings, python, log_name):
        self.settings = settings
        self.python = python
        self.log_name = log_name
        self.process = None
        self.lock = threading.RLock()
        self.responses = queue.Queue()
        self.log = None
        atexit.register(self.close)

    def _start(self):
        root = Path(__file__).resolve().parents[1]
        python = Path(self.python)
        if not python.is_file():
            raise RuntimeError(f'Visual Python environment does not exist: {python}')
        log_path = (self.settings.visual_storage_dir or self.settings.ai_storage_dir) / self.log_name
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = log_path.open('a', encoding='utf-8')
        self.responses = queue.Queue()
        self.process = subprocess.Popen([str(python), '-u', str(root / 'app' / 'visual_worker.py')],
            cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
            text=True, encoding='utf-8', env={**os.environ, 'HF_HUB_OFFLINE': '1',
                'TRANSFORMERS_OFFLINE': '1', 'PYTHONIOENCODING': 'utf-8'},
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        def read_output(process, responses):
            try:
                for line in process.stdout:
                    responses.put(json.loads(line))
            except Exception as exc:
                responses.put({'error': str(exc)})
            finally:
                responses.put({'error': 'Visual worker exited; inspect storage/visual-worker.log'})
        threading.Thread(target=read_output, args=(self.process, self.responses), daemon=True).start()

    def call(self, operation, **payload):
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self.close()
                self._start()
            self.process.stdin.write(json.dumps({'operation': operation, **payload}) + '\n')
            self.process.stdin.flush()
            try:
                result = self.responses.get(timeout=self.settings.visual_timeout_seconds)
            except queue.Empty:
                self.close()
                raise TimeoutError('Visual RAG operation timed out') from None
            if 'error' in result:
                self.close()
                raise RuntimeError(result['error'])
            return result

    def close(self):
        with self.lock:
            if self.process is not None:
                if self.process.poll() is None:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
                        self.process.wait(timeout=10)
                for stream in (self.process.stdin, self.process.stdout):
                    if stream:
                        stream.close()
                self.process = None
            if self.log:
                self.log.close()
                self.log = None

    def stream(self, **payload):
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self.close()
                self._start()
            self.process.stdin.write(json.dumps({'operation': 'answer_stream', **payload}) + '\n')
            self.process.stdin.flush()
            completed = False
            try:
                while True:
                    try:
                        event = self.responses.get(timeout=self.settings.visual_timeout_seconds)
                    except queue.Empty:
                        raise TimeoutError('Visual stream timed out') from None
                    if 'error' in event:
                        raise RuntimeError(event['error'])
                    if event.get('type') == 'result':
                        completed = True
                    yield event
                    if completed:
                        return
            finally:
                # A disconnected consumer must not leave generation owning the GPU.
                if not completed:
                    self.close()


class VisualWorker:
    """Keep the two historically incompatible Transformers versions isolated."""
    def __init__(self, settings):
        self.lock = threading.RLock()
        self.retriever = _RpcWorker(settings, settings.visual_retriever_python, 'visual-retriever.log')
        self.reader = _RpcWorker(settings, settings.visual_python, 'visual-reader.log')

    def call(self, operation, **payload):
        with self.lock:
            if operation == 'answer':
                return self.reader.call(operation, **payload)
            if operation == 'index':
                prepared = self.retriever.call(operation, prepareOnly=True, **payload)
                if prepared.get('needsIndex'):
                    self.reader.close()
                    return self.retriever.call(operation, **payload)
                return prepared
            return self.retriever.call(operation, **payload)

    def close(self):
        with self.lock:
            self.reader.close()
            self.retriever.close()

    def stream(self, **payload):
        with self.lock:
            yield from self.reader.stream(**payload)


class VisualRagService(RagService):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.worker = VisualWorker(self.settings)

    @staticmethod
    def ensure_page_anchors(request, pages, chunks, metadatas):
        """Give image-only PDF pages a Java-compatible citation/chunk identity."""
        if Path(request.filePath).suffix.lower() != '.pdf':
            return
        present = {meta.pageNumber for meta in metadatas}
        next_index = max((c.chunkIndex for c in chunks), default=request.chunkIndexOffset - 1) + 1
        # DocumentProcessor returns list[str] (page text), not DocumentPage objects.
        for offset, _text in enumerate(pages):
            page_number = max(1, request.pageStart or 1) + offset
            if page_number in present:
                continue
            text = f'[Visual PDF page {page_number}]'
            chunks.append(ChunkResponse(chunkIndex=next_index, content=text, textContent='',
                pageNumber=page_number, layoutType='image', tokenCount=0))
            metadatas.append(ChunkMetadata(userId=str(request.userId or 'default'),
                documentId=request.documentId, documentName=request.filename or Path(request.filePath).name,
                pageNumber=page_number, chunkIndex=next_index, layoutType='image',
                excerpt=text, content=text, filePath=request.filePath))
            next_index += 1

    def _prepare_visual(self):
        self.task_coordinator.park_torch_models()
        self.task_coordinator._close_ocr_worker()
        self.task_coordinator._unload_ollama_except(None)
        self.task_coordinator.set_phase('colpali_c3')

    def _cache_dir(self, user, document):
        tenant = hashlib.sha256(str(user).encode()).hexdigest()
        return ((self.settings.visual_storage_dir or self.settings.ai_storage_dir) / 'visual' / tenant / str(int(document))).resolve()

    def index_visual(self, request, metadatas, should_cancel=lambda: False):
        if Path(request.filePath).suffix.lower() != '.pdf' or not metadatas:
            return
        self._prepare_visual()
        self._index_chunks(metadatas, should_cancel)

    def _index_chunks(self, chunks, should_cancel=lambda: False):
        from app.document_processor import DocumentProcessingCancelled
        by_document = {}
        for chunk in chunks:
            if Path(chunk.filePath).suffix.lower() == '.pdf' and chunk.pageNumber:
                by_document.setdefault((chunk.userId, chunk.documentId, chunk.filePath), {})
                by_document[(chunk.userId, chunk.documentId, chunk.filePath)].setdefault(chunk.pageNumber, chunk)
        pages = []
        for (user, document, path), mapping in by_document.items():
            if should_cancel():
                raise DocumentProcessingCancelled('Visual indexing cancelled')
            result = self.worker.call('index', filePath=path,
                cacheDir=str(self._cache_dir(user, document)), pages=list(mapping))
            for page in result['pages']:
                meta = mapping[page['pageNumber']]
                pages.append({**page, 'documentId': document, 'metadata': meta.model_dump()})
        if should_cancel():
            raise DocumentProcessingCancelled('Visual indexing cancelled')
        return pages

    def delete_visual(self, user, document_ids):
        import shutil
        with self.worker.lock:
            for document in document_ids:
                target = self._cache_dir(user, document)
                root = ((self.settings.visual_storage_dir or self.settings.ai_storage_dir) / 'visual').resolve()
                if root not in target.parents:
                    raise ValueError('Invalid visual cache path')
                if target.exists():
                    shutil.rmtree(target)

    def _selection(self, request):
        # Authorization comes from the same user/document Qdrant filter as BEAI.
        chunks = self.store.list_chunks(str(request.userId or 'default'), request.documentIds, limit=1_000_000)
        if not chunks or any(Path(chunk.filePath).suffix.lower() != '.pdf' for chunk in chunks):
            return None
        self._prepare_visual()
        pages = self._index_chunks(chunks)
        return self.worker.call('retrieve', question=request.question, pages=pages)['pages']

    @staticmethod
    def _reader_payload(request, pages):
        history = [message.model_dump() for message in request.chatHistory]
        if history and history[-1]['role'] == 'user' and history[-1]['content'].strip() == request.question.strip():
            history.pop()
        return dict(question=request.question, pages=pages,
            history=history, images=[image.model_dump() for image in request.images])

    def _configured_reader_payload(self, request, pages):
        payload = self._reader_payload(request, pages)
        history_limit = max(0, int(self.settings.visual_history_messages))
        payload['history'] = payload['history'][-history_limit:] if history_limit else []
        payload['maxNewTokens'] = max(64, min(int(self.settings.visual_max_new_tokens), 4096))
        return payload

    def _answer_pages(self, request, pages):
        if not pages:
            return RagAskResponse(answer=no_info_message(request.question)), {}
        self.task_coordinator.set_phase('qwen3_vl_generation')
        result = self.worker.call('answer', **self._configured_reader_payload(request, pages))
        logger.info('VISUAL_RAG pages=%s telemetry=%s',
                    [(p['documentId'], p['pageNumber']) for p in pages],
                    {k: v for k, v in result.items() if k != 'answer'})
        return RagAskResponse(answer=result['answer'] or no_info_message(request.question), sources=self._sources(pages)), result

    @staticmethod
    def _sources(pages):
        sources = []
        for page in pages:
            meta = page['metadata']
            sources.append(Citation(documentId=meta['documentId'], chunkId=None,
                documentName=meta.get('documentName'), pageNumber=page['pageNumber'],
                chunkIndex=meta['chunkIndex'], excerpt=meta['excerpt'], quote=meta['excerpt'],
                similarityScore=page['score'], score=page['score']))
        return sources

    def ask(self, request):
        if self.settings.visual_fast_mode_text_rag and not request.thinking:
            self.worker.close()
            return super().ask(request)
        if not request.documentIds:
            self.worker.close()
            return super().ask(request)
        pages = self._selection(request)
        if pages is None:
            self.worker.close()
            return super().ask(request)
        response, _ = self._answer_pages(request, pages)
        return response

    def ask_stream(self, request):
        if self.settings.visual_fast_mode_text_rag and not request.thinking:
            self.worker.close()
            yield from super().ask_stream(request)
            return
        if not request.documentIds:
            self.worker.close()
            yield from super().ask_stream(request)
            return
        yield {'type': 'status', 'status': 'searching', 'message': 'Searching relevant pages'}
        pages = self._selection(request)
        if pages is None:
            self.worker.close()
            yield from super().ask_stream(request)
            return
        yield {'type': 'status', 'status': 'generating', 'message': 'Generating answer'}
        self.task_coordinator.set_phase('qwen3_vl_generation')
        result = {}
        emitted = False
        if pages:
            for event in self.worker.stream(**self._configured_reader_payload(request, pages)):
                if event['type'] == 'token':
                    emitted = emitted or bool(event['text'].strip())
                    yield event
                elif event['type'] == 'result':
                    result = event
        if not emitted:
            yield {'type': 'token', 'text': no_info_message(request.question)}
        logger.info('VISUAL_RAG_STREAM pages=%s telemetry=%s',
                    [(p['documentId'], p['pageNumber']) for p in pages],
                    {k: v for k, v in result.items() if k not in {'answer', 'type'}})
        if result.get('tokens', 0) >= max(64, min(int(self.settings.visual_max_new_tokens), 4096)):
            yield {'type': 'warning', 'code': 'output_length', 'message': OUTPUT_LENGTH_WARNING}
        yield {'type': 'sources', 'sources': [source.model_dump() for source in self._sources(pages)]}
        yield {'type': 'done'}
