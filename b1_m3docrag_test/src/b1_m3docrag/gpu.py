from __future__ import annotations

import torch


def reset_peak_vram() -> None:
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def peak_vram_mb() -> float:
    if not torch.cuda.is_available():
        return 0.0
    return round(torch.cuda.max_memory_reserved() / (1024 * 1024), 2)


def peak_cuda_allocated_mb() -> float:
    if not torch.cuda.is_available():
        return 0.0
    return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)


def peak_cuda_reserved_mb() -> float:
    return peak_vram_mb()
