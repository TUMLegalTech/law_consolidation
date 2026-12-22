"""Draw Figure 6: application outcomes per target statute (Section 5.2).

    python3 -m analysis.paper.figure_application application_outcomes_by_statute.pdf

Reads ``results/units/qwen_seed0.csv`` (or another per-unit table supplied via
``--records``) and draws paired applied and exact-match bars per statute. Requires
``matplotlib`` (``pip install -r analysis/paper/requirements-figures.txt``).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from analysis.common import files
from analysis.paper import runs as r
from analysis.paper.figure_corpus import STATUTES

EXPECTED_MAIN_COUNTS = {
    "bgb": (265, 218, 167),
    "stgb": (279, 203, 139),
    "estg": (951, 789, 526),
    "hgb": (367, 302, 218),
}


def counts_from_records(path: Path) -> dict[str, tuple[int, int, int]]:
    counts = {law: [0, 0, 0] for law, _, _ in STATUTES}
    for row in files.read_csv(path):
        group = counts[row["law"]]
        group[0] += 1
        group[1] += row["status"] == "applied"
        group[2] += row["joint_class"] == "match_all_three"
    result = {law: (vals[0], vals[1], vals[2]) for law, vals in counts.items()}
    if path.resolve() == (r.RESULTS / "units" / "qwen_seed0.csv").resolve():
        if result != EXPECTED_MAIN_COUNTS:
            raise ValueError(
                f"application counts {result} differ from {EXPECTED_MAIN_COUNTS}"
            )
    return result


def _tint(colour: str, share: float = 0.45) -> tuple[float, float, float]:
    import matplotlib as mpl

    rgb = mpl.colors.to_rgb(colour)
    return (
        share * rgb[0] + 1 - share,
        share * rgb[1] + 1 - share,
        share * rgb[2] + 1 - share,
    )


def _ink(fill: str | tuple[float, float, float]) -> str:
    import matplotlib as mpl

    def luminance(colour: str | tuple[float, float, float]) -> float:
        linear = [
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            for c in mpl.colors.to_rgb(colour)
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    background, dark = luminance(fill), luminance("#202020")
    return (
        "white"
        if 1.05 / (background + 0.05) > (background + 0.05) / (dark + 0.05)
        else "#202020"
    )


def render_pdf(
    counts_by_law: dict[str, tuple[int, int, int]], output: Path
) -> None:
    import matplotlib as mpl
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    from matplotlib.figure import Figure
    from matplotlib.patches import Patch

    width, height = 220, 136
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42}):
        fig = Figure(figsize=(width / 72, height / 72))
        FigureCanvasPdf(fig)
        ax = fig.add_axes((24 / width, 30 / height, 195 / width, 88 / height))
        ax.set_xlim(-0.5, len(STATUTES) - 0.5)
        ax.set_ylim(0, 100)
        ticks = (0, 25, 50, 75, 100)
        ax.set_yticks(ticks, [f"{tick}%" for tick in ticks])
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.5)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set(color="#666666", linewidth=0.6)
        ax.tick_params(axis="x", length=0, labelsize=7.4, pad=3)
        ax.tick_params(axis="y", length=0, labelsize=7, pad=2)
        labels = []
        for index, (law, name, colour) in enumerate(STATUTES):
            units, applied, exact = counts_by_law[law]
            labels.append("\n".join(name.rsplit(" ", 1)) + f"\n(n={units})")
            bars: tuple[
                tuple[int, int, float, str | tuple[float, float, float]], ...
            ] = (
                (applied, units, -0.20, _tint(colour)),
                (exact, applied, 0.20, colour),
            )
            for count, total, offset, fill in bars:
                x = index + offset
                rate = 100 * count / total
                ax.bar(x, rate, width=0.36, color=fill)
                label_x = index + (-0.225 if offset < 0 else 0.225)
                ax.text(
                    label_x,
                    rate + 2.1,
                    f"{rate:.1f}%",
                    ha="center",
                    va="bottom",
                    fontsize=6.6,
                )
                ax.text(
                    x,
                    rate / 2,
                    str(count),
                    ha="center",
                    va="center",
                    fontsize=7.2,
                    color=_ink(fill),
                )
        ax.set_xticks(range(len(STATUTES)), labels)
        handles = [
            Patch(facecolor=_tint("#6b6b6b"), label="Applied"),
            Patch(facecolor="#6b6b6b", label="Exact match"),
        ]
        ax.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, 1.22),
            ncol=2,
            frameon=False,
            fontsize=8,
            handlelength=1.4,
            handletextpad=0.45,
            columnspacing=1.5,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            output,
            format="pdf",
            metadata={
                "CreationDate": None,
                "Title": "Application outcomes by statute",
            },
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", nargs="?", type=Path, help="output PDF path")
    parser.add_argument(
        "--output",
        dest="output_flag",
        type=Path,
        help="output PDF path (alternative to positional argument)",
    )
    parser.add_argument(
        "--records",
        type=Path,
        default=r.RESULTS / "units" / "qwen_seed0.csv",
        help="per-unit CSV table of the run (default: results/units/qwen_seed0.csv)",
    )
    args = parser.parse_args(argv)
    target = args.output_flag or args.output
    if target is None:
        parser.error("provide an output PDF path")
    render_pdf(counts_from_records(args.records), target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
