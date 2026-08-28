from __future__ import annotations

import json
import hashlib
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from huggingface_hub import snapshot_download

from .config import ENVIRONMENT, MODEL_VERIFICATION, OUTPUTS, technical
from .io_utils import sha256_file, write_json


def download_and_verify() -> dict:
    import torch
    from transformers import AutoProcessor
    cfg = technical()
    model = cfg["model"]
    snapshot = Path(snapshot_download(repo_id=model["repository"], revision=model["revision"]))
    if snapshot.name != model["revision"]:
        raise RuntimeError(f"Snapshot revision mismatch: {snapshot}")
    required = ["config.json", "preprocessor_config.json", "tokenizer_config.json", "model.safetensors.index.json"]
    missing = [name for name in required if not (snapshot / name).is_file()]
    if missing:
        raise RuntimeError(f"Official snapshot incomplete: {missing}")
    config = json.loads((snapshot / "config.json").read_text(encoding="utf-8"))
    if "Qwen3VLForConditionalGeneration" not in config.get("architectures", []):
        raise RuntimeError("Snapshot is not Qwen3-VL conditional-generation weights")
    weight_index = json.loads((snapshot / "model.safetensors.index.json").read_text(encoding="utf-8"))
    shards = sorted(set(weight_index["weight_map"].values()))
    if any(not (snapshot / shard).is_file() for shard in shards):
        raise RuntimeError("Official model shard missing")
    processor = AutoProcessor.from_pretrained(snapshot, local_files_only=True)
    chat_template = processor.chat_template or ""
    verification = {
        "status": "PASS",
        "repository": model["repository"],
        "revision": model["revision"],
        "snapshot_path": str(snapshot.resolve()),
        "official_weights": True,
        "architecture": config.get("architectures"),
        "model_type": config.get("model_type"),
        "config_sha256": sha256_file(snapshot / "config.json"),
        "processor_config_sha256": sha256_file(snapshot / "preprocessor_config.json"),
        "tokenizer_config_sha256": sha256_file(snapshot / "tokenizer_config.json"),
        "chat_template_sha256": hashlib.sha256(chat_template.encode("utf-8")).hexdigest(),
        "chat_template": chat_template,
        "weight_index_sha256": sha256_file(snapshot / "model.safetensors.index.json"),
        "weight_shards": [{"name": name, "size_bytes": (snapshot / name).stat().st_size, "sha256": sha256_file(snapshot / name)} for name in shards],
    }
    write_json(MODEL_VERIFICATION, verification)
    packages = ["torch", "transformers", "accelerate", "bitsandbytes", "Pillow", "psutil", "huggingface-hub", "openai", "python-dotenv"]
    pip_check = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True)
    environment = {
        "python": platform.python_version(),
        "executable": sys.executable,
        "platform": platform.platform(),
        "torch_cuda_runtime": torch.version.cuda,
        "torch_cuda_available": torch.cuda.is_available(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "packages": {name: version(name) for name in packages},
        "pip_check": {"returncode": pip_check.returncode, "stdout": pip_check.stdout.strip(), "stderr": pip_check.stderr.strip(), "pass": pip_check.returncode == 0},
    }
    if not environment["pip_check"]["pass"]:
        raise RuntimeError(f"pip check failed: {environment['pip_check']}")
    write_json(ENVIRONMENT, environment)
    freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    (OUTPUTS / "qwen3_pip_freeze.txt").write_text(freeze, encoding="utf-8")
    return verification
