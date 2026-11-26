---
title: "Running 25.6 GB BF16 Video DiTs in 1.8 GB VRAM: CUDA Stream Races, In-Place MMDiT Mutations, and Zero-DMA Caching"
slug: "running-25gb-bf16-video-dits-in-1-8gb-vram"
date: "2026-11-27"
author: "Suru · Martian Academy"
summary: "How we decoupled Peak GPU Memory from 14B–33B diffusion model size on CUDA and Apple Silicon MLX without 4-bit quantization — including two subtle PyTorch allocator and MMDiT bugs we hit along the way."
tags: ["PyTorch", "CUDA", "Diffusion", "Apple MLX", "ComfyUI", "Systems Engineering"]
---

Large video and image Diffusion Transformers (`Wan2.1-14B`, full BF16 `HunyuanVideo-13B`, `FLUX.1`, `MiniMax-H3`, and `Z-Image-Turbo`) routinely exceed the VRAM of consumer GPUs and Unified Memory laptops. While 4-bit quantization shrinks weights, it often introduces severe spatial and temporal degradation on diffusion backbones.

This engineering note documents the exact memory bottlenecks we measured, two silent numerical bugs uncovered during real-hardware testing, one popular attention optimization that failed our benchmark gate, and the measured latency/VRAM trade-offs implemented in [PhobosStream](https://github.com/martianacademy/phobos-stream) (`v0.5.0`) and [ComfyUI-PhobosStream](https://github.com/martianacademy/ComfyUI-PhobosStream).

## 1. Problem Statement: Why Stage Offload and Native `--lowvram` Still Hit Hardware Walls

Even after isolating `Text Encoder -> DiT -> Tiled VAE` into three sequential execution stages with explicit allocator flushes between stages, four concrete limits remain:

1. **Full BF16 MMDiT checkpoints exceed 24 GB GPUs:** Full BF16 `HunyuanVideo-13B` (`20 double_blocks + 40 single_blocks`) occupies `25.64 GB` on disk. Under an enforced `24.0 GiB` ceiling (RTX 3090 / 4090 class), standard GPU loading crashes immediately with `CUDA OutOfMemoryError` at `24.48 GiB`.
2. **Synchronous layer shuttling keeps VRAM high and stalls on PCIe:** On `Wan2.1-T2V-14B FP8` (`14.29 GB`, 40 blocks, `832x480 x 17` frames, 12 steps) on a `14.58 GiB` NVIDIA Tesla T4, ComfyUI's native `--lowvram` peaks at **`14,135.9 MB` (`13.80 GiB`)** and takes **`180.73 s` (`15.06 s/step`)**.
3. **3D / ViT3D Video VAEs crash Stage 3:** `MiniMax-H3`'s 36-block `4.85 GB` `ViT3D` Video VAE decoding `141` frames (`736x416`) crashes a `14.5 GiB` T4 (`> 14,300.8 MB`) because all 36 decoder blocks, unused encoder weights, and multi-tile spatial row buffers remain resident together.
4. **4-bit quantization degrades DiT image quality:** On a `19.5 GB` `Z-Image-Turbo BF16 + Qwen 3.4B + VAE` suite (`1024x1024`, 8 steps), `Q4` quantization reduced Metal memory to `4.81 GB`, but dropped PSNR to **`19.25 dB` (`16.22 px` MAE)** compared to full BF16.

## 2. Solution Layer 1: Async Double-Buffered PCIe Streaming and the `CUDACachingAllocator` Race

To decouple Peak VRAM from model size while preserving exact BF16/FP8 weights:
- Repeating transformer blocks are discovered automatically, materialized into **4-thread parallel pinned host RAM** (`pin_memory`), and replaced on GPU with 0-element placeholder tensors.
- A dedicated CUDA `prefetch_stream` copies `block[i+1]` asynchronously while the default `compute_stream` executes `block[i]`.

### Bug 1: Silent GEMM Weight Corruption (`max_abs_diff = 9.656`)

In early CUDA benchmarks on a 24-block FP16 DiT, streamed outputs randomly diverged from the monolithic reference (`max_abs_diff = 9.656`) without raising any CUDA error.

**Root Cause:** Prefetched weight tensors were allocated on `prefetch_stream`, consumed by matrix multiplications on `compute_stream`, and released in `block[i]`'s post-forward hook. Because PyTorch's `CUDACachingAllocator` tracks buffer liveness per-stream unless explicitly notified, `prefetch_stream` immediately recycled `block[i]`'s GPU memory block to DMA-overwrite `block[i+2]` **while `compute_stream` was still mid-matmul on `block[i]`**.

```python
# Fix: bind prefetched tensor lifetime to compute_stream + 2-deep Event backpressure
dev_tensor.record_stream(compute_stream)
done_event = torch.cuda.Event()
done_event.record(compute_stream)
inflight_events.append(done_event)
if len(inflight_events) >= 2:
    inflight_events.pop(0).synchronize()
```

**Verified Outcome:** `max_abs_diff` dropped to **`0.0` (bit-exact)**, Peak VRAM fell from `4,610.0 MB` to **`322.2 MB` (`93.0%` saved)**, and 4-step latency measured **`1.074 s` vs `1.024 s` monolithic (`+4.9%` PCIe overhead)**.

## 3. Solution Layer 2: Zero-DMA First-Block Residual Caching and the In-Place MMDiT Trap

First-Block / TeaCache methods always execute `block[0]`, measure the relative L1 change in `delta_0(t) = block_0(x_t) - x_t`, and reuse the previous step's residual `R_rest = out_final - out_0` when accumulated change stays below threshold `tau`.

Coupling this cache directly to `TorchBlockStreamer` turns a compute optimization into a **PCIe bandwidth optimization**: on a cache hit, `skip_active = True` suppresses async DMA transfers for all `N - 1` skipped blocks.

| `Wan2.1-14B FP8` (`832x480x17`, 12 Steps, Tesla T4) | Peak CUDA VRAM | VRAM Saved | 12-Step Time (`s/step`) | Speedup | Fidelity (`PSNR / Cosine`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| ComfyUI Native `--lowvram` | `14,135.9 MB` | `0.0%` | `180.73 s` (`15.06 s`) | `1.00x` | Reference |
| Phobos `cpu_offload` (`tau = 0.0`, Lossless) | `1,808.2 MB` | `87.2%` | `178.83 s` (`14.90 s`) | `1.01x` | `99.99 dB` (`1.0000` bit-exact) |
| Phobos + Zero-DMA FBCache (`tau = 0.12`) | `1,960.5 MB` | `86.1%` | `120.39 s` (`10.03 s`) | `1.50x` | `42.67 dB` (`0.9995` cos) |
| Phobos + Zero-DMA FBCache (`tau = 0.22`) | `1,960.5 MB` | `86.1%` | `93.11 s` (`7.76 s`) | `1.94x` | `35.91 dB` (`0.9973` cos) |

### Bug 2: Dual-Stream MMDiT Collapse to `7.94 dB` PSNR (`FLUX.1` & `HunyuanVideo-13B`)

Extending `FirstBlockResidualCache` to dual-stream MMDiTs (`double_blocks` returning `(img, txt)`, followed by `cat(txt, img)` and `single_blocks`) exposed two subtle traps:

1. **Leading text-refiner blocks:** `HunyuanVideo` executes 2 `txt_in` token-refiner blocks before `double_blocks`. Leading pure-text groups must be excluded so `probe_block_index` lands on `double_blocks.0`.
2. **In-place `+=` residual zeroing:** Our first `25.64 GB` BF16 `HunyuanVideo-13B` test skipped `7/12` steps unconditionally and collapsed to `7.94 dB` PSNR (`0.296` cosine similarity). Inspecting ComfyUI's `DoubleStreamBlock.forward` (`img += ...`, `txt += ...`) and `SingleStreamBlock.forward` (`x += ...`) revealed that both mutate inputs **in-place**. Capturing group entry anchors with `.detach()` without `.clone()` aliased storage with the mutated outputs, turning both `delta_0` and stored group residuals into exact zeros (`0.0`).

Snapshotting pre-call group entry tensors via `.detach().clone()` and popping group anchors immediately at group exit restored full MMDiT fidelity under an enforced `24.0 GiB` RTX 4090 cap:

| `HunyuanVideo-13B` Full BF16 (`25.64 GB`, `24.0 GiB` Cap, 12 Steps) | Peak CUDA VRAM | VRAM vs Model | 12-Step Time | Speedup | Fidelity (`PSNR / Cosine`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Stock `--highvram` / ComfyUI `--lowvram` | `> 24,534.5 MB` (OOM) | Crash | — | — | `CUDA OutOfMemoryError` |
| Phobos `cpu_offload` (`tau = 0.0`, Lossless) | `1,807.1 MB` (`1.76 GiB`) | `-92.8%` | `12.12 s` | `1.00x` | `99.99 dB` (`1.0000` bit-exact) |
| Phobos + MMDiT FBCache (`tau = 0.12`) | `1,861.5 MB` (`1.82 GiB`) | `-92.6%` | `10.45 s` | `1.16x` | `36.85 dB` (`0.9950` cos) |
| Phobos + MMDiT FBCache (`tau = 0.18`) | `1,861.5 MB` (`1.82 GiB`) | `-92.6%` | `7.92 s` | `1.53x` | `28.05 dB` (`0.9616` cos) |

## 4. Negative Benchmark Result: Why We Rejected `sageattention==1.0.6`

Every candidate optimization had to pass a live hardware speed and PSNR gate before merging. When we benchmarked PyPI `sageattention==1.0.6` (Triton v1) against native PyTorch `2.11+cu128` SDPA on `49`-frame `Wan2.1-14B` (`20,280` tokens per head) on an A100:
- **Native PyTorch 2.11 SDPA:** `36.75 s` (`4.59 s/step`), `3,863.3 MB` (`3.77 GiB`) Peak VRAM, `99.99 dB` PSNR.
- **PyPI `sageattention==1.0.6`:** `39.90 s` (slower) and `23.95 dB` PSNR (lossy).

We rejected `sageattention==1.0.6` and shipped `PhobosAttentionFastpath` with only verified **lossless (`0.0` diff)** paths: `<SM80` clamped BF16-to-FP16 fused SDPA (`-1.11 GiB` VRAM on Turing) and non-Flash query-chunked SDPA (`chunk_size=8192`).

## 5. Apple Silicon Unified Memory (`MLX`): Hybrid Residency vs Pure `mmap` vs `Q4`

On Unified Memory Macs, pinning the first `K` pre-fused (`QKV` + `W13`) BF16 blocks in Metal up to a fixed Unified Memory budget (`6 GB` or `8 GB`) and `mmap`-streaming only the remaining `N - K` overflow blocks beat 4-bit `Q4` in both speed and visual quality on an Apple M4 Max (`19.5 GB` `Z-Image-Turbo BF16 + Qwen 3.4B + VAE` at `1024x1024`, 8 steps):

![1024x1024 Z-Image-Turbo Martian Base rendered via PhobosStream MLX hybrid_stream in 8.14 GB Peak Metal Memory at 38.18 dB PSNR](/assets/martian-base-zimage.png)

| Apple Metal Execution Mode (`1024x1024`, 8 Steps) | Peak Metal RAM | Memory Saved | Denoise (`Wall`) | Quality (`PSNR`) |
| :--- | :--- | :--- | :--- | :--- |
| Monolithic BF16 | `26,445.0 MB` | `0.0%` | `36.80 s` (`41.97 s`) | Reference BF16 |
| Phobos 3-Stage + 4-bit `Q4` | `4,814.7 MB` | `81.8%` | `66.89 s` (`69.72 s`) | `19.25 dB` (lossy) |
| Phobos Pure `mmap` `block_stream` | `1,601.0 MB` | `93.9%` | `71.45 s` (`75.04 s`) | Lossless BF16 |
| Phobos `hybrid_stream` (`6 GB` Budget, 14/32 Resident) | `6,068.5 MB` | `77.1%` | `50.69 s` (`54.05 s` w/ cache) | `38.00 dB` (`+13.1 dB` over Q4) |
| Phobos `hybrid_stream` (`8 GB` Budget, 20/32 Resident) | `8,138.8 MB` | `69.2%` | `49.57 s` (`54.60 s`) | `38.18 dB` (`-50.4%` SSD reads) |

## Reproducible Code & Install

All benchmarks, streaming hooks, and ComfyUI nodes (`v0.5.0`) are open-source under the MIT license:
- **PyPI:** `pip install -U phobos-stream` ([phobos-stream on GitHub](https://github.com/martianacademy/phobos-stream))
- **Official Comfy Registry:** `comfy node install comfyui-phobosstream` ([ComfyUI-PhobosStream on GitHub](https://github.com/martianacademy/ComfyUI-PhobosStream))
