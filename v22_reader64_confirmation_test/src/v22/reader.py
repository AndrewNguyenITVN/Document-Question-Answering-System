from __future__ import annotations
import gc,time
from PIL import Image
from .prompt_protocol import messages

class FrozenReader64:
    def __init__(self,cfg):
        import torch
        from transformers import AutoProcessor,BitsAndBytesConfig,Qwen2_5_VLForConditionalGeneration
        self.torch=torch; q=cfg['quantization']
        quant=BitsAndBytesConfig(load_in_4bit=q['load_in_4bit'],bnb_4bit_quant_type=q['bnb_4bit_quant_type'],
            bnb_4bit_use_double_quant=q['bnb_4bit_use_double_quant'],bnb_4bit_compute_dtype=torch.bfloat16)
        self.model=Qwen2_5_VLForConditionalGeneration.from_pretrained(cfg['model'],revision=cfg['revision'],torch_dtype=torch.bfloat16,
            quantization_config=quant,device_map=cfg['device_map'],attn_implementation=cfg['attn_implementation'],
            low_cpu_mem_usage=True,local_files_only=True).eval()
        p=cfg['processor']; self.processor=AutoProcessor.from_pretrained(cfg['model'],revision=cfg['revision'],min_pixels=p['min_pixels'],
            max_pixels=p['max_pixels'],use_fast=p['use_fast'],local_files_only=True)
        self.devices=sorted({str(x.device) for x in self.model.parameters()})
        if any(not x.startswith('cuda') for x in self.devices): raise RuntimeError('CPU parameter offload forbidden: '+','.join(self.devices))
        if not getattr(self.model,'is_loaded_in_4bit',False): raise RuntimeError('Reader is not 4-bit')
    def answer(self,question,image_paths,cfg):
        torch=self.torch; images=[Image.open(x).convert('RGB') for x in image_paths]
        try:
            text=self.processor.apply_chat_template(messages(question,len(images)),tokenize=False,add_generation_prompt=True)
            inputs=self.processor(text=[text],images=images,padding=True,return_tensors='pt').to(next(self.model.parameters()).device)
            torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats(); started=time.perf_counter()
            with torch.inference_mode():
                generated=self.model.generate(**inputs,max_new_tokens=cfg['max_new_tokens'],do_sample=False,temperature=None)
            elapsed=(time.perf_counter()-started)*1000
            trimmed=[out[len(inp):] for inp,out in zip(inputs.input_ids,generated)]
            answer=self.processor.batch_decode(trimmed,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0].strip()
            tel={'generation_ms':round(elapsed,2),'max_cuda_memory_allocated_mb':round(torch.cuda.max_memory_allocated()/1024**2,2),
                 'max_cuda_memory_reserved_mb':round(torch.cuda.max_memory_reserved()/1024**2,2)}
            del inputs,generated,trimmed; gc.collect(); torch.cuda.empty_cache()
            return answer,tel
        finally:
            for image in images: image.close()
