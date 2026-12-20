"""Evaluate the TCF: concordance, calibration slope and breakdowns (TCF evaluation section).

Uses the report's TCF (one per ship and event, see tcf_method.py and the Methods section) through
11_tcf_eval/tcf_lib.py, load_legs(method="report"), which reproduces tcf_method.py exactly. The
exploratory versions of these analyses are the notebooks in 11_tcf_eval/.

Main specification: the concordance of TCF vs elapsed and vs corrected time per leg, with finishes
stopped at a time limit kept as right-censored. Robustness variants, the log-log calibration slope,
a recalibration counterfactual, and breakdowns by class, era, rig and conditions.

Weather from 10_race_weather/point_weather.csv, leg lengths are the course distances
(course_nm) in __data_store/__race_courses/leg_geometry.csv (Data section, leg distances).

Writes 07_report/generated/tcf_eval_scatter.svg, tcf_eval_robustness.svg, tcf_eval_slopes.svg,
tcf_eval_groups.svg, tcf_eval_rig.svg and tcf_eval.typ.

    uv run python 07_report/scripts/tcf_eval.py
"""

from __future__ import annotations

import logging
import re
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "11_tcf_eval"))
import tcf_lib as T  # noqa: E402

OUT = ROOT / "07_report" / "generated"
IDEAL = "#2e8b57"  # the sweet-spot region in the concordance scatter
OTHER_C = "#9cc3ee"  # the alternative slope fits in the slope figure
UNDER_LEG = 32  # Harlingen to Fredrikstad 2014, labelled in the concordance scatter
WEATHER = ROOT / "10_race_weather" / "point_weather.csv"
GEOMETRY = ROOT / "__data_store" / "__race_courses" / "leg_geometry.csv"

INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"
SERIES, SERIES_2 = "#2a78d6", "#0b4f9c"

RIG_FAMILY = {
    "Full-rigged ship": "square", "Barque": "square", "Brig": "square",
    "Brigantine": "square", "Barquentine": "square",
    "Gaff schooner": "gaff", "Gaff sloop/cutter": "gaff", "Topsail schooner": "gaff",
    "Bermuda sloop": "bermuda", "Bermuda/staysail schooner": "bermuda",
    "Ketch": "bermuda", "Yawl": "bermuda",
}
ERAS = ([2000, 2009, 2014, 2019, 2026], ["2004–09", "2010–14", "2015–19", "2022–25"])
MIN_RACE = 8  # finishers for a per-leg slope


def style(ax) -> None:
    ax.tick_params(colors=INK_2, length=2, labelsize=6.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.6)


def save(fig, name: str) -> None:
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    plt.close(fig)


def f2(x) -> str:
    """Two decimals as a Typst string (keeps trailing zeros, typographic minus)."""
    v = round(float(x), 2) + 0.0  # + 0.0 turns -0.0 into 0.0
    return '"' + f"{v:.2f}".replace("-", "\u2212") + '"'



def pct(x) -> str:
    return f"{100 * x:.0f}"


# ------------------------------------------------------------------ analysis
def concordance(legs):
    """Main spec (B) and robustness variants of the pooled C."""
    cens = dict(censored_corrected=True)
    variants = {
        "A": ("clean finishes only", legs, {}),
        "B": ("time limits censored", legs, cens),
        "C": ("retirements censored", legs, dict(cens, retired_as_censored=True)),
        "D": ("text-layer rows only", legs[legs.extraction == "pdfplumber"], cens),
        "E": ("within-class pairs", legs, dict(cens, pairs="within")),
        "F": ("between-class pairs", legs, dict(cens, pairs="between")),
    }
    res, tables = {}, {}
    for key, (label, data, kw) in variants.items():
        pr = T.per_race_c(data, **kw)
        tables[key] = pr
        res[key] = dict(label=label)
        for which in ("elapsed", "corrected"):
            lo, hi = T.bootstrap_pooled(pr, which)
            res[key][which] = (T.pooled(pr, which), lo, hi, int(pr[f"pairs_{which}"].sum()))
    pr = tables["B"]
    loo = [T.pooled(pr[pr.event != ev], "corrected") for ev in pr.event.unique()]
    return res, tables, (min(loo), max(loo))


def per_leg_slopes(clean):
    rows = []
    for rid, d in clean.groupby("race_id"):
        if len(d) < MIN_RACE or d.tcf.nunique() < 3:
            continue
        b = T.fe_ols(d.assign(one=1), "ly", ["lx"], "one").loc["lx", "coef"]
        rows.append(dict(race_id=rid, year=d.year.iloc[0], n=len(d), b=b))
    return pd.DataFrame(rows)


def recalibration(clean):
    """Rescale the TCF to TCF^-b (b fitted with the leg's event left out), keep everything else
    in the corrected time (penalties included), and count changed results."""
    loeo = {ev: T.fe_ols(clean[clean.event_slug != ev], "ly", ["lx"], "race_id").loc["lx", "coef"]
            for ev in clean.event_slug.unique()}
    c = clean.assign(b=clean.event_slug.map(loeo))
    c["corrected_recal"] = c.corrected_s * c.tcf ** (-c.b - 1)

    def compare(groups):
        out = []
        for _, g in groups:
            if len(g) < 3:
                continue
            old = g.sort_values("corrected_s").vessel_id.tolist()
            new = g.sort_values("corrected_recal").vessel_id.tolist()
            out.append(dict(winner=old[0] != new[0], podium=set(old[:3]) != set(new[:3]),
                            tau=stats.kendalltau(g.corrected_s, g.corrected_recal).statistic))
        return pd.DataFrame(out)

    def pooled_c(col):
        conc = comp = 0.0
        for _, g in c.groupby("race_id"):
            a, b = T.harrell_c(g[col], np.ones(len(g)), g.tcf)
            conc, comp = conc + a, comp + b
        return conc / comp

    return (compare(c.dropna(subset=["class_"]).groupby(["race_id", "class_"])),
            compare(c.groupby("race_id")), min(loeo.values()), max(loeo.values()),
            pooled_c("corrected_s"), pooled_c("corrected_recal"))


def group_slopes(clean):
    out = {}
    clean = clean.assign(era=pd.cut(clean.year, ERAS[0], labels=ERAS[1]))
    for col, groups in (("class_", ["A", "B", "C", "D"]), ("era", ERAS[1])):
        for g in groups:
            d = clean[clean[col] == g]
            r = T.fe_ols(d, "ly", ["lx"], ["race_id", "class_"]).loc["lx"]
            out[g] = (r.coef, r.ci_low, r.ci_high, len(d))
    return out


def rig_models(clean, con):
    vessel = pd.read_sql("SELECT vessel_id, rig, loa_m FROM vessel", con)
    m = clean.merge(vessel, on="vessel_id", how="left")
    m["family"] = m.rig.map(RIG_FAMILY)
    share = m.family.notna().mean()
    m = m.dropna(subset=["family", "loa_m"]).copy()
    m["square"] = (m.family == "square").astype(float)
    m["gaff"] = (m.family == "gaff").astype(float)
    m["log_loa"] = np.log(m.loa_m)
    m1 = T.fe_ols(m, "lc", ["square", "gaff", "log_loa"], "race_id")
    m2 = T.fe_ols(m, "lc", ["square", "gaff", "log_loa", "lx"], "race_id")
    return m1, m2, len(m), share


def conditions(clean):
    w = pd.read_csv(WEATHER)
    wx = w.groupby("race_id").agg(wind=("wind_kn", "mean"), wave=("wave_hs_m", "mean"))
    dist = pd.read_csv(GEOMETRY).set_index("race_id")[["course_nm"]]
    cw = clean.join(wx, on="race_id").join(dist, on="race_id")
    cw["dist"] = np.log(cw.course_nm)
    out = {}
    for cond in ("wind", "wave", "dist"):
        d = cw.dropna(subset=[cond]).copy()
        lvl = d.drop_duplicates("race_id")[cond]
        d["lx_z"] = d.lx * (d[cond] - lvl.mean()) / lvl.std()
        r = T.fe_ols(d, "ly", ["lx", "lx_z"], "race_id").loc["lx_z"]
        out[cond] = (r.coef, r.ci_low, r.ci_high, lvl.std(), d.race_id.nunique())
    return out


# -------------------------------------------------------------------- figures
def fig_scatter(pr, cx, cy, race_names):
    d = pr.dropna(subset=["C_elapsed", "C_corrected"])
    # label a leg with a near-perfect speed ranking that tilts towards the high-TCF ships
    top = d[d.race_id == UNDER_LEG].iloc[0]
    ports = pd.read_csv(GEOMETRY).set_index("race_id").loc[top.race_id]  # some results name no ports
    route = f"{ports.start_port}–{ports.finish_port}"
    ax_label = f"{route} {top.year}\n({top.C_elapsed:.2f}, {top.C_corrected:.2f})"
    fig, ax = plt.subplots(figsize=(3.3, 2.6))
    ax.axhline(0.5, color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.axvline(0.5, color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.scatter(d.C_elapsed, d.C_corrected, s=4 + d.pairs_elapsed / 40, color=SERIES, alpha=0.55,
               edgecolor="white", linewidth=0.5, zorder=2)
    ax.scatter([cx], [cy], marker="X", s=40, color=INK, edgecolor="white", linewidth=0.5, zorder=3)
    ax.annotate(f"all legs ({cx:.2f}, {cy:.2f})", (cx, cy), xytext=(0.22, 0.31), textcoords="data",
                ha="left", va="center", fontsize=6, color=INK, zorder=4,
                arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5, shrinkA=1, shrinkB=4))
    # the sweet spot of a rule of rating: it ranks the ships by speed (high C on elapsed time)
    # and leaves no order after the correction (C on corrected time near 0.5); bounds illustrative
    ax.add_patch(plt.Rectangle((0.8, 0.45), 0.22, 0.10, facecolor=IDEAL, alpha=0.22,
                               edgecolor=IDEAL, linewidth=0.6, zorder=1))
    ax.annotate("ideal TCF", (1.01, 0.45), xytext=(0, -2), textcoords="offset points", ha="right",
                va="top", fontsize=6, color=IDEAL, fontweight="bold")
    ax.annotate(ax_label, (top.C_elapsed, top.C_corrected), xytext=(-8, 20),
                textcoords="offset points", ha="center", va="bottom", fontsize=6, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5, shrinkA=1, shrinkB=4))
    ax.annotate("chance", (0.5, 1.0), xytext=(2, 0), textcoords="offset points", ha="left",
                va="top", fontsize=6, color=INK_2)
    # what the regions above and below the fair line mean
    note = dict(fontsize=5.5, color=INK_2, ha="left", linespacing=1.15)
    ax.annotate("↑ high-TCF ships favoured\n   (under-correction)", (0.02, 0.5), xytext=(0, 4),
                textcoords="offset points", va="bottom", **note)
    ax.annotate("↓ low-TCF ships favoured\n   (over-correction)", (0.02, 0.5), xytext=(0, -4),
                textcoords="offset points", va="top", **note)
    for n in (100, 1000, 2500):
        ax.scatter([], [], s=4 + n / 40, color=SERIES, alpha=0.55, label=f"{n}")
    ax.legend(title="ship pairs in the leg", title_fontsize=6, loc="upper left", frameon=False,
              fontsize=6, labelspacing=0.9, handletextpad=0.3, borderaxespad=0.2)
    ax.set(xlim=(0, 1.02), ylim=(-0.02, 1.02))
    ax.set_xlabel("C(elapsed), speed ranking  (1 = perfect)", color=INK_2,
                  fontsize=7)
    ax.set_ylabel("C(corrected), fairness  (0.5 = fair)", color=INK_2,
                  fontsize=7)
    ax.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_scatter.svg")


def fig_robustness(res):
    # variants shown, named in the figure; B is the main specification
    # (D, text-layer rows only, is computed but not shown)
    keys = ["A", "B", "C", "E", "F"]
    names = {"A": "stopped finishes dropped", "B": "main method",
             "C": "retirements censored", "E": "within-class pairs",
             "F": "between-class pairs"}
    fig, ax = plt.subplots(figsize=(3.3, 1.7))
    y = np.arange(len(keys))[::-1]
    ax.axvline(0.5, color=AXIS, lw=0.6, ls="--", zorder=1)
    for yi, k in zip(y, keys):
        c, lo, hi, _ = res[k]["corrected"]
        color = INK if k == "B" else SERIES
        ax.plot([lo, hi], [yi, yi], color=color, lw=1.2, zorder=2)
        ax.scatter([c], [yi], s=14, color=color, edgecolor="white", linewidth=0.6, zorder=3)
        ax.annotate(f"{c:.2f}", (hi, yi), xytext=(3, 0), textcoords="offset points",
                    va="center", fontsize=6, color=INK)
    ax.set_yticks(y, [names[k] for k in keys])
    for t, k in zip(ax.get_yticklabels(), keys):
        if k == "B":
            t.set_fontweight("bold")
    ax.set_xlim(0.15, 0.6)
    ax.set_xlabel("pooled C(corrected)  (fair = 0.5)", color=INK_2, fontsize=7)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_robustness.svg")


def fig_slopes(per, b):
    fig, ax = plt.subplots(figsize=(3.3, 1.9))
    ax.axhline(-1, color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.axhline(0, color=AXIS, lw=0.5, zorder=1)
    ax.axhline(b, color=INK, lw=0.8, zorder=1)
    jitter = np.random.default_rng(0).uniform(-0.25, 0.25, len(per))
    ax.scatter(per.year + jitter, per.b, s=2 + per.n * 0.6, color=SERIES, alpha=0.55,
               edgecolor="white", linewidth=0.5, zorder=2)
    x0 = per.year.min() - 0.6
    ax.annotate("exact correction", (x0, -1), xytext=(0, 2), textcoords="offset points",
                va="bottom", fontsize=6, color=INK_2)
    ax.annotate(f"pooled {b:.2f}", (x0, b), xytext=(0, 2), textcoords="offset points",
                va="bottom", fontsize=6, color=INK)
    ax.set_xlabel("year", color=INK_2, fontsize=7)
    ax.set_ylabel("slope \U0001D44F per leg", color=INK_2, fontsize=7)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_slopes.svg")


UNDER = -1.5  # illustrative under-correction slope
OVER_C, UNDER_C, DOTS = "#2a78d6", "#eb6834", "#c9c8c3"


def robust_slopes() -> list[float]:
    """The robust slopes tcf_eval_extra.py wrote (LAD, trimmed, without the widest-spread legs,
    median of the per-leg slopes), or none if it has not run yet."""
    path = OUT / "tcf_eval_extra.typ"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8").replace("\u2212", "-")
    return [float(v) for k in ("b-lad", "b-trim", "b-spread", "b-median")
            for v in re.findall(rf'\b{k}: "([-\d.]+)"', text)]


def fig_slope_explainer(clean, b, others):
    """What the slope means. Within-leg log elapsed against within-leg log TCF, with lines for
    exact correction (-1), the fitted slope (over-correction), the other fits the text reports
    (thin) and an illustrative under-correction."""
    x = clean.lx - clean.groupby("race_id").lx.transform("mean")
    y = clean.ly - clean.groupby("race_id").ly.transform("mean")
    m = "\u2212"  # typographic minus; mathtext maps "-" to the wrong glyph in this font
    lines = (
        (-1.0, INK, "--", f"exact correction, b = {m}1"),
        (b, OVER_C, "-", f"estimated slope (least squares), b = {m}{abs(b):.2f}"),
        (UNDER, UNDER_C, "-", f"under-correction (illustrative), b = {m}{abs(UNDER):.1f}"),
    )
    xs = np.array([-0.55, 0.55])
    fig, ax = plt.subplots(figsize=(3.3, 2.6))
    ax.scatter(x, y, s=2.5, color=DOTS, alpha=0.6, lw=0, zorder=1, rasterized=True)
    ax.axhline(0, color=AXIS, lw=0.5, zorder=1)
    lo, hi = min(others), max(others)
    for k, (slope, color, ls, label) in enumerate(lines):
        ax.plot(xs, slope * xs, color=color, lw=1.3, ls=ls, zorder=3, label=label)
        if k == 1:  # the other fits of the text, thin, listed right after ours in the legend
            for i, other in enumerate(others):
                ax.plot(xs, other * xs, color=OTHER_C, lw=0.7, zorder=2,
                        label=f"alternative estimators, b = {m}{abs(hi):.2f} to {m}{abs(lo):.2f}" if i == 0 else None)
    ax.set_xlim(-0.6, 0.6)
    ax.set_ylim(-1.0, 1.0)
    ax.set_xlabel("log TCF, relative to the leg average", color=INK_2, fontsize=7)
    ax.set_ylabel("log elapsed time, rel. to leg", color=INK_2, fontsize=7)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    ax.legend(loc="lower left", frameon=False, fontsize=6, handlelength=2.2,
              borderaxespad=0.2, labelcolor=INK)
    save(fig, "tcf_eval_slope_explainer.svg")


def fig_groups(gs, b_rc):
    labels = ["Class A", "Class B", "Class C", "Class D", *ERAS[1]]
    keys = ["A", "B", "C", "D", *ERAS[1]]
    fig, ax = plt.subplots(figsize=(3.3, 2.0))
    y = np.r_[np.arange(4)[::-1] + 5, np.arange(4)[::-1]]
    ax.axvline(-1, color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.axvline(b_rc, color=INK, lw=0.8, zorder=1)
    for yi, k in zip(y, keys):
        c, lo, hi, n = gs[k]
        ax.plot([lo, hi], [yi, yi], color=SERIES, lw=1.2, zorder=2)
        ax.scatter([c], [yi], s=14, color=SERIES, edgecolor="white", linewidth=0.6, zorder=3)
        ax.annotate(f"{c:.2f}", (lo, yi), xytext=(-3, 0), textcoords="offset points",
                    ha="right", va="center", fontsize=6, color=INK)
    ax.set_yticks(y, labels)
    ax.axhline(4, color=GRID, lw=0.6)
    ax.set_xlim(-1.35, 0)
    ax.annotate("exact", (-1, 8.6), ha="center", va="bottom", fontsize=6, color=INK_2,
                annotation_clip=False)
    ax.annotate("pooled", (b_rc, 8.6), ha="center", va="bottom", fontsize=6, color=INK,
                annotation_clip=False)
    ax.set_xlabel("slope \U0001D44F within leg and class", color=INK_2, fontsize=7)  # math italic b: plain text keeps the figure font, mathtext would not
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_groups.svg")


def fig_rig(m1, m2):
    terms = ["square", "gaff", "log_loa"]
    labels = ["square-rigged", "gaff / topsail", "log LOA"]
    fig, ax = plt.subplots(figsize=(3.3, 1.5))
    y = np.arange(3)[::-1]
    ax.axvline(0, color=AXIS, lw=0.6, zorder=1)
    for off, mod, color, name in ((0.13, m1, SERIES, "without TCF"),
                                  (-0.13, m2, INK, "with log TCF")):
        r = mod.loc[terms]
        ax.plot(np.c_[r.ci_low, r.ci_high].T, np.c_[y + off, y + off].T, color=color, lw=1.2,
                zorder=2)
        ax.scatter(r.coef, y + off, s=14, color=color, edgecolor="white", linewidth=0.6, zorder=3,
                   label=name)
    ax.set_yticks(y, labels)
    ax.set_xlabel("effect on log corrected time (< 0 = favoured)", color=INK_2, fontsize=7)
    ax.legend(loc="lower left", frameon=False, fontsize=6, handletextpad=0.2, borderaxespad=0.1)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_rig.svg")


# ----------------------------------------------------------------------- main
def main() -> None:
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    legs = T.load_legs(method="report")
    clean = legs[legs.clean & legs.tcf.notna()].copy()
    clean["class_"] = clean["class"]
    clean["ly"], clean["lx"] = np.log(clean.elapsed_s), np.log(clean.tcf)
    clean["lc"] = np.log(clean.corrected_s)

    res, tables, loo = concordance(legs)
    pr = tables["B"]
    b_r = T.fe_ols(clean, "ly", ["lx"], "race_id").loc["lx"]
    b_rc = T.fe_ols(clean, "ly", ["lx"], ["race_id", "class_"]).loc["lx"]
    tob = legs[(legs.clean | (legs.censored & legs.elapsed_s.notna())) & legs.tcf.notna()]
    b_t, _, n_t, n_t_cens = T.tobit_slope(tob)
    per = per_leg_slopes(clean)
    by_class, by_fleet, loeo_lo, loeo_hi, c_official, c_recal = recalibration(clean)
    gs = group_slopes(clean)
    m1, m2, n_rig, rig_share = rig_models(clean, con)
    cond = conditions(clean)
    con.close()

    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT,
                         "font.size": 8, "mathtext.fontset": "cm"})
    OUT.mkdir(parents=True, exist_ok=True)
    race_names = legs.drop_duplicates("race_id").set_index("race_id").race_name
    fig_scatter(pr, res["B"]["elapsed"][0], res["B"]["corrected"][0], race_names)
    fig_robustness(res)
    fig_slopes(per, b_r.coef)
    fig_slope_explainer(clean, b_r.coef, [b_rc.coef, b_t, *robust_slopes()])
    fig_groups(gs, b_rc.coef)
    fig_rig(m1, m2)

    d = pr.dropna(subset=["C_corrected"])
    early, late = per[per.year < 2020].b, per[per.year >= 2020].b
    s = {
        # data
        "n-clean": int(len(clean)),
        "n-censored": int((legs.censored & legs.tcf.notna() & legs.elapsed_s.notna()).sum()),
        "n-retired": int(legs.status.isin(["retired", "dnf"]).sum()),
        "n-legs": int(pr.race_id.nunique()),
        "n-legs-c": int(len(d)),
        "n-events": int(pr.event.nunique()),
        "n-pairs-elapsed": res["B"]["elapsed"][3],
        "n-pairs-corrected": res["B"]["corrected"][3],
        # concordance, main spec and variants
        "c-elapsed": f2(res["B"]["elapsed"][0]),
        "c-elapsed-lo": f2(res["B"]["elapsed"][1]), "c-elapsed-hi": f2(res["B"]["elapsed"][2]),
        "c-corrected": f2(res["B"]["corrected"][0]),
        "c-corrected-lo": f2(res["B"]["corrected"][1]),
        "c-corrected-hi": f2(res["B"]["corrected"][2]),
        "n-legs-below": int((d.C_corrected < 0.5).sum()),
        "pct-pairs-below": pct(d.loc[d.C_corrected < 0.5, "pairs_corrected"].sum()
                               / d.pairs_corrected.sum()),
        **{f"c-{k.lower()}": f2(res[k]["corrected"][0]) for k in "ACDEF"},
        **{f"c-{k.lower()}-lo": f2(res[k]["corrected"][1]) for k in "ACDEF"},
        **{f"c-{k.lower()}-hi": f2(res[k]["corrected"][2]) for k in "ACDEF"},
        "c-e-elapsed": f2(res["E"]["elapsed"][0]),
        "n-events-d": int(tables["D"].loc[tables["D"].pairs_corrected > 0, "event"].nunique()),
        "loo-lo": f2(loo[0]), "loo-hi": f2(loo[1]),
        # calibration
        "b": f2(b_r.coef), "b-lo": f2(b_r.ci_low), "b-hi": f2(b_r.ci_high),
        "b-class": f2(b_rc.coef), "b-class-lo": f2(b_rc.ci_low), "b-class-hi": f2(b_rc.ci_high),
        "b-tobit": f2(b_t), "n-tobit": n_t, "n-tobit-censored": n_t_cens,
        "speedup": f'"{100 * (1 - 1.1 ** b_r.coef):.1f}"',
        # rating a correct slope implies: TCF^(-b); e.g. a ship now rated 0.80 against 1.00
        "b-neg": f2(-b_r.coef), "tcf80-recal": f2(0.8 ** -b_r.coef),
        "n-legs-slope": int(len(per)), "n-legs-over": int((per.b > -1).sum()),
        "b-median": f2(per.b.median()),
        "b-median-early": f2(early.median()), "b-median-late": f2(late.median()),
        "n-legs-late": int(len(late)),
        # recalibration
        "loeo-lo": f2(loeo_lo), "loeo-hi": f2(loeo_hi),
        "c-official": f2(c_official), "c-recal": f2(c_recal),
        "n-class-groups": int(len(by_class)),
        "n-class-winner": int(by_class.winner.sum()), "pct-class-winner": pct(by_class.winner.mean()),
        "pct-class-podium": pct(by_class.podium.mean()),
        "n-fleet": int(len(by_fleet)),
        "n-fleet-winner": int(by_fleet.winner.sum()), "pct-fleet-winner": pct(by_fleet.winner.mean()),
        "tau-class": f2(by_class.tau.median()),
        # breakdowns
        **{f"b-{k}": f2(v[0]) for k, v in gs.items() if k in "ABCD"},
        **{f"b-{k}-lo": f2(v[1]) for k, v in gs.items() if k in "ABCD"},
        **{f"b-{k}-hi": f2(v[2]) for k, v in gs.items() if k in "ABCD"},
        **{f"b-era{i}": f2(gs[e][0]) for i, e in enumerate(ERAS[1], 1)},
        **{f"b-era{i}-lo": f2(gs[e][1]) for i, e in enumerate(ERAS[1], 1)},
        **{f"b-era{i}-hi": f2(gs[e][2]) for i, e in enumerate(ERAS[1], 1)},
        "n-rig": n_rig, "pct-rig": pct(rig_share),
        "rig-square": pct(-m1.loc["square", "coef"]), "rig-gaff": pct(-m1.loc["gaff", "coef"]),
        "rig-square-tcf": pct(-m2.loc["square", "coef"]),
        "rig-square-tcf-lo": pct(-m2.loc["square", "ci_high"]),
        "rig-square-tcf-hi": pct(-m2.loc["square", "ci_low"]),
        "rig-gaff-tcf": f2(m2.loc["gaff", "coef"]),
        "rig-gaff-tcf-lo": f2(m2.loc["gaff", "ci_low"]), "rig-gaff-tcf-hi": f2(m2.loc["gaff", "ci_high"]),
        "rig-loa": f2(m1.loc["log_loa", "coef"]),
        "rig-lx": f2(m2.loc["lx", "coef"]),
        **{f"cond-{k}": f2(v[0]) for k, v in cond.items()},
        **{f"cond-{k}-lo": f2(v[1]) for k, v in cond.items()},
        **{f"cond-{k}-hi": f2(v[2]) for k, v in cond.items()},
        "cond-wind-sd": f'"{cond["wind"][3]:.1f}"', "cond-n-legs": cond["wind"][4],
    }
    lines = [f"  {k}: {v},\n" for k, v in s.items()]
    (OUT / "tcf_eval.typ").write_text(
        "// Generated by 07_report/scripts/tcf_eval.py. Do not edit by hand.\n\n"
        "#let tcf-eval = (\n" + "".join(lines) + ")\n", encoding="utf-8")
    print("wrote generated/tcf_eval*.svg and tcf_eval.typ:")
    for k, v in s.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
