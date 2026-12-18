"""Three further checks of the TCF, drawn from how other handicap systems are evaluated.

1. Ship effects (cf. Nordenstrøm 2002, the World Sailing handicap statistics): for every ship, how
   much better or worse it does than the TCF predicts, pooled over its events, with a random-effects
   shrinkage so ships with few results are pulled towards zero. Two versions: on corrected time as
   published (``raw``) and on elapsed time against the fitted calibration slope (``net``), i.e. what
   is left once the scale of the TCF is fixed.
2. Prize share (cf. age-grading and golf handicap studies): does each class and rig family win legs
   and podiums in proportion to its share of the entries? Null band from the hypergeometric
   distribution of a random order within each leg.
3. Robust slopes (cf. the RYA's switch to medians, Nordenstrøm's outlier removal): the calibration
   slope by least absolute deviations, with outlying finishes trimmed, and without the legs with
   the widest spread.

Writes 07_report/generated/tcf_eval_ships.svg, tcf_eval_prizes.svg, tcf_eval_slope_robust.svg and
tcf_eval_extra.typ.

    uv run python 07_report/scripts/tcf_eval_extra.py
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "11_tcf_eval"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tcf_lib as T  # noqa: E402
from tcf_eval import (  # noqa: E402
    AXIS, FONT, GRID, INK, INK_2, OUT, RIG_FAMILY, SERIES, f2, per_leg_slopes, save, style,
)

RNG = np.random.default_rng(20261218)
N_BOOT = 2000  # as in tcf_eval.py
MIN_LEG = 3          # clean finishes for a leg to enter the ship effects
SHIP_MIN_EVENTS = 3  # ship-events for a ship to be shown and tested
TRIM_K = 3.0         # robust SDs for an outlying finish
SPREAD_Q = 0.9       # legs above this quantile of residual spread are dropped
DUPLICATE_RACES = {56}  # 2023 Lerwick-Arendal sprint ranks the same ships as race 55
CLASS_COLOR = {"A": "#0b4f9c", "B": "#2a78d6", "C": "#eb6834", "D": "#b8860b"}
FAMILY_LABEL = {"square": "square-rigged", "gaff": "gaff / topsail", "bermuda": "Bermudan",
                "unknown": "not annotated"}


def pct1(x) -> str:
    return f'"{100 * x:.1f}"'


def pval(p) -> str:
    """A permutation p-value for the text: "< 0.001" below the resolution of 2,000 draws."""
    return '"< 0.001"' if p < 0.001 else f'"= {p:.3f}"' if p < 0.05 else f'"= {p:.2f}"'


def pct0(x) -> str:
    return f"{100 * x:.0f}"


# ------------------------------------------------------------- 1. ship effects
def ship_effects(clean: pd.DataFrame, b: float):
    """Per-ship advantage on corrected time (raw) and net of the fitted slope (net).

    Unit of replication is the ship-event (its legs share a rating, crew and season), so the
    standard error of a ship's effect comes from the spread of its ship-event means."""
    d = clean[clean.groupby("race_id").race_id.transform("size") >= MIN_LEG].copy()
    # raw: corrected time relative to the leg mean, i.e. exact correction assumed
    d["r_raw"] = d.lc - d.groupby("race_id").lc.transform("mean")
    # net: elapsed time relative to what the leg and the fitted slope predict
    resid = d.ly - b * d.lx
    d["r_net"] = resid - resid.groupby(d.race_id).transform("mean")
    out = {}
    for kind in ("raw", "net"):
        # advantage: positive = faster on corrected time than the fleet = favoured
        se_ = (-d.groupby(["vessel_id", "event_slug"])[f"r_{kind}"].mean()).rename("m").reset_index()
        g = se_.groupby("vessel_id").m
        ships = pd.DataFrame({"d": g.mean(), "E": g.size()})
        multi = ships[ships.E >= 2]
        dev = se_.m - se_.vessel_id.map(ships.d)
        in_multi = se_.vessel_id.isin(multi.index)
        sigma2 = (dev[in_multi] ** 2).sum() / (in_multi.sum() - len(multi))
        ships["se"] = np.sqrt(sigma2 / ships.E)
        shown = ships[ships.E >= SHIP_MIN_EVENTS]
        tau2 = max(0.0, shown.d.var() - (shown.se ** 2).mean())
        w = tau2 / (tau2 + ships.se ** 2)
        ships["shrunk"] = w * ships.d
        ships["post_sd"] = np.sqrt(w * ships.se ** 2)
        # split-half reliability: odd vs even ship-events (in year order) of the same ship
        se_ = se_.merge(d.drop_duplicates("event_slug")[["event_slug", "year"]], on="event_slug")
        se_ = se_.sort_values(["vessel_id", "year"])
        se_["half"] = se_.groupby("vessel_id").cumcount() % 2
        halves = se_.groupby(["vessel_id", "half"]).m.mean().unstack().dropna()
        halves = halves[halves.index.isin(shown.index)]
        r = np.corrcoef(halves[0], halves[1])[0, 1]
        out[kind] = dict(ships=ships, tau=np.sqrt(tau2), sigma=np.sqrt(sigma2), r_half=r,
                         n_half=len(halves), rel=2 * r / (1 + r))
    return out, d


# ------------------------------------------------------------- 2. prize share
def rig_family(con) -> pd.Series:
    vessel = pd.read_sql("SELECT vessel_id, rig FROM vessel", con).set_index("vessel_id").rig
    return vessel.map(RIG_FAMILY)


def prize_share(entries: pd.DataFrame, group: str, pos: str, within: list[str], k: int):
    """Observed and expected top-k places per group, with the 95% band of a random order.

    `entries` are the ranked entries; a ranking unit is `within` (a leg, or a leg and class).
    Ties at the cut-off count fractionally."""
    rows = []
    sims = {}
    for _, u in entries.groupby(within):
        u = u.dropna(subset=[pos])
        n = len(u)
        if n < max(k, 2) + 1:
            continue
        kk = min(k, n)
        # fractional credit for ties at the cut: places <= kk, shared among tied entries
        top = u[pos] <= kk
        credit = top.astype(float)
        if top.sum() > kk:
            credit = credit * kk / top.sum()
        for g, ug in u.groupby(group):
            ng = len(ug)
            rows.append(dict(group=g, obs=credit[ug.index].sum(), exp=kk * ng / n, entries=ng))
            sims.setdefault(g, np.zeros(2000))
            sims[g] += RNG.hypergeometric(ng, n - ng, kk, size=2000)
    t = pd.DataFrame(rows).groupby("group")[["obs", "exp", "entries"]].sum()
    t["ratio"] = t.obs / t.exp
    t["lo"] = [np.percentile(sims[g], 2.5) / t.exp[g] for g in t.index]
    t["hi"] = [np.percentile(sims[g], 97.5) / t.exp[g] for g in t.index]
    # two-sided permutation p-value
    t["p"] = [min(1.0, 2 * min((sims[g] >= t.obs[g]).mean(), (sims[g] <= t.obs[g]).mean()))
              for g in t.index]
    return t


def prizes(legs: pd.DataFrame, fam: pd.Series, clean: pd.DataFrame, b_loeo: pd.Series):
    ranked = legs[(legs.status == "finished") & ~legs.race_id.isin(DUPLICATE_RACES)].copy()
    ranked["family"] = ranked.vessel_id.map(fam).fillna("unknown")
    res = {
        "fleet_class_win": prize_share(ranked.dropna(subset=["class"]), "class", "pos_overall",
                                       ["race_id"], 1),
        "fleet_class_pod": prize_share(ranked.dropna(subset=["class"]), "class", "pos_overall",
                                       ["race_id"], 3),
        "fleet_rig_win": prize_share(ranked, "family", "pos_overall", ["race_id"], 1),
        "fleet_rig_pod": prize_share(ranked, "family", "pos_overall", ["race_id"], 3),
        "class_rig_win": prize_share(ranked.dropna(subset=["class"]), "family", "pos_in_class",
                                     ["race_id", "class"], 1),
        "class_rig_pod": prize_share(ranked.dropna(subset=["class"]), "family", "pos_in_class",
                                     ["race_id", "class"], 3),
    }
    # counterfactual on the clean finishes: official corrected time against the rescaled TCF
    c = clean[~clean.race_id.isin(DUPLICATE_RACES)].dropna(subset=["class_"]).copy()
    c["b"] = c.event_slug.map(b_loeo)
    c["corr_recal"] = c.corrected_s * c.tcf ** (-c.b - 1)
    for col, name in (("corrected_s", "official"), ("corr_recal", "recal")):
        c[f"pos_{name}"] = c.groupby("race_id")[col].rank(method="min")
        res[f"clean_class_pod_{name}"] = prize_share(c.rename(columns={"class_": "cls"}), "cls",
                                                     f"pos_{name}", ["race_id"], 3)
    return res, ranked


# ----------------------------------------------------------- 3. robust slopes
def lad_fe(d: pd.DataFrame, iters: int = 60) -> float:
    """Least-absolute-deviation slope of ly on lx with a leg fixed effect (IRLS)."""
    w = np.ones(len(d))
    keys = d.race_id.to_numpy()
    y, x = d.ly.to_numpy(), d.lx.to_numpy()
    b = 0.0
    for _ in range(iters):
        sw = pd.Series(w).groupby(keys).transform("sum").to_numpy()
        ym = pd.Series(w * y).groupby(keys).transform("sum").to_numpy() / sw
        xm = pd.Series(w * x).groupby(keys).transform("sum").to_numpy() / sw
        yt, xt = y - ym, x - xm
        b_new = (w * xt * yt).sum() / (w * xt * xt).sum()
        r = yt - b_new * xt
        w = 1.0 / np.maximum(np.abs(r), 1e-4)
        if abs(b_new - b) < 1e-7:
            break
        b = b_new
    return b_new


def event_boot(d: pd.DataFrame, fn) -> tuple[float, float]:
    events = d.event_slug.unique()
    by = {e: g for e, g in d.groupby("event_slug")}
    vals = []
    for _ in range(N_BOOT):
        pick = RNG.choice(events, len(events))
        parts = [by[e].assign(race_id=by[e].race_id.astype(str) + f"_{i}")
                 for i, e in enumerate(pick)]
        vals.append(fn(pd.concat(parts, ignore_index=True)))
    return tuple(np.percentile(vals, [2.5, 97.5]))


def trimmed(d: pd.DataFrame, b: float, rounds: int = 2):
    """Drop finishes more than TRIM_K robust SDs from their leg's fit, twice (Nordenstrøm)."""
    keep = d
    for _ in range(rounds):
        r = keep.ly - b * keep.lx
        r = r - r.groupby(keep.race_id).transform("median")
        mad = r.abs().groupby(keep.race_id).transform("median") * 1.4826
        keep = keep[(r.abs() <= TRIM_K * mad) | (mad == 0)]
        b = T.fe_ols(keep, "ly", ["lx"], "race_id").loc["lx", "coef"]
    return keep, b


def robust_slopes(clean: pd.DataFrame, b: float):
    d = clean[clean.groupby("race_id").race_id.transform("size") >= 2]
    out = {}
    out["lad"] = (lad_fe(d), *event_boot(d, lad_fe))
    kept, b_trim = trimmed(d, b)
    r = T.fe_ols(kept, "ly", ["lx"], "race_id").loc["lx"]
    out["trim"] = (r.coef, r.ci_low, r.ci_high)
    n_trim = len(d) - len(kept)
    resid = d.ly - b * d.lx
    resid = resid - resid.groupby(d.race_id).transform("mean")
    spread = resid.groupby(d.race_id).std()
    wide = spread[spread > spread.quantile(SPREAD_Q)].index
    r = T.fe_ols(d[~d.race_id.isin(wide)], "ly", ["lx"], "race_id").loc["lx"]
    out["spread"] = (r.coef, r.ci_low, r.ci_high)
    per = per_leg_slopes(clean)

    def med(dd):
        return per_leg_slopes(dd).b.median()
    out["median"] = (per.b.median(), *event_boot(clean, med))
    return out, n_trim, len(d), len(wide)


# -------------------------------------------------------------------- figures
def fig_ships(eff, names, cls, fam):
    net, raw = eff["net"]["ships"], eff["raw"]["ships"]
    s = net[net.E >= SHIP_MIN_EVENTS].sort_values("shrunk")
    y = np.arange(len(s))
    fig, ax = plt.subplots(figsize=(3.3, 2.6))
    ax.axvline(0, color=AXIS, lw=0.6, zorder=1)
    colors = [CLASS_COLOR.get(cls.get(v), INK_2) for v in s.index]
    ax.scatter(100 * raw.loc[s.index, "shrunk"], y, s=7, facecolor="none", edgecolor=colors,
               linewidth=0.5, zorder=2)
    ax.errorbar(100 * s.shrunk, y, xerr=196 * s.post_sd, fmt="none", ecolor=GRID, lw=0.8,
                zorder=1)
    ax.scatter(100 * s.shrunk, y, s=8, color=colors, zorder=3, linewidth=0)
    # name the three most favoured (top, labels to their left) and the three most disfavoured
    # (bottom, labels to their right), stacked so they do not overlap
    arrow = dict(arrowstyle="-", color=INK_2, lw=0.4, shrinkA=0, shrinkB=2)
    for k, idx in enumerate(s.index[::-1][:3]):
        ax.annotate(names[idx], (100 * s.shrunk[idx], y[s.index.get_loc(idx)]),
                    xytext=(-62, -2 - 10 * k), textcoords="offset points", ha="right",
                    va="center", fontsize=5.5, color=INK, arrowprops=arrow)
    for k, idx in enumerate(s.index[:3]):
        ax.annotate(names[idx], (100 * s.shrunk[idx], y[s.index.get_loc(idx)]),
                    xytext=(55, 2 + 10 * k), textcoords="offset points", ha="left",
                    va="center", fontsize=5.5, color=INK, arrowprops=arrow)
    for c, col in CLASS_COLOR.items():
        ax.scatter([], [], s=8, color=col, label=f"class {c}")
    ax.scatter([], [], s=7, facecolor="none", edgecolor=INK_2, linewidth=0.5,
               label="as published")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=5, frameon=False, fontsize=5.5,
              handletextpad=0.1, columnspacing=0.8, borderaxespad=0.1)
    ax.set_yticks([])
    ax.set_ylabel(f"ships with ≥ {SHIP_MIN_EVENTS} events, ordered", color=INK_2, fontsize=7)
    ax.set_xlabel("advantage on corrected time, % (> 0 = favoured)", color=INK_2, fontsize=7)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    ax.spines["left"].set_visible(False)
    save(fig, "tcf_eval_ships.svg")


def fig_prizes(res):
    panels = (
        ("fleet, by class", res["fleet_class_win"], res["fleet_class_pod"], ["A", "B", "C", "D"]),
        ("fleet, by rig", res["fleet_rig_win"], res["fleet_rig_pod"],
         ["square", "gaff", "bermuda", "unknown"]),
        ("within class, by rig", res["class_rig_win"], res["class_rig_pod"],
         ["square", "gaff", "bermuda", "unknown"]),
    )
    fig, axes = plt.subplots(3, 1, figsize=(3.3, 3.4), sharex=True)
    for ax, (title, win, pod, order) in zip(axes, panels):
        order = [g for g in order if g in win.index]
        y = np.arange(len(order))[::-1]
        ax.axvline(1, color=AXIS, lw=0.6, ls="--", zorder=1)
        for off, t, color, name in ((0.16, win, SERIES, "wins"), (-0.16, pod, INK, "podiums")):
            t = t.loc[order]
            ax.barh(y + off, t.hi - t.lo, left=t.lo, height=0.22, color=GRID, zorder=1)
            ax.scatter(t.ratio, y + off, s=12, color=color, zorder=3, label=name,
                       edgecolor="white", linewidth=0.5)
        labels = [f"class {g}" if len(g) == 1 else FAMILY_LABEL[g] for g in order]
        ax.set_yticks(y, labels)
        ax.set_title(title, loc="left", fontsize=7, color=INK)
        ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
        style(ax)
    axes[0].legend(loc="upper right", frameon=False, fontsize=6, handletextpad=0.2,
                   borderaxespad=0.1)
    axes[-1].set_xscale("log")
    axes[-1].xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    axes[-1].set_xticks([0.1, 0.25, 0.5, 1, 2, 4], ["0.1", "0.25", "0.5", "1", "2", "4"])
    axes[-1].set_xlim(0.06, 5)
    axes[-1].set_xlabel("observed / expected places (1 = share of the entries)", color=INK_2,
                        fontsize=7)
    fig.subplots_adjust(hspace=0.45)
    save(fig, "tcf_eval_prizes.svg")


def fig_slope_robust(rob, b, b_class, b_tobit):
    rows = [
        ("least squares (main)", b, True),
        ("within leg and class", b_class, False),
        ("censored (Tobit)", (b_tobit, np.nan, np.nan), False),
        ("least absolute deviations", rob["lad"], False),
        ("outlying finishes trimmed", rob["trim"], False),
        ("widest-spread legs dropped", rob["spread"], False),
        ("median of per-leg slopes", rob["median"], False),
    ]
    fig, ax = plt.subplots(figsize=(3.3, 2.0))
    y = np.arange(len(rows))[::-1]
    ax.axvline(-1, color=AXIS, lw=0.6, ls="--", zorder=1)
    for yi, (_, (c, lo, hi), main) in zip(y, rows):
        color = INK if main else SERIES
        if np.isfinite(lo):
            ax.plot([lo, hi], [yi, yi], color=color, lw=1.2, zorder=2)
        ax.scatter([c], [yi], s=14, color=color, edgecolor="white", linewidth=0.6, zorder=3)
        ax.annotate(f"{c:.2f}".replace("-", "\u2212"), (hi if np.isfinite(hi) else c, yi),
                    xytext=(3, 0), textcoords="offset points", va="center", fontsize=6,
                    color=INK)
    ax.set_yticks(y, [r[0] for r in rows])
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.set_xlim(-1.1, 0)
    ax.annotate("exact", (-1, y[0] + 0.6), ha="center", va="bottom", fontsize=6, color=INK_2,
                annotation_clip=False)
    ax.set_xlabel("calibration slope", color=INK_2, fontsize=7)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    style(ax)
    save(fig, "tcf_eval_slope_robust.svg")


# ----------------------------------------------------------------------- main
def main() -> None:
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    legs = T.load_legs(method="report")
    fam = rig_family(con)
    con.close()
    clean = legs[legs.clean & legs.tcf.notna()].copy()
    clean["class_"] = clean["class"]
    clean["ly"], clean["lx"] = np.log(clean.elapsed_s), np.log(clean.tcf)
    clean["lc"] = np.log(clean.corrected_s)

    b_r = T.fe_ols(clean, "ly", ["lx"], "race_id").loc["lx"]
    b_rc = T.fe_ols(clean, "ly", ["lx"], ["race_id", "class_"]).loc["lx"]
    tob = legs[(legs.clean | (legs.censored & legs.elapsed_s.notna())) & legs.tcf.notna()]
    b_t = T.tobit_slope(tob)[0]
    b_loeo = pd.Series({ev: T.fe_ols(clean[clean.event_slug != ev], "ly", ["lx"],
                                     "race_id").loc["lx", "coef"]
                        for ev in clean.event_slug.unique()})

    eff, eff_data = ship_effects(clean, b_r.coef)
    pr, ranked = prizes(legs, fam, clean, b_loeo)
    rob, n_trim, n_rob, n_wide = robust_slopes(clean, b_r.coef)

    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT,
                         "font.size": 8, "mathtext.fontset": "cm"})
    names = legs.drop_duplicates("vessel_id").set_index("vessel_id").vessel
    cls = legs.dropna(subset=["class"]).groupby("vessel_id")["class"].agg(
        lambda s: s.value_counts().index[0])
    fig_ships(eff, names, cls, fam)
    fig_prizes(pr)
    fig_slope_robust(rob, (b_r.coef, b_r.ci_low, b_r.ci_high),
                     (b_rc.coef, b_rc.ci_low, b_rc.ci_high), b_t)

    # --- numbers for the text
    net, raw = eff["net"]["ships"], eff["raw"]["ships"]
    shown = net[net.E >= SHIP_MIN_EVENTS]
    sig_net = (np.abs(shown.d) > 1.96 * shown.se)
    shown_raw = raw.loc[shown.index]
    sig_raw = (np.abs(shown_raw.d) > 1.96 * shown_raw.se)
    order = shown.sort_values("shrunk")
    top, bottom = order.index[::-1][:3], order.index[:3]

    def ship_list(idx):
        return "[" + ", ".join(
            f"_{names[v]}_ ({cls.get(v, '?')}, {'+' if net.shrunk[v] > 0 else '−'}"
            f"{abs(100 * net.shrunk[v]):.0f}%)" for v in idx) + "]"

    fam_of = pd.Series(shown.index.map(lambda v: fam.get(v)), index=shown.index).fillna("unknown")
    top10 = order.index[::-1][:10]
    s = {
        # 1. ship effects
        "ship-min-events": SHIP_MIN_EVENTS,
        "n-ships": int(len(shown)),
        "n-ship-events": int(shown.E.sum()),
        "tau-raw": pct1(eff["raw"]["tau"]), "tau-net": pct1(eff["net"]["tau"]),
        "sigma-net": pct1(eff["net"]["sigma"]),
        "n-sig-raw": int(sig_raw.sum()), "n-sig-net": int(sig_net.sum()),
        "n-sig-expected": f'"{0.05 * len(shown):.0f}"',
        "rel-raw": f2(eff["raw"]["rel"]), "rel-net": f2(eff["net"]["rel"]),
        "r-half-net": f2(eff["net"]["r_half"]), "n-half": int(eff["net"]["n_half"]),
        "favoured": ship_list(top), "disfavoured": ship_list(bottom),
        "n-top10-square": int((fam_of[top10] == "square").sum()),
        "max-shrunk": pct0(order.shrunk.iloc[-1]), "min-shrunk": pct0(-order.shrunk.iloc[0]),
        # 2. prize share
        "n-prize-legs": int(ranked.race_id.nunique()),
        **{f"win-{g}": f2(pr["fleet_class_win"].ratio.get(g, np.nan)) for g in "ABCD"},
        **{f"pod-{g}": f2(pr["fleet_class_pod"].ratio.get(g, np.nan)) for g in "ABCD"},
        **{f"pod-{g}-lo": f2(pr["fleet_class_pod"].lo.get(g, np.nan)) for g in "ABCD"},
        **{f"pod-{g}-hi": f2(pr["fleet_class_pod"].hi.get(g, np.nan)) for g in "ABCD"},
        **{f"wins-{g}": f'"{pr["fleet_class_win"].obs.get(g, 0):.0f}"' for g in "ABCD"},
        **{f"wins-exp-{g}": f'"{pr["fleet_class_win"].exp.get(g, 0):.1f}"' for g in "ABCD"},
        **{f"rig-win-{g}": f2(pr["fleet_rig_win"].ratio.get(g, np.nan))
           for g in ("square", "gaff", "bermuda")},
        **{f"rig-pod-{g}": f2(pr["fleet_rig_pod"].ratio.get(g, np.nan))
           for g in ("square", "gaff", "bermuda")},
        **{f"crig-pod-{g}": f2(pr["class_rig_pod"].ratio.get(g, np.nan))
           for g in ("square", "gaff", "bermuda")},
        **{f"crig-pod-{g}-p": pval(pr["class_rig_pod"].p.get(g, np.nan))
           for g in ("square", "gaff", "bermuda")},
        **{f"pod-{g}-p": pval(pr["fleet_class_pod"].p.get(g, np.nan)) for g in "ABCD"},
        **{f"win-{g}-p": pval(pr["fleet_class_win"].p.get(g, np.nan)) for g in "ABCD"},
        **{f"clean-pod-{g}-official": f2(pr["clean_class_pod_official"].ratio.get(g, np.nan))
           for g in "ABCD"},
        **{f"clean-pod-{g}-recal": f2(pr["clean_class_pod_recal"].ratio.get(g, np.nan))
           for g in "ABCD"},
        # 3. robust slopes
        "b-lad": f2(rob["lad"][0]), "b-lad-lo": f2(rob["lad"][1]), "b-lad-hi": f2(rob["lad"][2]),
        "b-trim": f2(rob["trim"][0]), "b-trim-lo": f2(rob["trim"][1]),
        "b-trim-hi": f2(rob["trim"][2]), "n-trim": n_trim, "n-rob": n_rob,
        "pct-trim": pct1(n_trim / n_rob), "trim-k": f'"{TRIM_K:.0f}"',
        "b-spread": f2(rob["spread"][0]), "b-spread-lo": f2(rob["spread"][1]),
        "b-spread-hi": f2(rob["spread"][2]), "n-wide": n_wide,
        "b-median": f2(rob["median"][0]), "b-median-lo": f2(rob["median"][1]),
        "b-median-hi": f2(rob["median"][2]),
        "n-boot": N_BOOT,
    }
    lines = [f"  {k}: {v},\n" for k, v in s.items()]
    (OUT / "tcf_eval_extra.typ").write_text(
        "// Generated by 07_report/scripts/tcf_eval_extra.py. Do not edit by hand.\n\n"
        "#let tcf-eval-extra = (\n" + "".join(lines) + ")\n", encoding="utf-8")
    print("wrote generated/tcf_eval_{ships,prizes,slope_robust}.svg and tcf_eval_extra.typ:")
    for k, v in s.items():
        print(f"  {k}: {v}")
    for k, t in pr.items():
        print(k)
        print(t.round(3).to_string())
    print(order.assign(name=order.index.map(names), fam=order.index.map(lambda v: fam.get(v)),
                       raw=raw.loc[order.index, "shrunk"]).round(3).to_string())


if __name__ == "__main__":
    main()
