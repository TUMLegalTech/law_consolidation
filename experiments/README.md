# How the runs were made

All runs evaluate the same 1,862 linked amendment units across 149 statute windows. Units classified as not applied count as non-matches in overall exact-match rates.

## Weights and inference servers

Model weights and inference servers are installed in dedicated server environments (separate from the client `uv.lock`) using the exact revisions pinned in `configs/local_endpoint.yaml`:

```bash
# Download pinned weights from Hugging Face (Gemma 4 requires accepting Google's terms on Hugging Face first)
hf download Qwen/Qwen3.6-35B-A3B-FP8 --revision 95a723d08a9490559dae23d0cff1d9466213d989 --local-dir /path/to/Qwen3.6-35B-A3B-FP8
hf download google/gemma-4-26B-A4B-it --revision 4d7ae4984b7db7de8f8457170b3f1a419ee76d52 --local-dir /path/to/gemma-4-26B-A4B-it

# Separate server virtual environments for the two vLLM versions
uv venv venv-vllm019 --python 3.12 && uv pip install --python venv-vllm019 "vllm==0.19.0"
uv venv venv-vllm032 --python 3.12 && uv pip install --python venv-vllm032 "vllm==0.32.0"
```

1. **Qwen3.6-35B-A3B-FP8 on two H200 GPUs** (`vLLM 0.19.0`, one blocking server per GPU in separate terminals, `disable_any_whitespace: true`; client uses `MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints.example.json`):

   ```bash
   source venv-vllm019/bin/activate && experiments/serve_qwen.sh 0 8001 /path/to/Qwen3.6-35B-A3B-FP8
   source venv-vllm019/bin/activate && experiments/serve_qwen.sh 1 8002 /path/to/Qwen3.6-35B-A3B-FP8
   ```

2. **Qwen3.6-35B-A3B-FP8 on two A40 GPUs** (`vLLM 0.19.0`, `--enforce-eager`, `--max-num-seqs 2`, used for the reported direct-editing runs; client uses `MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints_a40.example.json`):

   ```bash
   source venv-vllm019/bin/activate && experiments/serve_qwen.sh 0 8001 /path/to/Qwen3.6-35B-A3B-FP8 a40
   source venv-vllm019/bin/activate && experiments/serve_qwen.sh 1 8002 /path/to/Qwen3.6-35B-A3B-FP8 a40
   ```

3. **Gemma 4 26B-A4B-it on two A40 GPUs** (`vLLM 0.32.0`, tensor parallelism across GPUs 0 and 1 on port 8003; client uses `MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints_gemma.example.json`):

   ```bash
   source venv-vllm032/bin/activate && experiments/serve_gemma.sh 0,1 8003 /path/to/gemma-4-26B-A4B-it
   ```

Pipeline runs sample at temperature 0.6, top-p 0.95, top-k 20 with reasoning off (seed 0 unless noted), allowing 16,384 output tokens for plan generation and rewriting and 4,096 for verification, with no time limit. Concurrent GPU batching in vLLM can cause minor run-to-run variation even at fixed seeds.

## Reported runs (Tables 1, 3 and 4, and Appendix B)

| Condition | Configuration | Endpoints file (`MV_LAW_LOCAL_ENDPOINTS_FILE`) | Result table in `results/units/` | Hardware |
|---|---|---|---|---|
| Pipeline, main run (Qwen, seed 0) | `configs/qwen_seed0.toml` | `experiments/endpoints.example.json` | `qwen_seed0.csv` | two H200 |
| seed 1, seed 2 | `configs/qwen_seed1.toml`, `configs/qwen_seed2.toml` | `experiments/endpoints.example.json` | `qwen_seed1.csv`, `qwen_seed2.csv` | two H200 |
| Gemma 4 instead of Qwen | `configs/gemma4.toml` | `experiments/endpoints_gemma.example.json` | `gemma4.csv` | two A40 |
| no dependency planner (seed 0) | `configs/no_planner.toml` (see donor recipe below) | `experiments/endpoints.example.json` | `no_planner.csv` | two H200 |
| no dependency planner (seeds 1 and 2; Table 4) | `configs/no_planner_seed1.toml`, `configs/no_planner_seed2.toml` | `experiments/endpoints.example.json` | `no_planner_seed1.csv`, `no_planner_seed2.csv` | two H200 |
| with reviewed targets | `configs/given_targets_enforced.toml` | `experiments/endpoints.example.json` | `given_targets_enforced.csv` | two H200 |
| largest token limit | `configs/limits_max.toml` | `experiments/endpoints.example.json` | `limits_max.csv` | two H200 |
| Direct editing (seed 0; Table 1) | `configs/node_direct_editing.toml` | `experiments/endpoints_a40.example.json` | `node_direct_editing.csv` | two A40 |
| Direct editing (seeds 1 and 2; Table 4) | `configs/node_direct_editing_seed1.toml`, `configs/node_direct_editing_seed2.toml` | `experiments/endpoints_a40.example.json` | `node_direct_editing_seed1.csv`, `node_direct_editing_seed2.csv` | two A40 |
| Direct editing (with validation revisions; Appendix B) | `configs/node_direct_editing_val_retry.toml` | `experiments/endpoints_a40.example.json` | `node_direct_editing_val_retry.csv` | two A40 |
| Rule-based baseline | `configs/rules.toml` | *(none; CPU only)* | `rules.csv` | CPU only |

### Standard execution and extraction recipe

Set `MV_LAW_LOCAL_ENDPOINTS_FILE` to the matching endpoints file from the table above (`endpoints.example.json` for H200 Qwen, `endpoints_a40.example.json` for A40 Qwen, `endpoints_gemma.example.json` for Gemma 4) and use a **distinct `--out-dir` per run** when calling `build_unit_table.py` (each invocation clears `nonmatching_texts/` inside its output directory):

```bash
# Example: main pipeline run (qwen_seed0)
export MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints.example.json MV_LAW_LOCAL_API_KEY=none
uv run --frozen mv-law apply --config configs/qwen_seed0.toml --output runs/qwen_seed0 --confirm-full-run
uv run --frozen mv-law score --config configs/qwen_seed0.toml --output runs/qwen_seed0
python3 analysis/units/build_unit_table.py \
    --app-dir runs/qwen_seed0 --score-dir runs/qwen_seed0/score \
    --out-dir runs/units/qwen_seed0 --prefix qwen_seed0
python3 analysis/units/build_call_table.py --run runs/qwen_seed0 --out runs/units/qwen_seed0/calls.csv
python3 analysis/units/build_window_outside_changes.py --run qwen_seed0=runs/qwen_seed0 --out runs/units/qwen_seed0/outside.csv
```

`build_unit_table.py` writes the 46-column full diagnostic table `runs/units/<name>/<name>_units.csv`; `results/units/<name>.csv` is its 20-column projection keyed by `(law, window, document_id, unit_id)`:

```bash
python3 -c '
import csv
cols = next(csv.reader(open("results/units/qwen_seed0.csv", encoding="utf-8")))
rows = list(csv.DictReader(open("runs/units/qwen_seed0/qwen_seed0_units.csv", encoding="utf-8")))
with open("runs/units/qwen_seed0/projected.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader(); w.writerows(rows)
'
```

For `configs/rules.toml`, omit `MV_LAW_LOCAL_ENDPOINTS_FILE` and `build_call_table.py`; the deterministic CPU run finishes in about 10 minutes.

### No dependency planner (`configs/no_planner*.toml`)

To isolate dependency planning from plan-generation randomness, each no-planner run replays the sealed Step-1 plans generated by the pipeline run at the matching seed (`qwen_seed0`, `qwen_seed1`, `qwen_seed2`) and executes each located operation as its own single-operation batch in amendment-law order. The tracked `configs/no_planner*.toml` templates carry `plan_donor_seal_sha256 = "0000...0000"` as a fail-closed placeholder (`mv_law/repro/plan_donor.py`).

Place the disposable working config directly inside `runs/` (one directory below the repository root, so relative `../data/*` paths and the runtime `pyproject.toml` / `uv.lock` lookup two levels up resolve automatically without editing tracked files):

```bash
# 1. Complete and seal the matching pipeline seed first (preserving its response journal)
export MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints.example.json MV_LAW_LOCAL_API_KEY=none
uv run --frozen mv-law apply --config configs/qwen_seed0.toml --output runs/qwen_seed0 --confirm-full-run
uv run --frozen mv-law score --config configs/qwen_seed0.toml --output runs/qwen_seed0

# 2. Write runs/no_planner.toml and runs/local_endpoint.yaml with the donor seal SHA-256
DONOR_SHA=$(sha256sum runs/qwen_seed0/application/run_seal.json | awk '{print $1}')
mkdir -p runs
cp configs/local_endpoint.yaml runs/local_endpoint.yaml
sed "s/0000000000000000000000000000000000000000000000000000000000000000/${DONOR_SHA}/" \
    configs/no_planner.toml > runs/no_planner.toml

# 3. Replay plans without the dependency planner into a sibling directory of runs/qwen_seed0
export MV_LAW_PLAN_DONOR_DIR=runs/qwen_seed0/application
uv run --frozen mv-law apply --config runs/no_planner.toml --output runs/no_planner --confirm-full-run
uv run --frozen mv-law score --config runs/no_planner.toml --output runs/no_planner
python3 analysis/units/build_unit_table.py \
    --app-dir runs/no_planner --score-dir runs/no_planner/score \
    --out-dir runs/units/no_planner --prefix no_planner
```

Repeat with `qwen_seed1` / `no_planner_seed1.toml` and `qwen_seed2` / `no_planner_seed2.toml` for Table 4.

### Reviewed targets (`configs/given_targets_enforced.toml`)

Plan prompts and target lookup receive the unit's reviewed target paths (`information_condition = "oracle_targets"`), and `given_targets_check = "enforce"` rejects any rewrite touching a node outside the execution batch's combined reviewed targets (allowing up to two revision attempts before rolling back the batch with reason `changed_node_outside_given_targets`).

### Largest token limit (`configs/limits_max.toml`)

Each call receives the remainder of the 262,144-token context window after a conservative UTF-8 byte bound on the prompt and schema plus a 4,096-token safety margin (30,598 to 248,160 output tokens across calls in the run; `context_clamp_output_tokens`), with the 24,000-character per-field bound checked after parsing rather than inside the server grammar (`schema_string_bounds: validated_after_parsing`).

### Direct editing (`configs/node_direct_editing*.toml`)

`configs/node_direct_editing.toml` (and `_seed1.toml`, `_seed2.toml`) passes each eligible amendment unit's text and the canonical XML nodes of its named candidate sections to Qwen in one initial request (`mv_law/baselines/node_direct_edit.py`, with up to two format retries for malformed replies), omitting plan generation, dependency planning, the verification call, and validation revisions while reusing deterministic XML validation and the three unit-level scoring criteria. `configs/node_direct_editing_val_retry.toml` adds up to two revision requests after deterministic validation failure on the test copy.

## Compute

`results/compute.csv` lists GPU application hours (excluding offline scoring and data preparation): on H200, `2.2`, `2.0`, and `2.2` for `qwen_seed0`, `qwen_seed1`, and `qwen_seed2`, `2.5`, `2.0`, and `2.3` for `no_planner`, `no_planner_seed1`, and `no_planner_seed2`, `2.0` for `given_targets_enforced`, and `3.8` for `limits_max`; on A40, `3.0`, `3.6`, and `2.8` for `node_direct_editing` at seeds 0, 1, and 2 (`3.6` with validation revisions), and `4.2` for `gemma4`.
