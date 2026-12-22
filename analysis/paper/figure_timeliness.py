"""Draw Figure 5: timeliness of amendments per target statute (Section 5.1).

    python3 -m analysis.paper.figure_timeliness timeliness_by_statute.pdf

Reads ``results/timing/unit_timing.csv`` directly (using the verified effective dates in
``effective_date_corrected37``) and verifies the paper's counts before writing a vector
PDF. Requires ``matplotlib`` (see ``analysis/paper/requirements-figures.txt``).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from analysis.common import files
from analysis.paper import runs as r
from analysis.paper.figure_corpus import STATUTES
from analysis.paper.timing_numbers import classify

OUTCOMES = ("On time", "Late", "Undetermined")
BARS = ((0, 0.45), (2, 0.72), (1, 1.0))
EXPECTED_COUNTS = {
    "bgb": (241, 16, 7),
    "stgb": (194, 74, 11),
    "estg": (375, 455, 37),
    "hgb": (333, 33, 0),
}


def counts_from_records(path: Path) -> dict[str, tuple[int, int, int]]:
    counts = {law: [0, 0, 0] for law, _, _ in STATUTES}
    index_of = {"on time": 0, "late": 1, "undetermined": 2}
    for row in files.read_csv(path):
        kind = classify(row)
        if kind is not None:
            counts[row["law"]][index_of[kind]] += 1
    result = {law: (vals[0], vals[1], vals[2]) for law, vals in counts.items()}
    if path.resolve() == (r.RESULTS / "timing" / "unit_timing.csv").resolve():
        if result != EXPECTED_COUNTS:
            raise ValueError(
                f"timeliness counts {result} differ from {EXPECTED_COUNTS}"
            )
    return result


def _tint(colour: str, share: float) -> tuple[float, float, float]:
    import matplotlib as mpl

    rgb = mpl.colors.to_rgb(colour)
    return (
        share * rgb[0] + 1 - share,
        share * rgb[1] + 1 - share,
        share * rgb[2] + 1 - share,
    )


def render_pdf(
    counts_by_law: dict[str, tuple[int, int, int]], output: Path
) -> None:
    import matplotlib as mpl
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    from matplotlib.figure import Figure
    from matplotlib.patches import Patch

    width, height = 220, 140
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42}):
        fig = Figure(figsize=(width / 72, height / 72))
        FigureCanvasPdf(fig)
        ax = fig.add_axes((24 / width, 30 / height, 195 / width, 92 / height))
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
            counts = counts_by_law[law]
            total = sum(counts)
            labels.append("\n".join(name.rsplit(" ", 1)) + f"\n(n={total})")
            for offset, (outcome, share) in zip((-0.29, 0.0, 0.29), BARS, strict=True):
                rate = 100 * counts[outcome] / total
                ax.bar(index + offset, rate, width=0.27, color=_tint(colour, share))
                ax.text(
                    index + offset,
                    rate + 1.8,
                    f"{rate:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=6.0,
                    color="#202020",
                )
        ax.set_xticks(range(len(STATUTES)), labels)
        handles = [
            Patch(facecolor=_tint("#6b6b6b", share), label=OUTCOMES[outcome])
            for outcome, share in BARS
        ]
        ax.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, 1.2),
            ncol=3,
            frameon=False,
            fontsize=7.6,
            handlelength=1.4,
            handletextpad=0.45,
            columnspacing=1.3,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            output,
            format="pdf",
            metadata={
                "CreationDate": None,
                "Title": "Timeliness of amendments by statute",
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
        default=r.RESULTS / "timing" / "unit_timing.csv",
        help="unit_timing.csv path",
    )
    args = parser.parse_args(argv)
    target = args.output_flag or args.output
    if target is None:
        parser.error("provide an output PDF path")
    render_pdf(counts_from_records(args.records), target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
