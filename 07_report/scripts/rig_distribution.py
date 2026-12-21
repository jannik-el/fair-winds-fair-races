"""Write the rig-type bar chart (fig-rigs) for the report.

Counts the rig of every annotated vessel in tallships.db (the latest annotation,
as build_database.py copied it onto `vessel`). Writes
07_report/generated/rig_distribution.svg, which report.typ includes.

    uv run python 07_report/scripts/rig_distribution.py

Bars are coloured like the leaves of the rig tree (05_annotation/plot_rig_tree.py),
by how much of the rig is square. "Other" is not a leaf there, so it is grey.

The SVG keeps its text as text (svg.fonttype = none), so Typst sets the labels in
the report's own font.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "05_annotation"))
from plot_rig_tree import FAMILIES  # noqa: E402
from rig_tree import RIGS  # noqa: E402
DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated" / "rig_distribution.svg"

OTHER = ("#ececec", "#888888")  # fill, edge
INK = "#0b0b0b"
INK_2 = "#52514e"
FONT = "New Computer Modern"


def colour(rig: str) -> tuple[str, str]:
    """(fill, edge) of the rig's family in the rig tree."""
    if rig == "Other":
        return OTHER
    for _, fill, edge, members in FAMILIES:
        if members is None or rig in members:
            return fill, edge
    raise AssertionError(rig)


def main() -> None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    counts = con.execute("SELECT rig, COUNT(*) FROM vessel WHERE rig IS NOT NULL GROUP BY rig").fetchall()
    con.close()
    # the order of RIGS: biggest, most square rig first, down to the single-masted ones
    counts.sort(key=lambda rc: RIGS.index(rc[0]))
    rigs, n = [r for r, _ in counts], [c for _, c in counts]

    # Typst draws the text in this font; matplotlib only needs it for sizing, so a fallback is fine
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    # a fixed hashsalt and no date keep the SVG byte-identical when the plot has not changed
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT, "font.size": 8})
    fig, ax = plt.subplots(figsize=(3.3, 0.18 * len(rigs) + 0.3))
    y = range(len(rigs))
    fills, edges = zip(*map(colour, rigs))
    ax.barh(y, n, height=0.7, color=fills, edgecolor=edges, linewidth=0.6)
    for yi, ni in zip(y, n):
        ax.text(ni + 0.25, yi, str(ni), va="center", ha="left", color=INK, fontsize=7.5)

    ax.set_yticks(list(y), rigs, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, max(n) * 1.1)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=3)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(INK_2)
    ax.spines["left"].set_linewidth(0.6)

    ax.legend(handles=[Patch(facecolor=fill, edgecolor=edge, linewidth=0.6, label=name)
                       for name, fill, edge, _ in FAMILIES],
              loc="upper right", frameon=False, fontsize=7, handlelength=1.2, handleheight=0.8,
              labelcolor=INK)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    print(f"wrote {OUT.relative_to(ROOT)}: {sum(n)} vessels, {len(rigs)} rig types")


if __name__ == "__main__":
    main()
