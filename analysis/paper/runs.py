"""Per-unit results of every reported run, and the rates and intervals in the paper.

A run is one CSV file in ``results/units/``: one row per amendment unit, 1,862 rows in
149 statute windows. A unit is *applied* when its status is ``applied``. It *matches*
when, in addition, target set, change kind and text equal the reference
(``joint_class`` is ``match_all_three``).

Intervals are 95% percentile intervals of a bootstrap that draws statute windows with
replacement within each statute (10,000 draws). A difference draws the same windows for
both runs. The seeds are fixed, so every number is reproducible to the last digit.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from functools import cached_property
from pathlib import Path

from analysis.common import files, keys, stats

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
REPLICATES = 10_000
SEED = 20261113

Row = Mapping[str, str]
Test = Callable[[Row], bool]

# The nine reported rows of Table 1, named after their configurations in configs/.
TITLES = {
    "qwen_seed0": "Pipeline, main run",
    "qwen_seed1": "seed 1",
    "qwen_seed2": "seed 2",
    "gemma4": "Gemma 4 instead of Qwen",
    "no_planner": "no dependency planner",
    "given_targets_enforced": "with reviewed targets",
    "limits_max": "largest token limit",
    "node_direct_editing": "Direct editing",
    "rules": "Rule-based baseline",
}
MAIN = "qwen_seed0"

# Post hoc single-seed control reported in Appendix B (Direct editing with revisions).
CONTROLS = {
    "node_direct_editing_val_retry": "Direct editing (with validation revisions)",
}

# Repeats with seeds 1 and 2 (Table 4, Section 5.3 and Appendix B), paired by seed.
SEED_REPEATS = {
    "node_direct_editing_seed1": "qwen_seed1",
    "node_direct_editing_seed2": "qwen_seed2",
    "no_planner_seed1": "qwen_seed1",
    "no_planner_seed2": "qwen_seed2",
}


def applied(row: Row) -> bool:
    return row["status"] == "applied"


def matches(row: Row) -> bool:
    return row["joint_class"] == "match_all_three"


def applied_without_match(row: Row) -> bool:
    return applied(row) and not matches(row)


def stopped_at_cap(row: Row) -> bool:
    """Not applied because a model call of the unit reached its output cap."""
    return not applied(row) and (
        row["limit_kind"] == "output_cap" or "output_cap" in row["status_reason"]
    )


class Run:
    """One run: the rows of its table, by unit key."""

    def __init__(self, name: str, rows: list[dict[str, str]] | None = None) -> None:
        self.name = name
        source = rows or files.read_csv(RESULTS / "units" / f"{name}.csv")
        self.units = keys.index_units(source)
        if len(self.units) != len(source):
            raise ValueError(f"{name}: a unit occurs twice")

    def __len__(self) -> int:
        return len(self.units)

    def count(self, test: Test) -> int:
        return sum(1 for row in self.units.values() if test(row))

    def share(self, test: Test) -> float:
        return self.count(test) / len(self)

    @cached_property
    def windows(self) -> dict[tuple[str, str], list[keys.UnitKey]]:
        out: dict[tuple[str, str], list[keys.UnitKey]] = {}
        for key in self.units:
            out.setdefault((key[0], key[1]), []).append(key)
        return out

    def interval(self, test: Test, seed: int = SEED) -> tuple[float, float]:
        """Interval of the share of units that pass the test."""
        return _interval(self, lambda key: test(self.units[key]), seed)


def difference(
    run: Run, reference: Run, test: Test, seed: int = SEED + 1
) -> tuple[float, float, float]:
    """Share of ``run`` minus share of ``reference``, with its paired interval."""
    return mean_difference((run,), (reference,), test, seed)


def mean_difference(
    runs: Sequence[Run],
    references: Sequence[Run],
    test: Test,
    seed: int = SEED + 1,
) -> tuple[float, float, float]:
    """Mean share of ``runs`` minus ``references`` across paired seeds."""
    if not runs or len(runs) != len(references):
        raise ValueError("runs and references must be non-empty and equal in length")
    first = runs[0]
    unit_set = set(first.units)
    for other in (*runs[1:], *references):
        if set(other.units) != unit_set:
            raise ValueError(f"{other.name} and {first.name} cover different units")
    n_seeds = len(runs)
    size = {w: n_seeds * len(ks) for w, ks in first.windows.items()}
    total = {
        w: sum(
            int(test(ref.units[k])) - int(test(run.units[k]))
            for k in ks
            for run, ref in zip(runs, references, strict=True)
        )
        for w, ks in first.windows.items()
    }

    def statistic(sample: list[tuple[str, str]]) -> float:
        return sum(total[w] for w in sample) / sum(size[w] for w in sample)

    strata = {window: window[0] for window in size}
    low, high = stats.cluster_bootstrap_interval(
        size, statistic, REPLICATES, seed, strata
    )
    mean_diff = sum(
        run.share(test) - ref.share(test)
        for run, ref in zip(runs, references, strict=True)
    ) / n_seeds
    return mean_diff, -high, -low


def _interval(
    run: Run, value: Callable[[keys.UnitKey], int], seed: int
) -> tuple[float, float]:
    size = {window: len(unit_keys) for window, unit_keys in run.windows.items()}
    total = {w: sum(int(value(k)) for k in ks) for w, ks in run.windows.items()}

    def statistic(sample: list[tuple[str, str]]) -> float:
        return sum(total[w] for w in sample) / sum(size[w] for w in sample)

    strata = {window: window[0] for window in size}
    return stats.cluster_bootstrap_interval(size, statistic, REPLICATES, seed, strata)


def first_failure(run: Run) -> dict[str, int]:
    """Where the units of a run ended: the rows of Table 3. A unit counts once."""
    out: Counter[str] = Counter()
    for row in run.units.values():
        out[_outcome(row)] += 1
    return dict(out)


def _outcome(row: Row) -> str:
    if applied(row):
        return {
            "match_all_three": "match",
            "target_set_nonexact": "target set",
            "kind_mismatch": "change kind",
        }.get(row["joint_class"], "text")
    if stopped_at_cap(row):
        return "output cap"
    return {
        "validation": "validation",
        "dependency_planner": "dependency planner",
        "no_plan": "plan refused",
    }.get(row["abstain_family"], "other")
