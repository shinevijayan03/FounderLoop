---
name: cpu-gpu-codesign
description: Analyze and optimize end-to-end CPU-GPU execution paths, including preprocessing, host memory, transfers, kernels, synchronization, batching, and pipeline overlap.
---

# Analyze
data ingress → CPU preprocessing → host memory → transfer → device memory → kernels/operators → synchronization → postprocessing.

Classify the dominant bottleneck as:
- compute;
- memory;
- transfer;
- synchronization;
- communication;
- input pipeline.

Measure before changing architecture. Optimize the bottleneck, not the most interesting component.
