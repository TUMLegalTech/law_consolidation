# Changelog

## 1.0.0

Initial release accompanying *The Law in Force, Not Yet Online: A Staged Evaluation of German Legislative Consolidation*:
- Reviewed dataset of 1,862 linked amendment units across 149 statute windows of four German federal statutes (`data/`, `results/timing/extracted_units.csv`), archived LotI crawl log and build stamps, and 55 verified Federal Law Gazette effective-date corrections (`analysis/timing/inputs/`).
- Staged LLM consolidation pipeline, deterministic rule-based baseline, single-step node-level direct-editing baseline, and unit-level scorer (`mv_law/`, `configs/`, `experiments/`).
- Per-unit outcome tables across all 14 reported runs and ablations (`results/units/`), call and target diagnostics (`results/`), anonymized 900-case (1,800-rating) double-annotation study with full case-to-unit crosswalk (`results/annotation/`), exact PDF generators for Figures 4–6 (`analysis/paper/figure_*.py`), and standard-library offline verification scripts recomputing all 434 values behind the paper's numbers in `reference/paper_numbers.json` (`analysis/`).
