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

from .config import FINAL_MAX_NEW_TOKENS, QWEN_SNAPSHOT, SCREEN_MAX_NEW_TOKENS, SCREEN_PROMPT, frozen_reader_config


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


class PageSelectionReader:
    def __init__(self):
        import accelerate
        import bitsandbytes
        import torch
        import transformers
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration

        cfg = frozen_reader_config()
        self.torch = torch
        quant = cfg["quantization"]
        bnb = BitsAndBytesConfig(
            load_in_4bit=quant["load_in_4bit"],
            bnb_4bit_quant_type=quant["bnb_4bit_quant_type"],
            bnb_4bit_use_double_quant=quant["bnb_4bit_use_double_quant"],
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        if not QWEN_SNAPSHOT.is_dir():
            raise FileNotFoundError(QWEN_SNAPSHOT)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        with _RssSampler() as rss:
            self.model = Qwen3VLForConditionalGeneration.from_pretrained(
                QWEN_SNAPSHOT,
                dtype=torch.bfloat16,
                quantization_config=bnb,
                device_map="auto",
                attn_implementation="sdpa",
                low_cpu_mem_usage=True,
                local_files_only=True,
            ).eval()
            self.processor = AutoProcessor.from_pretrained(
                QWEN_SNAPSHOT,
                min_pixels=200704,
                max_pixels=401408,
                local_files_only=True,
            )
        self.hf_device_map = {str(k): str(v) for k, v in getattr(self.model, "hf_device_map", {}).items()}
        self.parameter_devices = sorted({str(p.device) for p in self.model.parameters()})
        self.cpu_offload = any(
            str(device).startswith("cpu") or str(device) == "disk"
            for device in list(self.hf_device_map.values()) + self.parameter_devices
        )
        if not getattr(self.model, "is_loaded_in_4bit", False):
            raise RuntimeError("reader is not loaded in 4-bit")
        self.load_telemetry = {
            "model_load_ms": round((time.perf_counter() - started) * 1000, 2),
            "peak_cpu_rss_mib": round(rss.peak / 1024**2, 2),
            "peak_cuda_allocated_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
            "peak_cuda_reserved_mib": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
        }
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
            "attention_backend": "sdpa",
            "processor_min_pixels": getattr(self.processor.image_processor, "min_pixels", None),
            "processor_max_pixels": getattr(self.processor.image_processor, "max_pixels", None),
            "processor_merge_size": getattr(self.processor.image_processor, "merge_size", None),
            "chat_template_sha256": hashlib.sha256((self.processor.chat_template or "").encode("utf-8")).hexdigest(),
        }

    def _generate(self, messages: list[dict], image_paths: list[str], max_new_tokens: int) -> tuple[str, dict]:
        torch = self.torch
        images = [Image.open(Path(path)).convert("RGB") for path in image_paths]
        dimensions = [[image.width, image.height] for image in images]
        try:
            image_iter = iter(images)
            for message in messages:
                for item in message["content"]:
                    if item.get("type") == "image":
                        item["image"] = next(image_iter)
            inputs = self.processor.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs.pop("token_type_ids", None)
            grid = inputs.get("image_grid_thw")
            grid_list = grid.detach().cpu().tolist() if grid is not None else []
            merge_size = int(getattr(self.processor.image_processor, "merge_size", 2))
            estimated = [int(t * h * w / (merge_size**2)) for t, h, w in grid_list]
            inputs = inputs.to(next(self.model.parameters()).device)
            torch.cuda.synchronize()
            pre_allocated = torch.cuda.memory_allocated() / 1024**2
            pre_reserved = torch.cuda.memory_reserved() / 1024**2
            torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with _RssSampler() as rss, torch.inference_mode():
                generated = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
            torch.cuda.synchronize()
            elapsed = (time.perf_counter() - started) * 1000
            trimmed = [out[len(inp) :] for inp, out in zip(inputs.input_ids, generated)]
            output_tokens = int(trimmed[0].numel())
            text = self.processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0].strip()
            telemetry = {
                "input_image_count": len(images),
                "input_dimensions": dimensions,
                "image_grid_thw": grid_list,
                "vision_merge_size": merge_size,
                "estimated_visual_tokens_per_page": estimated,
                "estimated_visual_tokens_total": sum(estimated),
                "output_tokens": output_tokens,
                "latency_ms": round(elapsed, 2),
                "cpu_peak_rss_mib": round(rss.peak / 1024**2, 2),
                "pre_cuda_allocated_mib": round(pre_allocated, 2),
                "pre_cuda_reserved_mib": round(pre_reserved, 2),
                "peak_cuda_allocated_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
                "peak_cuda_reserved_mib": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
                "cpu_offload": self.cpu_offload,
                "oom": False,
                "token_ceiling_hit": output_tokens >= max_new_tokens,
            }
            del inputs, generated, trimmed
            gc.collect()
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            telemetry["post_cleanup_cuda_allocated_mib"] = round(torch.cuda.memory_allocated() / 1024**2, 2)
            telemetry["post_cleanup_cuda_reserved_mib"] = round(torch.cuda.memory_reserved() / 1024**2, 2)
            return text, telemetry
        finally:
            for image in images:
                image.close()

    def screen(self, question: str, image_paths: list[str]) -> tuple[str, dict]:
        content: list[dict] = []
        for rank in range(1, 6):
            content.extend([
                {"type": "text", "text": f"Retrieved page rank P{rank}:"},
                {"type": "image", "image": None},
            ])
        content.append({"type": "text", "text": SCREEN_PROMPT.format(question=question)})
        return self._generate([{"role": "user", "content": content}], image_paths, SCREEN_MAX_NEW_TOKENS)

    def final(self, question: str, image_paths: list[str]) -> tuple[str, dict]:
        # Import and use the exact frozen R1 semantic prompt builder.
        import sys
        from .config import R1

        source = str(R1 / "src")
        if source not in sys.path:
            sys.path.insert(0, source)
        from r1.prompt_protocol import messages, prompt_hash

        from .config import R1_PROMPT_SHA
        if prompt_hash() != R1_PROMPT_SHA:
            raise RuntimeError("frozen R1 prompt drift")
        placeholders = [None] * len(image_paths)
        return self._generate(messages(question, placeholders), image_paths, FINAL_MAX_NEW_TOKENS)
