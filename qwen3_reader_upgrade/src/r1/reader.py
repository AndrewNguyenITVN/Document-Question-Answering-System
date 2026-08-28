from __future__ import annotations

import gc
import hashlib
import os
import platform
import threading
import time
from pathlib import Path

import psutil
from PIL import Image

from .prompt_protocol import messages


class _RssSampler:
    def __init__(self):
        self.peak = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        process = psutil.Process(os.getpid())
        while not self._stop.wait(0.02):
            self.peak = max(self.peak, process.memory_info().rss)

    def __enter__(self):
        self.peak = psutil.Process(os.getpid()).memory_info().rss
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join()
        self.peak = max(self.peak, psutil.Process(os.getpid()).memory_info().rss)


class Qwen3Reader:
    def __init__(self, cfg: dict, snapshot_path: str):
        import accelerate
        import bitsandbytes
        import torch
        import transformers
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration

        self.torch = torch
        self.cfg = cfg
        quant = cfg["quantization"]
        bnb = BitsAndBytesConfig(
            load_in_4bit=quant["load_in_4bit"],
            bnb_4bit_quant_type=quant["bnb_4bit_quant_type"],
            bnb_4bit_use_double_quant=quant["bnb_4bit_use_double_quant"],
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        load_start = time.perf_counter()
        with _RssSampler() as rss:
            self.model = Qwen3VLForConditionalGeneration.from_pretrained(
                snapshot_path,
                dtype=torch.bfloat16,
                quantization_config=bnb,
                device_map=cfg["reader"]["device_map"],
                attn_implementation=cfg["reader"]["attn_implementation"],
                low_cpu_mem_usage=True,
                local_files_only=True,
            ).eval()
            self.processor = AutoProcessor.from_pretrained(
                snapshot_path,
                min_pixels=cfg["reader"]["processor"]["min_pixels"],
                max_pixels=cfg["reader"]["processor"]["max_pixels"],
                local_files_only=True,
            )
        self.load_telemetry = {
            "model_load_ms": round((time.perf_counter() - load_start) * 1000, 2),
            "peak_cpu_rss_mb": round(rss.peak / 1024**2, 2),
            "peak_cuda_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "peak_cuda_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
        }
        self.hf_device_map = {str(k): str(v) for k, v in getattr(self.model, "hf_device_map", {}).items()}
        self.parameter_devices = sorted({str(p.device) for p in self.model.parameters()})
        self.cpu_offload = any(device.startswith("cpu") or device == "disk" for device in list(self.hf_device_map.values()) + self.parameter_devices)
        if not getattr(self.model, "is_loaded_in_4bit", False):
            raise RuntimeError("Qwen3 reader is not loaded in 4-bit")
        self.environment = {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "torch": torch.__version__,
            "cuda_runtime": torch.version.cuda,
            "transformers": transformers.__version__,
            "bitsandbytes": bitsandbytes.__version__,
            "accelerate": accelerate.__version__,
            "gpu": torch.cuda.get_device_name(0),
            "parameter_devices": self.parameter_devices,
            "hf_device_map": self.hf_device_map,
            "cpu_offload": self.cpu_offload,
            "attention_backend": cfg["reader"]["attn_implementation"],
            "processor_min_pixels": getattr(self.processor.image_processor, "min_pixels", None),
            "processor_max_pixels": getattr(self.processor.image_processor, "max_pixels", None),
            "processor_merge_size": getattr(self.processor.image_processor, "merge_size", None),
            "chat_template_sha256": hashlib.sha256((self.processor.chat_template or "").encode("utf-8")).hexdigest(),
        }

    def answer(self, question: str, image_paths: list[str]) -> tuple[str, dict]:
        torch = self.torch
        images = [Image.open(Path(path)).convert("RGB") for path in image_paths]
        dimensions = [[image.width, image.height] for image in images]
        try:
            chat = messages(question, images)
            inputs = self.processor.apply_chat_template(
                chat,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs.pop("token_type_ids", None)
            grid = inputs.get("image_grid_thw")
            grid_list = grid.detach().cpu().tolist() if grid is not None else []
            merge_size = int(getattr(self.processor.image_processor, "merge_size", 2))
            estimated_visual_tokens = [int(t * h * w / (merge_size**2)) for t, h, w in grid_list]
            input_device = next(self.model.parameters()).device
            inputs = inputs.to(input_device)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with _RssSampler() as rss, torch.inference_mode():
                generated = self.model.generate(
                    **inputs,
                    max_new_tokens=self.cfg["reader"]["max_new_tokens"],
                    do_sample=False,
                )
            elapsed_ms = (time.perf_counter() - started) * 1000
            trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
            prediction = self.processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0].strip()
            telemetry = {
                "generation_tokens": int(trimmed[0].numel()),
                "latency_ms": round(elapsed_ms, 2),
                "cpu_peak_rss_mb": round(rss.peak / 1024**2, 2),
                "cuda_telemetry": {
                    "max_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
                    "max_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
                },
                "input_dimensions": dimensions,
                "image_grid_thw": grid_list,
                "vision_merge_size": merge_size,
                "estimated_visual_tokens_per_page": estimated_visual_tokens,
                "estimated_visual_tokens_total": sum(estimated_visual_tokens),
            }
            del inputs, generated, trimmed
            gc.collect()
            torch.cuda.empty_cache()
            return prediction, telemetry
        finally:
            for image in images:
                image.close()
