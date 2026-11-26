---
title: "Streaming 35B Sparse MoE LLMs (67 GiB BF16, 10,240 Experts) in 3.8 GiB VRAM: Fused Triton Q4 GEMV and Merkle Paging"
slug: "streaming-35b-sparse-moe-in-3-8gb-vram"
date: "2026-11-26"
author: "Suru · Martian Academy"
summary: "How DeimosStream runs 35B Qwen3.6-35B-A3B inside 3.77–5.35 GiB CUDA VRAM and OLMoE-1B-7B in 1.06 GiB Apple Metal memory with 40.85x faster fused Triton Q4 kernels, SHA-256 Merkle proofs, and 0.0 logit drift."
tags: ["Sparse MoE", "CUDA Triton", "Apple MLX", "C++17", "LLM Inference", "Cryptography"]
---

Frontier 2026 Sparse and Hybrid Mixture-of-Experts language models such as `Qwen/Qwen3.6-35B-A3B` pack `35B` total parameters (`66.97 GiB` in BF16 across `40` hybrid layers x `256` experts = `10,240` routed experts), yet activate only `3B` parameters (`Top-8` experts per layer) on any single token.

Despite that `96.9%` per-token sparsity, standard inference engines require all `21 GiB` of quantized weights (or `67 GiB` BF16) to sit in VRAM before decoding a single token — immediately crashing 6 GB, 8 GB, and 15 GB GPUs as well as 8 GB / 16 GB Unified Memory Macs.

This article breaks down the storage, kernel, and caching architecture behind [DeimosStream](https://github.com/martianacademy/deimos-stream) — the Sparse MoE twin engine to [PhobosStream](https://github.com/martianacademy/phobos-stream).

## 1. The Three Bottlenecks of On-Demand MoE Expert Paging

Simply `mmap`-ing `.safetensors` files and loading missing experts on the fly fails in practice for three reasons:

1. **OS page misalignment & unverified cold reads:** Unaligned expert slices trigger read amplification across 4 KB / 16 KB NVMe pages and provide zero integrity guarantee against corrupted external shards.
2. **Unfused Python/PyTorch 4-bit dequantization spikes:** Unpacking Group-64 Q4 weights into temporary FP16 tensors before `matmul` adds `+153 MiB` transient VRAM spikes and `2.97 ms/layer` kernel launch overhead on Turing/Ampere GPUs.
3. **Cold-miss PCIe stalls & stream hazards:** Without cross-layer router lookahead and strict WAW/WAR CUDA stream fences, expert slot eviction either stalls token decode or overwrites active slots mid-GEMV.

## 2. Architecture: `DEIMIDX2` Page-Aligned Merkle Store + Fused Hardware Kernels

DeimosStream converts a `66.97 GiB` BF16 checkpoint shard-by-shard (even inside a `12.7 GiB` RAM VM) into a compact `20.99 GiB` `DEIMIDX2` store:
- **16 KB page-aligned Q4 expert arena (`cas_experts_q4.bin`):** Every expert occupies contiguous 16 KB-aligned pages with a SHA-256 leaf hash verified against an in-RAM `1.70 MiB` Merkle tree (`10,240 / 10,240` cold proofs verified).
- **Fused `sm_75+` CUDA Triton Q4 MoE GEMV (`triton_q4.py`):** Performs in-register Group-64 dequantization and FP32 accumulation without materializing FP16 weights — cutting layer latency **`40.85x` (`2.972 ms -> 0.073 ms`)** and transient VRAM spikes from `+153 MiB` to `+0.02 MiB` (`r = 0.99999994`), alongside a **`10.19x` faster** fused INT8 `248K` vocabulary `lm_head` GEMV (`25.03 ms -> 2.46 ms`).
- **Native Apple Silicon Metal parity:** The exact same `DEIMIDX2` store runs on Apple Metal via `mx.gather_qmm` + fused `gated_delta_update` with `Pearson r = 1.000000` against PyTorch.

## 3. Verified CUDA Benchmark: `Qwen/Qwen3.6-35B-A3B` on a Single 15 GB Tesla T4

| Configuration (`Tesla T4`, `PyTorch 2.11`, `Triton 3.8`) | Active / Peak VRAM | VRAM Saved vs BF16 | Expert Cache Hit Rate | Decode Speed |
| :--- | :--- | :--- | :--- | :--- |
| Monolithic BF16 (`66.97 GiB`) | `66,965 MiB` (OOM) | `0.0%` | `100.0%` | Crashes (`>4.6x` T4) |
| DeimosStream Ultra-Low (`--slots 8 --tau 0.85`) | `3,829.7` / `3,859.8 MiB` | `-94.37%` (4–6 GB GPU) | `85.21%` | `1.74 tok/s` |
| DeimosStream Balanced (`--slots 32 --tau 0.85`) | `5,449.7` / `5,479.8 MiB` | `-92.01%` (8 GB GPU) | `92.91%` | `3.16 tok/s` |
| DeimosStream Trusted SSD (`--slots 32 --no-verify`) | `5,449.7` / `5,479.8 MiB` | `-92.01%` (8 GB GPU) | `92.91%` | `4.38 tok/s` |
| DeimosStream Exact Zero-Skip (`--slots 32 --tau 1.00`) | `5,449.7` / `5,479.8 MiB` | `-92.01%` | `88.46%` (`0.0` logit diff) | `3.25 tok/s` |

At `--tau 1.0`, `8/256`-slot and `32/256`-slot paging produce **`0.00000000` maximum logit difference** across all `248,320` vocabulary logits and all `40` hybrid layers.

## 4. Verified Apple Silicon Metal Benchmark: `OLMoE-1B-7B` (`13.20 GiB` FP16 on M4 Max)

| Execution Mode (`16 Layers x 64 Experts`, `Top-8`) | Peak Metal VRAM | VRAM Saved | Cache Hit Rate | Decode Speed | Perplexity (↓) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Monolithic FP16 Baseline | `13,613.4 MiB` | `0.0%` | `100.0%` | `142.24 tok/s` | `6.4182` |
| Naive On-Demand FP16 (`mx.stack`) | `4,567.9 MiB` | `66.4%` | `19.0%` | `4.71 tok/s` | `6.4182` |
| DeimosStream Low-VRAM (`--slots 16 --tau 0.85`) | `1,518.8 MiB` | `88.8%` | `93.3%` | `55.62 tok/s` | `6.2285` |
| DeimosStream Ultra-Low (`--slots 8 --tau 0.85`) | `1,086.8 MiB` | `92.0%` | `88.4%` | `45.53 tok/s` | `6.2541` |

## Reproducible Code & Install

DeimosStream is MIT-licensed and available on PyPI and GitHub:
- **PyPI:** `pip install -U deimos-stream`
- **Repository:** [github.com/martianacademy/deimos-stream](https://github.com/martianacademy/deimos-stream)
