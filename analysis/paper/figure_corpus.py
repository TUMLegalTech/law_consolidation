"""Draw Figure 4: corpus per target statute (Section 4).

    python3 -m analysis.paper.figure_corpus corpus_overview_by_statute.pdf

Reads ``results/timing/extracted_units.csv`` and ``data/evaluation.json`` directly and
verifies the paper's per-statute counts before writing a vector PDF. Requires
``matplotlib`` (``pip install -r analysis/paper/requirements-figures.txt``).
"""

from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

from analysis.common import files
from analysis.paper import runs as r

STATUTES = (
    ("bgb", "Civil Code", "#0072B2"),
    ("stgb", "Criminal Code", "#D55E00"),
    ("estg", "Income Tax Act", "#009E73"),
    ("hgb", "Commercial Code", "#CC79A7"),
)
PANELS = (
    "Federal Law Gazette\ndocuments",
    "Statute\nwindows",
    "Reviewed amendment\nunits",
    "Linked amendment\nunits",
)
EXPECTED_COUNTS = {
    "bgb": (69, 43, 530, 265),
    "stgb": (44, 29, 405, 279),
    "estg": (62, 56, 1184, 951),
    "hgb": (34, 21, 396, 367),
}
EXPECTED_TOTALS = (209, 149, 2515, 1862)


def counts_from_records(
    units_path: Path, evaluation_path: Path
) -> dict[str, tuple[int, int, int, int]]:
    rows = files.read_csv(units_path)
    evaluation = files.read_json(evaluation_path)
    windows = collections.Counter(
        window["law"].lower() for window in evaluation["windows"]
    )
    counts: dict[str, tuple[int, int, int, int]] = {}
    for law, _, _ in STATUTES:
        mine = [row for row in rows if row["law"] == law]
        counts[law] = (
            len({row["document_id"] for row in mine}),
            windows[law],
            len(mine),
            sum(row["in_cohort"] == "1" for row in mine),
        )
    totals = tuple(
        sum(counts[law][index] for law, _, _ in STATUTES) for index in range(4)
    )
    if counts != EXPECTED_COUNTS or totals != EXPECTED_TOTALS:
        raise ValueError(f"corpus counts {counts} differ from {EXPECTED_COUNTS}")
    return counts


def render_pdf(
    counts_by_law: dict[str, tuple[int, int, int, int]], output: Path
) -> None:
    import matplotlib as mpl
    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    from matplotlib.figure import Figure
    from matplotlib.patches import Patch

    legend, title_space, panel_height, row_gap = 21, 19, 37, 4
    width = 220
    height = legend + 2 * (title_space + panel_height) + row_gap + 1
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42}):
        fig = Figure(figsize=(width / 72, height / 72))
        FigureCanvasPdf(fig)
        panel_width, left, gap = 100, 6, 14
        first = height - legend - title_space - panel_height
        bottoms = (first, first - row_gap - title_space - panel_height)
        for index, title in enumerate(PANELS):
            row, column = divmod(index, 2)
            x0 = left + column * (panel_width + gap)
            ax = fig.add_axes(
                (
                    x0 / width,
                    bottoms[row] / height,
                    panel_width / width,
                    panel_height / height,
                )
            )
            values = [counts_by_law[law][index] for law, _, _ in STATUTES]
            colours = [colour for _, _, colour in STATUTES]
            ax.bar(range(4), values, width=0.72, color=colours)
            for x, value in enumerate(values):
                ax.text(
                    x,
                    value + max(values) * 0.04,
                    f"{value:,}",
                    ha="center",
                    va="bottom",
                    fontsize=6.6,
                    color="#202020",
                )
            ax.set_xlim(-0.55, 3.55)
            ax.set_ylim(0, max(values) * 1.22)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.spines["bottom"].set(color="#666666", linewidth=0.6)
            ax.set_title(title, fontsize=7.2, pad=3)
        handles = [
            Patch(facecolor=colour, edgecolor="none", label=name)
            for _, name, colour in STATUTES
        ]
        fig.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, 1.0),
            ncol=2,
            frameon=False,
            fontsize=7.2,
            handlelength=1.2,
            handleheight=0.8,
            handletextpad=0.4,
            columnspacing=1.2,
            labelspacing=0.25,
            borderaxespad=0.1,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            output,
            format="pdf",
            metadata={"CreationDate": None, "Title": "Corpus per target statute"},
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        help="output PDF path",
    )
    parser.add_argument(
        "--output",
        dest="output_flag",
        type=Path,
        help="output PDF path (alternative to positional argument)",
    )
    parser.add_argument(
        "--units",
        type=Path,
        default=r.RESULTS / "timing" / "extracted_units.csv",
        help="extracted_units.csv path",
    )
    parser.add_argument(
        "--evaluation",
        type=Path,
        default=r.ROOT / "data" / "evaluation.json",
        help="data/evaluation.json path",
    )
    args = parser.parse_args(argv)
    target = args.output_flag or args.output
    if target is None:
        parser.error("provide an output PDF path")
    counts = counts_from_records(args.units, args.evaluation)
    render_pdf(counts, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
