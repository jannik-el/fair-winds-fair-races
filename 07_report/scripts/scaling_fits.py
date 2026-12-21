"""Write the power-law plots used to estimate missing dimensions (Missing Variables).

Two fits on log-log axes, as in 06_annotation_review/annotation_review.ipynb:

    sail area      against LOA            (guide: LOA², geometric similarity)
    displacement   against LOA            (guide: LOA³, a weight scales with volume)

Everything comes from tallships.db: the annotated vessels and the values
build_database.py copied onto `vessel` from their latest annotation. Points are
coloured like the leaves of the rig tree (05_annotation/plot_rig_tree.py).

Writes, under 07_report/generated/:
    scaling_fits.svg   the two plots stacked, one column wide, with one shared legend
    scaling_fits.typ   the fitted numbers, for the text

    uv run python 07_report/scripts/scaling_fits.py

Each fit is least squares on log x and log y, i.e. y = a * x^b. The band is the 95 %
bootstrap prediction band (vessels resampled with replacement, 2,000 refits, each with a
resampled residual), where a single vessel is expected to fall. The line's own confidence
band is computed but not drawn: it is too narrow to see. The exponent's interval
comes from the same refits.
The vessel furthest from the line (largest residual in log space) is labelled.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402
from scipy import stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "05_annotation"))
from plot_rig_tree import FAMILIES  # noqa: E402

DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated"

LEVEL = 0.95
N_BOOT = 2000  # bootstrap resamples
SEED = 0      # fixed, so the SVG only changes when the data does
OTHER = ("Other", "#ececec", "#888888")
INK, INK_2, GRID, GUIDE = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"


@dataclass
class Fit:
    a: float      # y = a * x^b
    b: float
    b_lo: float   # confidence interval of the exponent
    b_hi: float
    r2: float
    n: int
    outlier: str = ""   # the vessel furthest from the line (largest log residual)
    spread: float = 1.0  # half-width of the prediction band, as a factor: a vessel lies within ×/÷ spread
    covered: int = 0     # vessels inside the prediction band
    ratio: float = 1.0  # its value divided by what the fit predicts


def load() -> list[dict]:
    """The annotated vessels with their rig and dimensions."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT v.name, v.rig, v.loa_m, v.sail_area_m2, v.displacement_t
        FROM vessel v
        WHERE EXISTS (SELECT 1 FROM vessel_annotation a WHERE a.vessel_id = v.vessel_id AND a.is_current = 1)
    """).fetchall()
    con.close()
    return [dict(r) for r in rows]


def family(rig: str | None) -> tuple[str, str, str]:
    """(name, fill, edge) of the rig's family in the rig tree."""
    if rig in (None, "Other", "Unsure"):
        return OTHER
    for name, fill, edge, members in FAMILIES:
        if members is None or rig in members:
            return name, fill, edge
    raise AssertionError(rig)


def power_fit(x: np.ndarray, y: np.ndarray) -> tuple[Fit, np.ndarray, np.ndarray, tuple, tuple]:
    """The fit, the fitted line on a grid of x, and two bootstrap bands on that grid:
    the confidence band of the line and the prediction band for a single vessel.

    The band and the exponent's interval come from a case bootstrap: the vessels are resampled
    with replacement N_BOOT times, the line is refitted on each resample, and the band is the
    central LEVEL share of the refitted lines at every x (percentile method). Resampling whole
    vessels makes no assumption about the residuals, so a few far-off vessels widen the band
    instead of being averaged away.

    The prediction band adds the scatter of individual vessels: each refitted line gets one
    residual drawn from that resample's own residuals (inflated by sqrt(n / (n - 2)) for the two
    fitted parameters), and the band is the central LEVEL share of those predicted values. This
    is the range a missing value estimated from the fit can be expected to fall in."""
    lx, ly = np.log(x), np.log(y)
    n = len(lx)
    res = stats.linregress(lx, ly)
    grid = np.linspace(lx.min(), lx.max(), 100)
    mid = res.intercept + res.slope * grid

    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    bx, by = lx[idx], ly[idx]
    bxm, bym = bx.mean(axis=1, keepdims=True), by.mean(axis=1, keepdims=True)
    slopes = ((bx - bxm) * (by - bym)).sum(axis=1) / ((bx - bxm) ** 2).sum(axis=1)
    intercepts = bym[:, 0] - slopes * bxm[:, 0]
    lines = intercepts[:, None] + slopes[:, None] * grid[None, :]
    tail = 100 * (1 - LEVEL) / 2
    lo, hi = np.percentile(lines, [tail, 100 - tail], axis=0)
    b_lo, b_hi = np.percentile(slopes, [tail, 100 - tail])

    resid = by - (intercepts[:, None] + slopes[:, None] * bx)  # each resample's own residuals
    pick = resid[np.arange(N_BOOT), rng.integers(0, n, size=N_BOOT)] * np.sqrt(n / (n - 2))
    pred = lines + pick[:, None]
    p_lo, p_hi = np.percentile(pred, [tail, 100 - tail], axis=0)

    fit = Fit(np.exp(res.intercept), res.slope, b_lo, b_hi, res.rvalue ** 2, n)
    fit.spread = float(np.exp(np.median((p_hi - p_lo) / 2)))
    at = np.interp(lx, grid, p_lo), np.interp(lx, grid, p_hi)
    fit.covered = int(((ly >= at[0]) & (ly <= at[1])).sum())
    return fit, np.exp(grid), np.exp(mid), (np.exp(lo), np.exp(hi)), (np.exp(p_lo), np.exp(p_hi))


def plain_log(axis, subs: tuple = (1, 2, 5)) -> None:
    """Log scale labelled 20, 50, 100 instead of 2×10¹."""
    axis.set_major_locator(LogLocator(subs=subs))
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axis.set_minor_formatter(NullFormatter())


def panel(ax, vessels: list[dict], xcol: str, ycol: str, xlabel: str, ylabel: str,
          guide_power: float, title: str, also: dict[str, tuple[float, float]] | None = None) -> Fit:
    """One log-log scatter with its power-law fit, reference slope and labelled outlier."""
    pts = [v for v in vessels if v[xcol] and v[ycol]]  # both present and positive
    x = np.array([v[xcol] for v in pts], float)
    y = np.array([v[ycol] for v in pts], float)
    fit, gx, mid, _, (p_lo, p_hi) = power_fit(x, y)  # the line's confidence band is not drawn
    resid = np.log(y) - np.log(fit.a * x ** fit.b)
    i_out = int(np.argmax(np.abs(resid)))
    fit.outlier, fit.ratio = pts[i_out]["name"], float(np.exp(resid[i_out]))

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)

    ratio = np.median(y / x ** guide_power)  # the reference slope goes through the median vessel
    ax.plot(gx, ratio * gx ** guide_power, ls="--", lw=0.8, color=GUIDE, label="reference slope", zorder=2)
    ax.fill_between(gx, p_lo, p_hi, color=INK, alpha=0.1, lw=0,
                    label=f"{LEVEL:.0%} prediction band", zorder=1)
    ax.plot(gx, mid, color=INK, lw=1.2, label="power-law fit", zorder=2)

    groups = [(name, fill, edge) for name, fill, edge, _ in FAMILIES] + [OTHER]
    for name, fill, edge in groups:
        idx = [i for i, v in enumerate(pts) if family(v["rig"])[0] == name]
        if idx:
            ax.scatter(x[idx], y[idx], s=16, color=fill, edgecolor=edge, linewidth=0.7, label=name, zorder=3)

    # name the outlier in the empty corner on its side of the line (top left if it lies above
    # the line, bottom right if below), with a thin leader to the ringed point, so the label
    # never sits on the data
    above = resid[i_out] > 0
    corner, ha, va = ((0.03, 0.97), "left", "top") if above else ((0.97, 0.03), "right", "bottom")
    ax.scatter(x[i_out], y[i_out], s=55, facecolor="none", edgecolor=INK, linewidth=0.7, zorder=4)
    ax.annotate(f"{fit.outlier}\n{fit.ratio:.1f}× the fit", (x[i_out], y[i_out]),
                xytext=corner, textcoords="axes fraction", ha=ha, va=va, fontsize=7, color=INK,
                linespacing=1.1,
                bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"),
                arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5, shrinkA=1, shrinkB=4), zorder=5)
    # further vessels worth naming, each with its label at a given (x, y) in axes fraction
    for name, corner in (also or {}).items():
        j = next(i for i, v in enumerate(pts) if v["name"] == name)
        ax.scatter(x[j], y[j], s=55, facecolor="none", edgecolor=INK, linewidth=0.7, zorder=4)
        ax.annotate(f"{name}\n{np.exp(resid[j]):.1f}× the fit", (x[j], y[j]),
                    xytext=corner, textcoords="axes fraction", ha="left", va="top", fontsize=7,
                    color=INK, linespacing=1.1,
                    bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"),
                    arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5, shrinkA=1, shrinkB=4), zorder=5)
    ax.set_ylim(y.min() / 1.4, y.max() * 2.2)

    # a range of more than two decades gets ticks at 1 and 5 only, so the labels do not collide
    wide = np.log10(x.max() / x.min()) > 2
    plain_log(ax.xaxis, (1, 5) if wide else (1, 2, 5))
    plain_log(ax.yaxis)
    ax.set_xlabel(xlabel, color=INK_2)
    ax.set_ylabel(ylabel, color=INK_2, labelpad=2)
    ax.set_title(f"{title}   n = {fit.n}, exponent {fit.b:.2f}", loc="left", fontsize=8, color=INK)
    ax.tick_params(colors=INK_2, length=2, labelsize=7)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GUIDE)
        ax.spines[side].set_linewidth(0.6)
    print(f"  {title}: n = {fit.n}, exponent {fit.b:.2f} [{fit.b_lo:.2f}, {fit.b_hi:.2f}], "
          f"R² = {fit.r2:.2f}, ×/÷ {fit.spread:.2f}, {fit.covered}/{fit.n} inside, outlier {fit.outlier} ({fit.ratio:.2f}× fit)")
    return fit


def typst_dict(fit: Fit) -> str:
    # decimals as strings, so Typst prints 2.70 and 1.00 rather than 2.7 and 1
    return (f"(a: {fit.a:.4g}, b: \"{fit.b:.2f}\", b-lo: \"{fit.b_lo:.2f}\", b-hi: \"{fit.b_hi:.2f}\", "
            f"r2: \"{fit.r2:.2f}\", n: {fit.n}, spread: \"{fit.spread:.1f}\", covered: {fit.covered}, outlier: \"{fit.outlier}\", ratio: {fit.ratio:.1f})")


def main() -> None:
    # Typst draws the text in this font; matplotlib only needs it for sizing, so a fallback is fine
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    # a fixed hashsalt and no date keep the SVG byte-identical when the plot has not changed
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT, "font.size": 8})

    vessels = load()
    OUT.mkdir(parents=True, exist_ok=True)
    # one column of the report (about 3.3 in), the two plots stacked
    fig, axes = plt.subplots(2, 1, figsize=(3.3, 5.6), layout="constrained", sharex=True)
    fits = {
        "sail-area": panel(axes[0], vessels, "loa_m", "sail_area_m2", "LOA (m)", "sail area (m²)",
                           2, "(a)", also={"Europa": (0.52, 0.97)}),
        "displacement": panel(axes[1], vessels, "loa_m", "displacement_t", "LOA (m)", "displacement (t)",
                              3, "(b)"),
    }
    # equal grid spacing: the LOA axis is shared, and every panel spans as many decades on y as
    # the widest one (widened evenly around its own data), so with equal heights a factor of
    # ten takes the same length on both plots
    span = max(np.log10(ax.get_ylim()[1] / ax.get_ylim()[0]) for ax in axes)
    for ax in axes:
        lo, hi = ax.get_ylim()
        pad = 10 ** ((span - np.log10(hi / lo)) / 2)
        ax.set_ylim(lo / pad, hi * pad)
    axes[0].tick_params(labelbottom=True)
    # one legend for both: the first panel has every rig family that occurs anywhere
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=3, frameon=False, fontsize=7,
               handlelength=1.6, columnspacing=1.4, labelcolor=INK)
    path = OUT / "scaling_fits.svg"
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")

    lines = ["// Generated by 07_report/scripts/scaling_fits.py. Do not edit by hand.",
             "// Each fit is y = a * x^b; b-lo and b-hi are the 95 % confidence interval of b.", ""]
    lines += [f"#let fit-{name} = {typst_dict(fit)}" for name, fit in fits.items()]
    (OUT / "scaling_fits.typ").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {(OUT / 'scaling_fits.typ').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
