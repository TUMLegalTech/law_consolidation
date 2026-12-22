# The Law in Force, Not Yet Online: code and data

[![CI](https://github.com/TUMLegalTech/law_consolidation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/TUMLegalTech/law_consolidation/actions/workflows/ci.yml)

This repository accompanies [*The Law in Force, Not Yet Online: A Staged Evaluation of German Legislative Consolidation*](https://arxiv.org/abs/2612.35459). The [paper release](https://github.com/TUMLegalTech/law_consolidation/releases/tag/v1.0.0) covers 1,862 linked amendment units across four statutes, drawn from 2,515 units in 184 Federal Law Gazette documents.

The [datasheet](docs/DATASHEET.md) describes the inputs and their sources. The [run guide](experiments/README.md#reported-runs-tables-1-3-and-4-and-appendix-b) maps all 14 reported runs to their configurations and result tables. The [annotation guide](results/annotation/README.md#task-3-and-the-source-texts) covers the 900 paired judgments and the evidence available to the raters.

## Check the numbers and figures of the paper

Nothing here needs a GPU, model weights or a network connection after installation.

```bash
python3 -m analysis.paper --check     # recompute all 434 values in reference/paper_numbers.json (~20 seconds, stdlib only)
python3 -m analysis.paper             # print all numbers by paper section and table
python3 analysis/timing/unit_timing.py --out-dir runs/timing   # regenerate results/timing/unit_timing.csv byte-for-byte
```

To regenerate the three data-driven figures of the paper (Figures 4, 5 and 6) as vector PDFs, install `matplotlib` (`pip install -r analysis/paper/requirements-figures.txt`):

```bash
python3 -m analysis.paper.figure_corpus runs/figures/figure4_corpus.pdf
python3 -m analysis.paper.figure_timeliness runs/figures/figure5_timeliness.pdf
python3 -m analysis.paper.figure_application runs/figures/figure6_application.pdf
```

`python3 -m analysis.paper` uses the Python 3.10+ standard library and `Europe/Berlin` time zone data.
It recomputes the statistics from the published tables. Fresh model outputs can vary with batching, even at the same seed (Appendix B).

The offline check uses [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.12. It verifies all 2,044 input checksums, runs the non-live tests and lint checks, audits tracked content in Git checkouts and checks all 434 values. The optional output directory receives `recomputed_paper_numbers.json`.

```bash
./scripts/reproduce.sh offline runs/offline
```

A `Dockerfile` is also included (`docker build -t mv-law . && docker run --rm mv-law data verify`).

| Paper section / figure / table | Source files | Command |
|---|---|---|
| Section 3.2, Section 4, Figure 4 (corpus, skipped snapshots, unlinked units) | `results/timing/extracted_units.csv`, `data/evaluation.json`, `analysis/timing/inputs/archive_builds.csv` | `python3 -m analysis.paper`; figure: `python3 -m analysis.paper.figure_corpus runs/figures/figure4_corpus.pdf` |
| Section 5.1, Figure 5, Table 2, Appendix A (timing and archive checks) | `results/timing/unit_timing.csv`, `analysis/timing/inputs/quantlaw/log.md`, `results/timing/checks_per_year.csv` | `python3 -m analysis.paper`; figure: `python3 -m analysis.paper.figure_timeliness runs/figures/figure5_timeliness.pdf` |
| Section 5.2, Figure 6 (main pipeline run: Qwen, seed 0) | `results/units/qwen_seed0.csv`, `results/calls.csv`, `results/plan_refusals.csv`, `results/wrong_target_set_causes.csv` | `python3 -m analysis.paper`; figure: `python3 -m analysis.paper.figure_application runs/figures/figure6_application.pdf` |
| Section 5.3, Table 1 (baselines, ablations, seeds, Gemma 4) | `results/units/*.csv`, `results/calls_node_direct_editing*.csv`, `results/window_outside_changes.csv`, `results/compute.csv` | `python3 -m analysis.paper` |
| Appendix B, Table 3 (failing stages and mismatch criteria) | `results/units/*.csv`, `results/planner_withheld_operations.csv` | `python3 -m analysis.paper` |
| Appendix B, Table 4 (no-planner and direct-editing seed repeats) | `results/units/no_planner_seed*.csv`, `results/units/node_direct_editing_seed*.csv`, `results/units/qwen_seed*.csv` | `python3 -m analysis.paper` |
| Appendix B (largest context-allowed token limit) | `results/units/limits_max.csv`, `results/calls_limits_max.csv` | `python3 -m analysis.paper` |
| Sections 3.2 and 5.4, Table 5, Appendix C (double annotation) | `results/annotation/paired_ratings.csv`, `results/annotation/cases.csv`, `results/units/qwen_seed0.csv` | `python3 -m analysis.paper` |

## Layout

| Folder | Content |
|---|---|
| `mv_law/` | staged pipeline (plan generation, target lookup, dependency planning, validation/verification, batch execution/rollback, scoring) and baselines (`mv_law/baselines/`) |
| `configs/` | one configuration file per reported experimental condition (`experiments/README.md`) |
| `data/` | blind and evaluation inputs: amendment units, amendment texts, 178 statute snapshots, links and initial dates, SHA-256 checksums |
| `experiments/` | server launch scripts, endpoint templates, plan-donor recipe, and GPU hours for every run |
| `results/` | per-unit outcome tables (`results/units/`), call and target diagnostics, timing tables (`results/timing/`), and anonymized paired human-annotation ratings + unit crosswalk (`results/annotation/`) |
| `analysis/` | `paper/` (paper numbers and Figures 4–6), `timing/` (timing derivation), `units/` (post-run CSV extractors), `common/` (CSV/JSON helpers, stratified cluster bootstrap) |
| `reference/` | expected paper numbers (`paper_numbers.json`) and standalone `data/lag.json` manifest check (`lag_manifest_check.json`) |
| `scripts/` | offline verification runner (`reproduce.sh`), `lag_manifest_check.json` verifier, and fail-closed release audit |
| `tests/` | unit, hash-closure, protocol and paper-number verification tests |
| `docs/DATASHEET.md` | dataset datasheet |

## Run the pipeline and baselines

`configs/rules.toml` requires no GPU or LLM server and reproduces the deterministic rule-based baseline (`16.0%` exact match) on CPU in about 10 minutes:

```bash
uv run --frozen mv-law apply --config configs/rules.toml --output runs/rules --confirm-full-run
uv run --frozen mv-law score --config configs/rules.toml --output runs/rules
python3 analysis/units/build_unit_table.py --app-dir runs/rules --score-dir runs/rules/score \
    --out-dir runs/units/rules --prefix rules
```

Running LLM conditions uses a self-hosted vLLM server (`experiments/README.md` gives full setup, Gemma 4 and A40 endpoints, and the plan-donor procedure for `configs/no_planner*.toml`):

```bash
export MV_LAW_LOCAL_ENDPOINTS_FILE=experiments/endpoints.example.json MV_LAW_LOCAL_API_KEY=none
uv run --frozen mv-law apply --config configs/qwen_seed0.toml --output runs/qwen_seed0 --confirm-full-run
uv run --frozen mv-law score --config configs/qwen_seed0.toml --output runs/qwen_seed0
python3 analysis/units/build_unit_table.py --app-dir runs/qwen_seed0 --score-dir runs/qwen_seed0/score \
    --out-dir runs/units/qwen_seed0 --prefix qwen_seed0
```

**Blind runs.** During application, each statute window sees only the earlier snapshot, the amendment unit texts and structural signals extracted from them. Later snapshots, reviewed links and evaluation manifests are opened only after application outputs are sealed and hashed. `configs/given_targets_enforced.toml` is the sole exception and is explicitly marked `information_condition = "oracle_targets"` in its run contract, seal and score summary.

## Protocol identifiers and terminology crosswalk

`mv_law/repro/contract.py` binds the SHA-256 digests of the application-closure package files, the selected run configuration and provider-profile YAML, the blind application manifest and input closure, and `pyproject.toml` / `uv.lock` into each sealed run contract (while recording the three post-seal scoring files in `score_summary.json`):

- **Scoring protocol identifier:** `scoring_protocol = "legacy_v6_batch_attribution"` (and its historical docstring in `mv_law/repro/scoring.py`) is a frozen protocol identifier; the scorer implements Section 5.2's target-set rule (crediting changed nodes outside a unit's reviewed targets to another applied unit in the window when those nodes belong to that peer unit's reviewed targets).
- **Standalone lag manifest vs. Section 5.1 timing:** `mv-law lag --standalone` + `reference/lag_manifest_check.json` verifies the integrity of `data/lag.json` (dates before the 55 Gazette effective-date corrections made in manual review and stored in `analysis/timing/inputs/date_corrections.json`), whereas `analysis/timing/unit_timing.py` and `python3 -m analysis.paper` compute Section 5.1's reviewed end-of-effective-day timing results.
- **Code-to-paper terms:** `gii` = LotI (*Gesetze im Internet*); `links` / `expected_target_keys` = reviewed targets; `oracle_targets` = with reviewed targets; `plan refused` / `no_plan` = plan rejected; `transaction` = execution batch; `reflection` = verification call.

## Licences

Code: Apache 2.0 (`LICENSE`). Annotations, manifests and result tables: CC BY 4.0 (`DATA_LICENSE.md`). Official German federal legal texts, model references (`THIRD_PARTY_NOTICES.md`) and the pinned QuantLaw crawl log (`analysis/timing/inputs/quantlaw/`) carry their respective terms.
