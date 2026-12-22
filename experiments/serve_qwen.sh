#!/usr/bin/env bash
# Start one vLLM server for Qwen3.6-35B-A3B-FP8 (revision 95a723d0) on one GPU.
# Usage: serve_qwen.sh <gpu index> <port> <folder with the weights> [a40]
# The server disallows whitespace between JSON tokens (disable_any_whitespace: true), as in all reported Qwen runs.
# Pipeline runs used vLLM 0.19.0 on H200 GPUs with native FP8 and CUDA graphs.
# Passing "a40" uses the A40 GPU flags of the reported node-level direct-editing runs (no CUDA graphs, at most two sequences).
set -euo pipefail
gpu=${1:?gpu index}; port=${2:?port}; weights=${3:?folder with the weights}; kind=${4:-h200}
flags=(--served-model-name Qwen/Qwen3.6-35B-A3B-FP8 --host 127.0.0.1 --port "${port}"
       --tensor-parallel-size 1 --pipeline-parallel-size 1 --max-model-len 262144 --max-num-batched-tokens 8192
       --enable-chunked-prefill --enable-prefix-caching --dtype bfloat16 --kv-cache-dtype auto --quantization fp8
       --reasoning-parser qwen3 --language-model-only --trust-remote-code --generation-config vllm
       --structured-outputs-config '{"backend":"xgrammar","disable_any_whitespace":true}')
if [[ "${kind}" == a40 ]]; then
  flags+=(--gpu-memory-utilization 0.95 --enforce-eager --max-num-seqs "${MAX_NUM_SEQS:-2}")
else
  flags+=(--gpu-memory-utilization 0.90 --max-num-seqs "${MAX_NUM_SEQS:-16}")
fi
CUDA_VISIBLE_DEVICES="${gpu}" exec vllm serve "${weights}" "${flags[@]}"
