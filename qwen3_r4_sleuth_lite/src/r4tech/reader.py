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

from .config import (
    BASELINE_FINAL_INSTRUCTION,
    FINAL_DISCLAIMER,
    FINAL_MAX_NEW_TOKENS,
    QWEN_SNAPSHOT,
    SCREEN_MAX_NEW_TOKENS,
    SCREEN_PROMPT,
    reader_config,
)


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


class TechnicalReader:
    def __init__(self):
        import accelerate
        import bitsandbytes
        import torch
        import transformers
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration

        cfg = reader_config()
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
        load_start = time.perf_counter()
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
            device.startswith("cpu") or device == "disk"
            for device in list(self.hf_device_map.values()) + self.parameter_devices
        )
        if not getattr(self.model, "is_loaded_in_4bit", False):
            raise RuntimeError("Qwen3 reader is not loaded in 4-bit")
        self.load_telemetry = {
            "model_load_ms": round((time.perf_counter() - load_start) * 1000, 2),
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

    @staticmethod
    def _page_content(images: list[Image.Image], original_ranks: list[int]) -> list[dict]:
        content: list[dict] = []
        for image, rank in zip(images, original_ranks):
            content.extend(
                [
                    {"type": "text", "text": f"Retrieved page rank P{rank}:"},
                    {"type": "image", "image": image},
                ]
            )
        return content

    def screen_messages(self, question: str, images: list[Image.Image]) -> list[dict]:
        content = self._page_content(images, [1, 2, 3, 4, 5])
        content.append({"type": "text", "text": SCREEN_PROMPT.format(question=question)})
        return [{"role": "user", "content": content}]

    def final_messages(
        self,
        question: str,
        images: list[Image.Image],
        selected_ranks: list[int],
        clues: list[dict],
    ) -> list[dict]:
        content = self._page_content(images, selected_ranks)
        clue_text = "\n".join(f"CLUE {clue['number']} [P{clue['page_rank']}]: {clue['fact']}" for clue in clues)
        navigation = f"Navigation clues:\n{clue_text}" if clue_text else "Navigation clues: none."
        content.append(
            {
                "type": "text",
                "text": (
                    f"{navigation}\n\n{FINAL_DISCLAIMER}\n\n{BASELINE_FINAL_INSTRUCTION}\n"
                    f"Question: {question}"
                ),
            }
        )
        return [{"role": "user", "content": content}]

    def direct_messages(self, question: str, images: list[Image.Image]) -> list[dict]:
        # Exact frozen R1 direct-answer semantics, extended mechanically to five ranks.
        content = []
        for rank, image in enumerate(images, start=1):
            content.extend(
                [
                    {"type": "text", "text": f"Retrieved page rank {rank}:"},
                    {"type": "image", "image": image},
                ]
            )
        content.append(
            {
                "type": "text",
                "text": f"{BASELINE_FINAL_INSTRUCTION}\nQuestion: {question}",
            }
        )
        return [{"role": "user", "content": content}]

    def generate(self, messages: list[dict], image_paths: list[str], max_new_tokens: int) -> tuple[str, dict]:
        torch = self.torch
        images = [Image.open(Path(path)).convert("RGB") for path in image_paths]
        dimensions = [[image.width, image.height] for image in images]
        try:
            # Replace image placeholders in the supplied message with the opened instances.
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
            estimated_visual_tokens = [int(t * h * w / (merge_size**2)) for t, h, w in grid_list]
            input_tokens = int(inputs["input_ids"].shape[-1])
            input_device = next(self.model.parameters()).device
            inputs = inputs.to(input_device)
            torch.cuda.synchronize()
            pre_allocated = torch.cuda.memory_allocated() / 1024**2
            pre_reserved = torch.cuda.memory_reserved() / 1024**2
            torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with _RssSampler() as rss, torch.inference_mode():
                generated = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=False,
                )
            torch.cuda.synchronize()
            elapsed_ms = (time.perf_counter() - started) * 1000
            trimmed = [out[len(inp) :] for inp, out in zip(inputs.input_ids, generated)]
            output_tokens = int(trimmed[0].numel())
            text = self.processor.batch_decode(
                trimmed,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False,
            )[0].strip()
            telemetry = {
                "input_image_count": len(images),
                "input_dimensions": dimensions,
                "input_tokens": input_tokens,
                "image_grid_thw": grid_list,
                "vision_merge_size": merge_size,
                "estimated_visual_tokens_per_page": estimated_visual_tokens,
                "estimated_visual_tokens_total": sum(estimated_visual_tokens),
                "output_tokens": output_tokens,
                "latency_ms": round(elapsed_ms, 2),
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
        placeholders = [Image.new("RGB", (1, 1)) for _ in image_paths]
        try:
            return self.generate(self.screen_messages(question, placeholders), image_paths, SCREEN_MAX_NEW_TOKENS)
        finally:
            for image in placeholders:
                image.close()

    def final(self, question: str, image_paths: list[str], selected_ranks: list[int], clues: list[dict]) -> tuple[str, dict]:
        placeholders = [Image.new("RGB", (1, 1)) for _ in image_paths]
        try:
            return self.generate(
                self.final_messages(question, placeholders, selected_ranks, clues),
                image_paths,
                FINAL_MAX_NEW_TOKENS,
            )
        finally:
            for image in placeholders:
                image.close()

    def direct(self, question: str, image_paths: list[str]) -> tuple[str, dict]:
        placeholders = [Image.new("RGB", (1, 1)) for _ in image_paths]
        try:
            return self.generate(self.direct_messages(question, placeholders), image_paths, FINAL_MAX_NEW_TOKENS)
        finally:
            for image in placeholders:
                image.close()

