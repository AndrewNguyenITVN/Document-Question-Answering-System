from __future__ import annotations

import gc
import time

from PIL import Image

from .prompt_protocol import messages


class FrozenReader64:
    def __init__(self, cfg: dict):
        import accelerate
        import bitsandbytes
        import torch
        import transformers
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

        self.torch = torch
        quant = cfg["quantization"]
        quantization = BitsAndBytesConfig(
            load_in_4bit=quant["load_in_4bit"],
            bnb_4bit_quant_type=quant["bnb_4bit_quant_type"],
            bnb_4bit_use_double_quant=quant["bnb_4bit_use_double_quant"],
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            cfg["model"],
            revision=cfg["revision"],
            torch_dtype=torch.bfloat16,
            quantization_config=quantization,
            device_map=cfg["device_map"],
            attn_implementation=cfg["attn_implementation"],
            low_cpu_mem_usage=True,
            local_files_only=True,
        ).eval()
        processor_cfg = cfg["processor"]
        self.processor = AutoProcessor.from_pretrained(
            cfg["model"],
            revision=cfg["revision"],
            min_pixels=processor_cfg["min_pixels"],
            max_pixels=processor_cfg["max_pixels"],
            use_fast=processor_cfg["use_fast"],
            local_files_only=True,
        )
        self.devices = sorted({str(parameter.device) for parameter in self.model.parameters()})
        if any(not device.startswith("cuda") for device in self.devices):
            raise RuntimeError("CPU parameter offload forbidden: " + ",".join(self.devices))
        if not getattr(self.model, "is_loaded_in_4bit", False):
            raise RuntimeError("Frozen Reader64 is not loaded in 4-bit")
        self.environment = {
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "transformers": transformers.__version__,
            "bitsandbytes": bitsandbytes.__version__,
            "accelerate": accelerate.__version__,
            "gpu": torch.cuda.get_device_name(0),
            "model_parameter_devices": self.devices,
        }

    def answer(self, question: str, image_paths: list[str], cfg: dict) -> tuple[str, dict]:
        torch = self.torch
        images = [Image.open(path).convert("RGB") for path in image_paths]
        try:
            chat_text = self.processor.apply_chat_template(messages(question, len(images)), tokenize=False, add_generation_prompt=True)
            inputs = self.processor(text=[chat_text], images=images, padding=True, return_tensors="pt")
            inputs = inputs.to(next(self.model.parameters()).device)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with torch.inference_mode():
                generated = self.model.generate(
                    **inputs,
                    max_new_tokens=cfg["max_new_tokens"],
                    do_sample=False,
                    temperature=None,
                )
            elapsed_ms = (time.perf_counter() - started) * 1000
            trimmed = [output[len(input_ids) :] for input_ids, output in zip(inputs.input_ids, generated)]
            raw_prediction = self.processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0].strip()
            telemetry = {
                "generation_tokens": int(trimmed[0].numel()),
                "latency_ms": round(elapsed_ms, 2),
                "cuda_telemetry": {
                    "max_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
                    "max_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
                },
            }
            del inputs, generated, trimmed
            gc.collect()
            torch.cuda.empty_cache()
            return raw_prediction, telemetry
        finally:
            for image in images:
                image.close()

