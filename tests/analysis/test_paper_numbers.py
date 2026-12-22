"""The released results give the numbers of the paper."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from analysis.common import files
from analysis.paper import (
    application,
    figure_application,
    figure_corpus,
    figure_timeliness,
    timing_numbers,
)
from analysis.paper import runs as r
from analysis.paper.__main__ import REFERENCE, compare, compute
from analysis.units import build_window_outside_changes


def test_every_number_of_the_paper_is_reproduced():
    assert compare(compute(), files.read_json(REFERENCE)) == []


def test_release_contains_only_results_for_the_paper():
    # Table 1, the additional seed repeats in Table 4 and the Appendix B control.
    reported = set(r.TITLES) | set(r.SEED_REPEATS) | set(r.CONTROLS)
    assert len(reported) == 14
    diagnostics = {
        "plan_refusals.csv",
        "planner_withheld_operations.csv",
        "units_stopped_at_a_cap.csv",
        "window_outside_changes.csv",
        "wrong_target_set_causes.csv",
    }
    expected = {
        *(f"units/{name}.csv" for name in reported),
        *diagnostics,
        "calls.csv",
        "calls_limits_max.csv",
        *(f"calls_{name}.csv" for name in reported if name.startswith("node_direct_")),
        "compute.csv",
        "timing/checks_per_year.csv",
        "timing/extracted_units.csv",
        "timing/unit_timing.csv",
        "annotation/cases.csv",
        "annotation/paired_ratings.csv",
        "annotation/guidelines_de.md",
        "annotation/README.md",
        "README.md",
    }
    assert {
        p.relative_to(r.RESULTS).as_posix()
        for p in r.RESULTS.rglob("*")
        if p.is_file()
    } == expected
    for name in diagnostics:
        assert {row["run"] for row in files.read_csv(r.RESULTS / name)} <= reported
    gpu_runs = [row["runs"] for row in files.read_csv(r.RESULTS / "compute.csv")]
    assert sorted(gpu_runs) == sorted(reported - {"rules"})


def test_a_changed_number_is_reported():
    expected = files.read_json(REFERENCE)
    found = {part: dict(values) for part, values in expected.items()}
    found["Table 1"]["gemma4: units matched"] = "1"
    problems = compare(found, expected)
    assert len(problems) == 1 and "gemma4: units matched" in problems[0]


@pytest.mark.parametrize(
    "name",
    sorted((*r.TITLES, *r.CONTROLS, *r.SEED_REPEATS)),
)
def test_every_run_covers_the_same_units_once(name):
    run = r.Run(name)
    assert len(run) == 1862
    assert len(run.windows) == 149
    assert set(run.units) == set(r.Run(r.MAIN).units)


def test_every_unit_has_exactly_one_outcome():
    for name in (
        "qwen_seed0",
        "given_targets_enforced",
        "limits_max",
        "node_direct_editing",
        "node_direct_editing_val_retry",
        "gemma4",
        "rules",
    ):
        assert sum(r.first_failure(r.Run(name)).values()) == 1862


def test_the_interval_is_reproducible_and_contains_the_rate():
    run = r.Run("qwen_seed0")
    low, high = run.interval(r.matches)
    assert low < run.share(r.matches) < high
    assert (low, high) == run.interval(r.matches)


def test_the_difference_of_a_run_to_itself_is_zero():
    run = r.Run("rules")
    assert r.difference(run, run, r.matches) == (0.0, 0.0, 0.0)


def test_retroactive_units_are_left_out_of_the_timing():
    with (r.RESULTS / "timing" / "unit_timing.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    kinds = [timing_numbers.classify(row) for row in rows]
    assert kinds.count(None) == 86
    assert set(kinds) == {None, "on time", "late", "undetermined"}


def test_points_never_print_a_negative_zero():
    assert application.points(-0.0001) == "0.0"
    assert application.points(0.0134) == "+1.3"


def test_figure_counts_match_the_paper():
    assert (
        figure_corpus.counts_from_records(
            r.RESULTS / "timing" / "extracted_units.csv",
            r.ROOT / "data" / "evaluation.json",
        )
        == figure_corpus.EXPECTED_COUNTS
    )
    assert (
        figure_timeliness.counts_from_records(
            r.RESULTS / "timing" / "unit_timing.csv"
        )
        == figure_timeliness.EXPECTED_COUNTS
    )
    assert (
        figure_application.counts_from_records(
            r.RESULTS / "units" / "qwen_seed0.csv"
        )
        == figure_application.EXPECTED_MAIN_COUNTS
    )


def test_window_outside_changes_generator_detects_recorded_and_omitted_nodes(
    tmp_path: Path,
):
    eval_path = tmp_path / "evaluation.json"
    eval_path.write_text(
        json.dumps(
            {
                "windows": [
                    {
                        "law": "HGB",
                        "from_date": "2019-07-18",
                        "to_date": "2019-07-24",
                        "source_units": [
                            {"expected_target_keys": ["Paragraph:10/Absatz:1"]}
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    wdir = (
        tmp_path
        / "run"
        / "application"
        / "hgb"
        / "windows"
        / "hgb-2019-07-18__2019-07-24"
    )
    (wdir / "predicted_diffs").mkdir(parents=True)
    (wdir / "predicted_path_diffs" / "2019-07-18__2019-07-24").mkdir(parents=True)
    (wdir / "predicted_diffs" / "window.json").write_text(
        json.dumps(
            {
                "target_evidence": {
                    "Paragraph:999/Absatz:1": {"change_kind": "modified_directly"},
                    "Paragraph:999/Absatz:2": {"change_kind": "removed"},
                }
            }
        ),
        encoding="utf-8",
    )
    (
        wdir / "predicted_path_diffs" / "2019-07-18__2019-07-24" / "op1.json"
    ).write_text(
        json.dumps({"changed_target_keys": ["Paragraph:999/Absatz:1"]}),
        encoding="utf-8",
    )
    rows = build_window_outside_changes.build_rows(
        [("test_run", tmp_path / "run")],
        eval_path,
        r.ROOT / "data" / "snapshots",
    )
    assert rows == [
        {
            "run": "test_run",
            "law": "hgb",
            "window": "2019-07-18__2019-07-24",
            "outside_no_reference_direct_change": "2",
            "omitted_descendants_uncredited": "1",
        }
    ]
