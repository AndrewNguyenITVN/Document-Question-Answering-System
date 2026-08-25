from __future__ import annotations

import time

import torch
from PIL import Image
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

from .gpu import peak_vram_mb, reset_peak_vram


class QwenReader:
    def __init__(self, model_name: str, max_pixels: int = 1024 * 28 * 28):
        reset_peak_vram()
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
        ).eval()
        self.processor = AutoProcessor.from_pretrained(
            model_name,
            min_pixels=256 * 28 * 28,
            max_pixels=max_pixels,
            use_fast=False,
        )

    @torch.inference_mode()
    def answer(self, question: str, image_paths: list[str], max_new_tokens: int = 128) -> tuple[str, float, float]:
        images = [Image.open(path).convert("RGB") for path in image_paths]
        content = []
        for rank in range(len(images)):
            content.extend([
                {"type": "text", "text": f"Retrieved page rank {rank + 1}:"},
                {"type": "image"},
            ])
        content.append({"type": "text", "text": f"Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"})
        messages = [{"role": "user", "content": content}]
        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.processor(text=[text], images=images, padding=True, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = inputs.to(device)
        started = time.perf_counter()
        generated = self.model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
        prediction = self.processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0].strip()
        return prediction, round(elapsed_ms, 2), peak_vram_mb()
