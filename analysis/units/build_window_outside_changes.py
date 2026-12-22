"""Per-window count of final changed nodes outside all reviewed targets (Appendix B).

Computes ``results/window_outside_changes.csv`` from one or more completed run folders
and the bundled XML snapshots using the independent standard-library canonical tree
re-implementation in ``analysis/units/reference_diff.py``.

    python3 analysis/units/build_window_outside_changes.py \
        --run qwen_seed0=runs/qwen_seed0 \
        --run node_direct_editing=runs/node_direct_editing \
        --out runs/window_outside_changes.csv

Columns:
  run                                   run name given on the command line
  law                                   bgb, stgb, estg or hgb
  window                                from_date__to_date
  outside_no_reference_direct_change    final direct changes outside all reviewed
                                        targets where the reference had no direct change
  omitted_descendants_uncredited        of these, removed descendants not recorded in
                                        any operation's changed_target_keys
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import reference_diff as cr  # noqa: E402

DIRECT = frozenset(cr.DIRECT_CHANGE_KINDS)


def _reference_direct_keys(
    cache: dict[tuple[str, str], set[str]],
    snapshots_root: Path,
    law: str,
    from_date: str,
    to_date: str,
) -> set[str]:
    key = (law, f"{from_date}__{to_date}")
    if key not in cache:
        before = cr.from_xml_path(snapshots_root / law / f"{from_date}.xml", law)
        after = cr.from_xml_path(snapshots_root / law / f"{to_date}.xml", law)
        diff = cr.build_reference_diff(before, after)
        cache[key] = {
            cr.metric_key(node)
            for node, item in diff.items()
            if item.get("change_kind") in DIRECT
        }
    return cache[key]


def build_rows(
    runs: list[tuple[str, Path]],
    evaluation_path: Path,
    snapshots_root: Path,
) -> list[dict[str, str]]:
    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    reviewed: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    windows: list[tuple[str, str, str, str]] = []
    for item in evaluation["windows"]:
        law = item["law"].lower()
        from_date, to_date = item["from_date"], item["to_date"]
        win = f"{from_date}__{to_date}"
        windows.append((law, win, from_date, to_date))
        for unit in item["source_units"]:
            reviewed[(law, win)] |= {
                cr.metric_key(target) for target in unit["expected_target_keys"]
            }

    ref_cache: dict[tuple[str, str], set[str]] = {}
    out_rows: list[dict[str, str]] = []
    for run_name, run_root in runs:
        app_root = (
            run_root / "application"
            if (run_root / "application").is_dir()
            else run_root
        )
        for law, win, from_date, to_date in windows:
            wdir = app_root / law / "windows" / f"{law}-{win}"
            pred_files = sorted((wdir / "predicted_diffs").glob("*.json"))
            if len(pred_files) != 1:
                found = len(pred_files)
                raise FileNotFoundError(
                    f"expected 1 predicted_diffs JSON in {wdir}, found {found}"
                )
            pred = json.loads(pred_files[0].read_text(encoding="utf-8"))
            final: dict[str, str] = {}
            for node, item in pred["target_evidence"].items():
                kind = item.get("change_kind")
                if kind in DIRECT:
                    final.setdefault(cr.metric_key(node), kind)
            recorded: set[str] = set()
            path_dir = wdir / "predicted_path_diffs" / win
            if final and not path_dir.is_dir():
                raise FileNotFoundError(
                    f"missing predicted_path_diffs directory {path_dir}"
                )
            if path_dir.is_dir():
                for path_file in sorted(path_dir.glob("*.json")):
                    payload = json.loads(path_file.read_text(encoding="utf-8"))
                    recorded |= {
                        cr.metric_key(node)
                        for node in payload.get("changed_target_keys", [])
                    }
            ref_direct = _reference_direct_keys(
                ref_cache, snapshots_root, law, from_date, to_date
            )
            outside = {
                node
                for node in final
                if node not in reviewed[(law, win)] and node not in ref_direct
            }
            omitted = {
                node
                for node in outside
                if final[node] == cr.REMOVED and node not in recorded
            }
            out_rows.append(
                {
                    "run": run_name,
                    "law": law,
                    "window": win,
                    "outside_no_reference_direct_change": str(len(outside)),
                    "omitted_descendants_uncredited": str(len(omitted)),
                }
            )
    return out_rows


def _parse_run(spec: str) -> tuple[str, Path]:
    if "=" not in spec:
        raise argparse.ArgumentTypeError("expected --run <name>=<run_dir>")
    name, raw_path = spec.split("=", 1)
    if not name:
        raise argparse.ArgumentTypeError("run name cannot be empty")
    return name, Path(raw_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--run",
        dest="runs",
        action="append",
        required=True,
        type=_parse_run,
        help="run specification <name>=<run_dir> (repeatable)",
    )
    parser.add_argument(
        "--evaluation",
        type=Path,
        default=ROOT / "data" / "evaluation.json",
    )
    parser.add_argument(
        "--snapshots",
        type=Path,
        default=ROOT / "data" / "snapshots",
    )
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    rows = build_rows(args.runs, args.evaluation, args.snapshots)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "run",
        "law",
        "window",
        "outside_no_reference_direct_change",
        "omitted_descendants_uncredited",
    ]
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
