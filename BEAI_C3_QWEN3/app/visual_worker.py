"""Isolated, persistent research runtime. stdout is exclusively JSON RPC."""
from __future__ import annotations

import contextlib
import gc
import hashlib
import json
import os
from pathlib import Path
import sys
import time

BACKBONE = 'vidore/colpaligemma-3b-pt-448-base'
BACKBONE_REV = '30ab955d073de4a91dc5a288e8c97226647e3e5a'
ADAPTER = 'vidore/colpali-v1.2'
ADAPTER_REV = '6e6cf48566f6fbb8eb429a4bf90f39006d703317'
READER = 'Qwen/Qwen3-VL-8B-Instruct'
READER_REV = '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'


class Runtime:
    def __init__(self):
        import torch
        self.torch = torch
        self.retriever = self.processor = self.reader = self.reader_processor = None

    def load_retriever(self):
        if self.retriever is None:
            import transformers
            if transformers.__version__ != '4.49.0':
                raise RuntimeError('ColPali requires the frozen Transformers 4.49.0 environment')
            from colpali_engine.models import ColPali, ColPaliProcessor
            from huggingface_hub import snapshot_download
            configured_backbone = os.environ.get('VISUAL_RETRIEVER_BACKBONE_PATH', '').strip()
            configured_adapter = os.environ.get('VISUAL_RETRIEVER_ADAPTER_PATH', '').strip()
            backbone = (str(Path(configured_backbone).resolve(strict=True)) if configured_backbone
                        else snapshot_download(BACKBONE, revision=BACKBONE_REV, local_files_only=True))
            adapter = (str(Path(configured_adapter).resolve(strict=True)) if configured_adapter
                       else snapshot_download(ADAPTER, revision=ADAPTER_REV, local_files_only=True))
            self.retriever = ColPali.from_pretrained(backbone, torch_dtype=self.torch.bfloat16,
                                                  low_cpu_mem_usage=True, local_files_only=True).eval()
            self.retriever.load_adapter(adapter)
            self.processor = ColPaliProcessor.from_pretrained(adapter, local_files_only=True)

    def clear_reader(self):
        self.reader = self.reader_processor = None
        gc.collect()
        self.torch.cuda.empty_cache()

    def index(self, payload):
        import fitz
        from PIL import Image
        source = Path(payload['filePath']).resolve(strict=True)
        digest = hashlib.sha256()
        with source.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        identity = digest.hexdigest() + BACKBONE_REV + ADAPTER_REV + ':144'
        folder = Path(payload['cacheDir']) / hashlib.sha256(identity.encode()).hexdigest()
        folder.mkdir(parents=True, exist_ok=True)
        result = []
        pending = []
        with fitz.open(source) as pdf:
            for number in sorted(set(payload['pages'])):
                if number < 1 or number > len(pdf):
                    raise ValueError(f'Invalid PDF page {number}')
                png = folder / f'{number}.png'
                tensor = folder / f'{number}.pt'
                if not png.exists():
                    temp = folder / f'{number}.tmp.png'
                    pdf[number - 1].get_pixmap(dpi=144, alpha=False).save(temp)
                    os.replace(temp, png)
                if not tensor.exists():
                    pending.append((png, tensor))
                result.append({'pageNumber': number, 'imagePath': str(png), 'embeddingPath': str(tensor)})
        if payload.get('prepareOnly'):
            return {'pages': result, 'needsIndex': bool(pending)}
        if pending:
            self.load_retriever()
            self.clear_reader()
            self.retriever.to('cuda')
            try:
                for png, tensor in pending:
                    with Image.open(png) as original:
                        image = original.convert('RGB')
                        try:
                            batch = self.processor.process_images([image]).to('cuda')
                            with self.torch.inference_mode():
                                vector = self.retriever(**batch)[0].detach().cpu()
                            temporary = tensor.with_suffix('.tmp')
                            self.torch.save(vector, temporary)
                            os.replace(temporary, tensor)
                            del batch, vector
                        finally:
                            image.close()
            finally:
                self.retriever.to('cpu')
                gc.collect()
                self.torch.cuda.empty_cache()
        return {'pages': result}

    def retrieve(self, payload):
        self.load_retriever()
        # Keep ColPali in RAM while the quantized reader owns the single GPU.
        with self.torch.inference_mode():
            batch = self.processor.process_queries([payload['question']]).to('cpu')
            query = list(self.torch.unbind(self.retriever(**batch).cpu()))
        scored = []
        # Bounded batches avoid loading every page embedding of a long corpus.
        for start in range(0, len(payload['pages']), 16):
            pages = payload['pages'][start:start + 16]
            embeddings = [self.torch.load(p['embeddingPath'], map_location='cpu', weights_only=True) for p in pages]
            scores = self.processor.score_multi_vector(query, embeddings)[0].tolist()
            scored.extend({**page, 'score': float(score)} for page, score in zip(pages, scores))
        scored.sort(key=lambda page: (-page['score'], page['documentId'], page['pageNumber']))
        return {'pages': scored[:3]}

    def answer(self, payload, emit=None):
        from PIL import Image
        from huggingface_hub import snapshot_download
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration
        import transformers
        if transformers.__version__ != '4.57.6':
            raise RuntimeError('Qwen3 requires the frozen Transformers 4.57.6 environment')
        reader_load_ms = 0
        if self.reader is None:
            load_started = time.perf_counter()
            configured_snapshot = os.environ.get('VISUAL_READER_MODEL_PATH', '').strip()
            snapshot = (str(Path(configured_snapshot).resolve(strict=True)) if configured_snapshot
                        else snapshot_download(READER, revision=READER_REV, local_files_only=True))
            self.reader = Qwen3VLForConditionalGeneration.from_pretrained(
                snapshot, dtype=self.torch.bfloat16,
                quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                    bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=self.torch.bfloat16),
                device_map={'': 0}, attn_implementation='sdpa', low_cpu_mem_usage=True,
                local_files_only=True).eval()
            self.reader_processor = AutoProcessor.from_pretrained(snapshot, min_pixels=200704,
                max_pixels=401408, local_files_only=True)
            reader_load_ms = round((time.perf_counter() - load_started) * 1000)
        max_new_tokens = max(64, min(int(payload.get('maxNewTokens', 1024)), 4096))
        images = []
        try:
            content = []
            for rank, page in enumerate(payload['pages'], 1):
                with Image.open(page['imagePath']) as original:
                    image = original.convert('RGB')
                images.append(image)
                content.extend([{'type': 'text', 'text': f'Retrieved page rank {rank}:'},
                                {'type': 'image', 'image': image}])
            content.append({'type': 'text', 'text': 'Answer the question briefly using only the retrieved pages. '
                'If the answer is absent, say Not answerable.\nQuestion: ' + payload['question']})
            if payload.get('images'):
                import base64
                import io
                for attachment in payload['images'][:6]:
                    data = attachment['data'].split(',', 1)[-1]
                    with Image.open(io.BytesIO(base64.b64decode(data, validate=True))) as original:
                        image = original.convert('RGB')
                    images.append(image)
                    content.append({'type': 'image', 'image': image})
            # Qwen3-VL's processor requires typed content blocks for every message
            # once visual content is present in the conversation.
            history = [{'role': m['role'], 'content': [{'type': 'text', 'text': m['content']}]} for m in payload.get('history', [])
                       if m.get('role') in {'user', 'assistant'}]
            inputs = self.reader_processor.apply_chat_template(history + [{'role': 'user', 'content': content}],
                tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors='pt')
            inputs.pop('token_type_ids', None)
            inputs = inputs.to('cuda')
            self.torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            if emit is None:
                with self.torch.inference_mode():
                    generated = self.reader.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
            else:
                import threading
                from transformers import TextIteratorStreamer
                streamer = TextIteratorStreamer(self.reader_processor.tokenizer, skip_prompt=True,
                    skip_special_tokens=True, timeout=120)
                outcome = {}
                def generate():
                    try:
                        with self.torch.inference_mode():
                            outcome['generated'] = self.reader.generate(**inputs, max_new_tokens=max_new_tokens,
                                do_sample=False, streamer=streamer)
                    except BaseException as exc:
                        outcome['error'] = exc
                        streamer.end()
                thread = threading.Thread(target=generate, daemon=True)
                thread.start()
                try:
                    for token in streamer:
                        if token:
                            emit(token)
                finally:
                    thread.join(timeout=120)
                if thread.is_alive():
                    raise TimeoutError('Reader generation thread did not finish')
                if 'error' in outcome:
                    raise outcome['error']
                generated = outcome['generated']
            trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
            answer = self.reader_processor.batch_decode(trimmed, skip_special_tokens=True,
                clean_up_tokenization_spaces=False)[0].strip()
            return {'answer': answer, 'tokens': int(trimmed[0].numel()),
                    'maxNewTokens': max_new_tokens,
                    'readerLoadMs': reader_load_ms,
                    'generationMs': round((time.perf_counter() - started) * 1000),
                    'peakCudaMiB': round(self.torch.cuda.max_memory_allocated() / 1024**2)}
        finally:
            for image in images:
                image.close()


def main():
    import faulthandler
    faulthandler.enable()
    wire = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        runtime = Runtime()
    for line in sys.stdin:
        try:
            payload = json.loads(line)
            with contextlib.redirect_stdout(sys.stderr):
                operation = payload.pop('operation')
                if operation == 'answer_stream':
                    def emit(token):
                        wire.write(json.dumps({'type': 'token', 'text': token}, ensure_ascii=False) + '\n')
                        wire.flush()
                    response = {'type': 'result', **runtime.answer(payload, emit)}
                else:
                    response = getattr(runtime, operation)(payload)
        except Exception as exc:
            import traceback
            traceback.print_exc(file=sys.stderr)
            response = {'error': f'{type(exc).__name__}: {exc}'}
        wire.write(json.dumps(response, ensure_ascii=False) + '\n')
        wire.flush()


if __name__ == '__main__':
    main()
