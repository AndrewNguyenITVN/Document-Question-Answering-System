import argparse
import base64
import importlib.machinery
import io
import json
import sys
import types

from PIL import Image


class _Dummy:
    def __init__(self, *args, **kwargs):
        pass

    def __call__(self, *args, **kwargs):
        return _Dummy()

    def __getattr__(self, name):
        return _Dummy()

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False

    def __getitem__(self, key):
        return _Dummy()


class _DummyModule(types.ModuleType):
    def __getattr__(self, name):
        value = _Dummy()
        setattr(self, name, value)
        return value


def _install_torch_stub() -> None:
    if "torch" in sys.modules:
        return

    torch = _DummyModule("torch")
    torch.__version__ = "0.0.0"
    torch.__spec__ = importlib.machinery.ModuleSpec("torch", None)
    torch.Tensor = object
    torch.device = object
    torch.compile = lambda model, **kwargs: model
    torch.cuda = types.SimpleNamespace(device_count=lambda: 0, set_device=lambda *args, **kwargs: None)

    nn = _DummyModule("torch.nn")
    nn.__spec__ = importlib.machinery.ModuleSpec("torch.nn", None)
    nn.Module = object
    torch.nn = nn

    mp = _DummyModule("torch.multiprocessing")
    mp.__spec__ = importlib.machinery.ModuleSpec("torch.multiprocessing", None)
    mp.get_start_method = lambda allow_none=True: "spawn"
    mp.set_start_method = lambda *args, **kwargs: None

    dist = _DummyModule("torch.distributed")
    dist.__spec__ = importlib.machinery.ModuleSpec("torch.distributed", None)
    dist.is_available = lambda: False
    dist.is_initialized = lambda: False
    dist.get_rank = lambda group=None: 0
    dist.get_world_size = lambda group=None: 1
    dist.barrier = lambda: None
    dist.init_process_group = lambda *args, **kwargs: None

    torch.multiprocessing = mp
    torch.distributed = dist
    sys.modules["torch"] = torch
    sys.modules["torch.nn"] = nn
    sys.modules["torch.multiprocessing"] = mp
    sys.modules["torch.distributed"] = dist


def _to_rgb_array(image: Image.Image):
    import numpy as np

    return np.array(image.convert("RGB"))


def _extract_text_lines(result) -> list[str]:
    lines: list[str] = []
    if result is None:
        return lines
    if isinstance(result, dict):
        for key in ("rec_texts", "texts"):
            value = result.get(key)
            if isinstance(value, list):
                lines.extend(str(v) for v in value if str(v).strip())
        for key in ("text", "transcription"):
            value = result.get(key)
            if isinstance(value, str) and value.strip():
                lines.append(value)
        for value in result.values():
            if isinstance(value, (list, tuple, dict)):
                lines.extend(_extract_text_lines(value))
        return lines
    if isinstance(result, (list, tuple)):
        for item in result:
            if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], (list, tuple)) and item[1]:
                lines.append(str(item[1][0]))
            else:
                lines.extend(_extract_text_lines(item))
    return lines


def _send(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", required=True)
    parser.add_argument("--device", required=True)
    args = parser.parse_args()

    try:
        _install_torch_stub()
        from paddleocr import PaddleOCR

        ocr = PaddleOCR(lang=args.lang, use_textline_orientation=True, device=args.device)
        _send({"ready": True})
    except Exception as exc:
        _send({"error": f"OCR worker startup failed: {exc}"})
        return 1

    for line in sys.stdin:
        try:
            payload = json.loads(line)
            image_bytes = base64.b64decode(payload["image"])
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            try:
                result = ocr.ocr(_to_rgb_array(image))
            except TypeError:
                result = ocr.ocr(_to_rgb_array(image), cls=True)
            _send({"text": "\n".join(_extract_text_lines(result)).strip()})
        except Exception as exc:
            _send({"error": str(exc)})

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
