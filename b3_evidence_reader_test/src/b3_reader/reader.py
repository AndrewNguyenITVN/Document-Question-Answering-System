from __future__ import annotations

import gc
import time
from pathlib import Path

import torch
from PIL import Image
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration


def reset_cuda_peak() -> None:
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def cuda_telemetry() -> dict:
    if not torch.cuda.is_available():
        return {"max_cuda_memory_allocated_mb": 0.0, "max_cuda_memory_reserved_mb": 0.0}
    return {
        "max_cuda_memory_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
        "max_cuda_memory_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
    }


class FrozenQwenReader:
    def __init__(self, model_name: str, max_pixels: int):
        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_name,
            torch_dtype=torch.bfloat16,
            quantization_config=quantization,
            device_map="auto",
            attn_implementation="sdpa",
            low_cpu_mem_usage=True,
            local_files_only=True,
        ).eval()
        self.processor = AutoProcessor.from_pretrained(
            model_name,
            min_pixels=256 * 28 * 28,
            max_pixels=max_pixels,
            use_fast=False,
            local_files_only=True,
        )
        self.model_name = model_name
        self.parameter_devices = sorted({str(parameter.device) for parameter in self.model.parameters()})
        if any(not device.startswith("cuda") for device in self.parameter_devices):
            raise RuntimeError("B3 forbids CPU parameter offload: " + ", ".join(self.parameter_devices))
        method = getattr(self.model, "is_loaded_in_4bit", False)
        if not method:
            raise RuntimeError("Reader did not report is_loaded_in_4bit=True")

    def _generate(self, messages: list[dict], images: list[Image.Image] | None, max_new_tokens: int) -> tuple[str, dict]:
        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        kwargs = {"text": [text], "padding": True, "return_tensors": "pt"}
        if images is not None:
            kwargs["images"] = images
        inputs = self.processor(**kwargs)
        device = next(self.model.parameters()).device
        inputs = inputs.to(device)
        reset_cuda_peak()
        started = time.perf_counter()
        with torch.inference_mode():
            generated = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                temperature=None,
            )
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
        output = self.processor.batch_decode(
            trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )[0].strip()
        telemetry = {"generation_ms": elapsed_ms, **cuda_telemetry()}
        del inputs, generated, trimmed
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return output, telemetry

    def direct_answer(self, question: str, image_paths: list[str], max_new_tokens: int) -> tuple[str, dict]:
        images = [Image.open(path).convert("RGB") for path in image_paths]
        content = []
        for rank in range(len(images)):
            content.extend([{"type": "text", "text": f"Retrieved page rank {rank + 1}:"}, {"type": "image"}])
        content.append({"type": "text", "text": f"Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"})
        try:
            return self._generate([{"role": "user", "content": content}], images, max_new_tokens)
        finally:
            for image in images:
                image.close()
            del images

    def extract_page(self, prompt: str, image_path: str, max_new_tokens: int) -> tuple[str, dict]:
        image = Image.open(image_path).convert("RGB")
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        try:
            return self._generate(messages, [image], max_new_tokens)
        finally:
            image.close()

    def synthesize_text(self, prompt: str, max_new_tokens: int) -> tuple[str, dict]:
        messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
        return self._generate(messages, None, max_new_tokens)

