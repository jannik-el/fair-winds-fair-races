"""Shared pieces for the TCF evaluation notebooks in 11_tcf_eval/.

Everything that decides *which* TCF a ship gets and *how* concordance is
counted lives here, so 01_concordance, 02_robustness, ... cannot drift apart.

Main entry points
-----------------
load_legs()        one row per vessel per leg, with a TCF and censoring flags
harrell_c()        concordant / comparable pair counts for one race
per_race_c()       the per-race C table, with switches for the robustness checks
pooled()           pair-weighted average of per-race C
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
while not (ROOT / "__data_store").exists():
    ROOT = ROOT.parent
DB = ROOT / "__data_store" / "__database" / "tallships.db"


# --------------------------------------------------------------------- data
def _quarter_hour(ts: pd.Series) -> pd.Series:
    t = pd.to_datetime(ts, errors="coerce")
    return (t.dt.second == 0) & (t.dt.minute % 15 == 0)


def load_legs(db: Path = DB, method: str = "leg") -> pd.DataFrame:
    """All leg entries (every status), with the TCF and censoring decided.

    method="leg"    : the exploration definition used by the notebooks
                      (described below).
    method="report" : the definition of the report's Methods section,
                      07_report/scripts/tcf_method.py on report-writing. See
                      _report_tcf(). Used by 07_report/scripts/tcf_eval.py so
                      the report has a single TCF definition.

    Added columns (method="leg")
    -------------
    limit_inferred : finished, not flagged by the loader, but shares its finish
        timestamp with another ship of the same race + class on a quarter hour.
        These are ships stopped at a time limit that `race_time_limit` does not
        know about (e.g. 2007 Baltic race 2 class C at 00:45, 20 ships).
        Also: >= 3 ships of a race + class within 1% of the class's longest
        elapsed time (rows without finish_utc).
    cf_implausible : corrected / elapsed > 1.25 seen only once for that ship.
    censored : finished at a time limit (flagged or inferred). Elapsed time is
        a lower bound, and corrected / elapsed is NOT the TCF.
    clean : finished, not censored, has elapsed and corrected time. Only here
        does corrected / elapsed give the TCF.
    tcf : the TCF used as the score.
          'leg'    -> corrected / elapsed of this leg (clean finishers)
          'rating' -> rating printed in the PDF
          'event'  -> median clean TCF of the same ship on other legs of the
                      same event (used for censored ships)
    tcf_source : which of the above.
    """
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    legs = pd.read_sql("SELECT * FROM v_entries WHERE race_kind = 'leg'", con)
    con.close()
    if method == "report":
        return _report_tcf(legs)
    if method != "leg":
        raise ValueError(method)

    fin = legs.status == "finished"
    key = ["race_id", "class"]
    # rule 1: shared finish timestamp on a quarter hour
    shared = legs.groupby([*key, "finish_utc"]).vessel_id.transform("size")
    by_stamp = legs.finish_utc.notna() & (shared >= 2) & _quarter_hour(legs.finish_utc)
    # rule 2: elapsed piled up just below the class maximum. Catches rows with
    # no finish_utc (2010 Garibaldi, 2010 Historical Seas race 3). Ships that
    # really sail a leg do not finish within 1% of each other three at a time.
    el = legs.elapsed_s.where(fin)
    near_max = el >= 0.99 * el.groupby([legs.race_id, legs["class"]]).transform("max")
    n_near = near_max.groupby([legs.race_id, legs["class"]]).transform("sum")
    by_elapsed = near_max & (n_near >= 3)
    legs["limit_inferred"] = (
        fin & (legs.finished_at_time_limit == 0) & (by_stamp | by_elapsed)
    )
    legs["censored"] = fin & ((legs.finished_at_time_limit == 1) | legs.limit_inferred)
    legs["clean"] = (
        fin & ~legs.censored & legs.elapsed_s.notna() & legs.corrected_s.notna()
    )

    # rule 3: a corrected / elapsed above 1.25 is only believed as a TCF if
    # the same ship shows the same value (within 1%) on another clean leg,
    # like Windrose at 1.40 in 2005 and 2007. One-off values (Maybe 2.25 in
    # 2010 Garibaldi, Ocean Spirit of Moray 3.81 in 2023) are time-limit or
    # otherwise non-TCF scoring that rules 1-2 missed -> censored.
    cf = legs.correction_factor.where(legs.clean)
    def _repeated(s):
        v = s.to_numpy()
        return pd.Series(
            [np.isfinite(x) and (np.abs(v - x) <= 0.01 * x).sum() >= 2 for x in v],
            index=s.index,
        )
    repeated = cf.groupby(legs.vessel_id).transform(_repeated).astype(bool)
    legs["cf_implausible"] = legs.clean & (cf > 1.25) & ~repeated
    legs["censored"] |= legs.cf_implausible
    legs["clean"] &= ~legs.cf_implausible

    legs["tcf_leg"] = legs.correction_factor.where(legs.clean)
    event_tcf = (
        legs.groupby(["event_slug", "vessel_id"]).tcf_leg.median().rename("tcf_event")
    )
    legs = legs.join(event_tcf, on=["event_slug", "vessel_id"])

    legs["tcf"] = legs.rating
    legs["tcf_source"] = np.where(legs.rating.notna(), "rating", None)
    for col, src in (("tcf_leg", "leg"), ("tcf_event", "event")):
        fill = legs.tcf.isna() & legs[col].notna()
        legs.loc[fill, "tcf"] = legs.loc[fill, col]
        legs.loc[fill, "tcf_source"] = src
    return legs


# The report's thresholds (07_report/scripts/tcf_method.py). Keep in sync.
REPORT_STOPPED_RATIO = 1.05
REPORT_STOPPED_MIN = 5
REPORT_RESCORED = 1.5
REPORT_PLAUSIBLE = (0.3, 2.0)


def _report_tcf(legs: pd.DataFrame) -> pd.DataFrame:
    """The report's cleaning and TCF, on the same columns as method="leg".

    A finish is clean when it has both times, a plausible factor (0.3-2.0),
    is not flagged for review, and none of these hold:
      - scored at the time limit (flagged);
      - unflagged time limit: a whole-hour elapsed time shared by >= 2
        finishers of the leg;
      - stopped race: >= 5 non-limit finishers, all within 5% on elapsed;
      - rescored race: >= 5 non-limit factors with a median above 1.5
        (2010 Garibaldi).
    One TCF per ship and event: the printed rating if any, else the lowest
    clean factor in that event (penalties only add time).

    For the concordance analysis, the finishes removed by the first three
    rules (and rescored races) are kept as right-censored on elapsed time:
    the ship was stopped, so its real elapsed time is at least the recorded
    one. Review rows and implausible factors are left out.
    """
    fin = (legs.status == "finished") & legs.elapsed_s.notna()
    lim = legs.finished_at_time_limit == 1
    el = legs.elapsed_s.where(fin)

    whole = el.where(el % 3600 == 0)
    n_whole = whole.groupby([legs.race_id, whole]).transform("size")
    legs["unflagged"] = fin & ~lim & (el % 3600 == 0) & (n_whole >= 2)

    sailed = el.where(~lim)
    g = sailed.groupby(legs.race_id)
    legs["stopped"] = fin & (g.transform("count") >= REPORT_STOPPED_MIN) & (
        g.transform("max") / g.transform("min") < REPORT_STOPPED_RATIO)

    factor = (legs.corrected_s / legs.elapsed_s).where(fin & legs.corrected_s.notna())
    fs = factor.where(~lim).groupby(legs.race_id)
    legs["rescored"] = fin & (fs.transform("count") >= REPORT_STOPPED_MIN) & (
        fs.transform("median") > REPORT_RESCORED)

    review = legs.needs_review == 1
    plausible = factor.between(*REPORT_PLAUSIBLE, inclusive="neither")
    stopped_any = lim | legs.unflagged | legs.stopped | legs.rescored
    legs["clean"] = fin & ~stopped_any & ~review & plausible
    legs["censored"] = fin & stopped_any & ~review
    legs["limit_inferred"] = legs.unflagged | legs.stopped | legs.rescored
    legs["cf_implausible"] = fin & ~stopped_any & ~review & ~plausible

    legs["tcf_leg"] = factor.where(legs.clean)
    lowest = legs.groupby(["event_slug", "vessel_id"]).tcf_leg.transform("min")
    # printed rating: from finished rows only, the last one in entry order
    # (tcf_method.py overwrites a dict while iterating the finishes)
    rated = legs[(legs.status == "finished") & legs.rating.notna()].sort_values("entry_id")
    last = rated.groupby(["event_slug", "vessel_id"]).rating.last().rename("_printed")
    printed = legs.join(last, on=["event_slug", "vessel_id"])["_printed"]
    legs["tcf"] = printed.fillna(lowest)
    legs["tcf_source"] = np.where(printed.notna(), "rating",
                                  np.where(lowest.notna(), "event_min", None))
    return legs


# ------------------------------------------------------------- concordance
def harrell_c(time, event, score, group=None, pairs: str = "all"):
    """Harrell's concordance for one race.

    time  : elapsed or corrected seconds (np.inf allowed for "never finished")
    event : 1 = observed, 0 = right-censored (true time is >= `time`)
    score : higher = predicted faster (here: TCF)

    For every observed i, each j with time_j > time_i, or censored at
    time_j == time_i, is comparable. Concordant if score_i > score_j; ties in
    score count 0.5. Two censored ships are never comparable.

    group / pairs : optionally restrict to pairs in the same group
        (pairs="within", e.g. same class) or in different groups
        (pairs="between"). pairs="all" ignores group.

    Returns (concordant, comparable) so races can be pooled by pairs.
    """
    if pairs not in ("all", "within", "between"):
        raise ValueError(pairs)
    grp = None if pairs == "all" else np.asarray(group)
    time = np.asarray(time, float)
    event = np.asarray(event, int)
    score = np.asarray(score, float)
    conc = comp = 0.0
    for i in np.flatnonzero(event):
        later = (time > time[i]) | ((time == time[i]) & (event == 0))
        if pairs == "within":
            later &= grp == grp[i]
        elif pairs == "between":
            later &= grp != grp[i]
        comp += later.sum()
        conc += (score[i] > score[later]).sum() + 0.5 * (score[i] == score[later]).sum()
    return conc, comp


def per_race_c(
    legs: pd.DataFrame,
    censored_corrected: bool = False,
    retired_as_censored: bool = False,
    pairs: str = "all",
) -> pd.DataFrame:
    """Per-race C for TCF vs elapsed and TCF vs corrected time.

    Ships without a TCF are dropped (they cannot be scored).

    Elapsed: clean finishers observed; time-limit ships censored at their
    (limit) elapsed time.

    Corrected:
      censored_corrected=False -> clean finishers only (time-limit ships
        dropped: the selection-biased baseline).
      censored_corrected=True  -> time-limit ships kept, censored at the
        lower bound tcf * elapsed. Had they sailed on, their corrected time
        could only have grown.

    retired_as_censored=True adds retired / dnf ships to both comparisons,
    censored at +inf, i.e. assumed slower than every finisher. Retiring is
    not random, so treat this as a bound, not an estimate.

    pairs="within" / "between" restricts both comparisons to pairs of ships
    in the same / a different class.
    """
    rows = []
    for race_id, r in legs[legs.tcf.notna()].groupby("race_id"):
        fin = r[r.clean | (r.censored & r.elapsed_s.notna())]
        ret = r[r.status.isin(["retired", "dnf"])] if retired_as_censored else r.iloc[:0]

        # elapsed
        t_el = np.r_[fin.elapsed_s.astype(float), np.full(len(ret), np.inf)]
        e = np.r_[fin.clean.astype(int), np.zeros(len(ret), int)]
        s = np.r_[fin.tcf, ret.tcf]
        g = np.r_[fin["class"], ret["class"]]
        conc_el, comp_el = harrell_c(t_el, e, s, g, pairs)

        # corrected
        cf = fin if censored_corrected else fin[fin.clean]
        t_co = np.where(cf.clean, cf.corrected_s, cf.tcf * cf.elapsed_s).astype(float)
        t_co = np.r_[t_co, np.full(len(ret), np.inf)]
        e_co = np.r_[cf.clean.astype(int), np.zeros(len(ret), int)]
        s_co = np.r_[cf.tcf, ret.tcf]
        g_co = np.r_[cf["class"], ret["class"]]
        conc_co, comp_co = harrell_c(t_co, e_co, s_co, g_co, pairs)

        rows.append(dict(
            race_id=race_id,
            event=r.event_slug.iloc[0],
            year=r.year.iloc[0],
            race=r.race_number.iloc[0],
            n_finished=len(fin),
            n_censored=int(fin.censored.sum()),
            n_retired=len(ret),
            C_elapsed=conc_el / comp_el if comp_el else np.nan,
            conc_elapsed=conc_el,
            pairs_elapsed=int(comp_el),
            C_corrected=conc_co / comp_co if comp_co else np.nan,
            conc_corrected=conc_co,
            pairs_corrected=int(comp_co),
        ))
    return pd.DataFrame(rows)


def pooled(per_race: pd.DataFrame, which: str) -> float:
    """Pair-weighted C over races: sum of concordant / sum of comparable."""
    return per_race[f"conc_{which}"].sum() / per_race[f"pairs_{which}"].sum()


def bootstrap_pooled(
    per_race: pd.DataFrame, which: str, cluster: str = "event", n: int = 2000, seed: int = 0
):
    """95% percentile CI for the pooled C by cluster bootstrap.

    cluster="event" (default) resamples whole events: legs of one event share
    ships and ratings, so they are not independent. cluster="race_id"
    resamples legs and gives narrower, over-confident intervals.
    """
    rng = np.random.default_rng(seed)
    g = per_race.groupby(cluster)[[f"conc_{which}", f"pairs_{which}"]].sum()
    g = g[g[f"pairs_{which}"] > 0]
    conc = g.iloc[:, 0].to_numpy()
    comp = g.iloc[:, 1].to_numpy()
    idx = rng.integers(0, len(g), size=(n, len(g)))
    stats = conc[idx].sum(1) / comp[idx].sum(1)
    return np.percentile(stats, [2.5, 97.5])


# ------------------------------------------------------------- calibration
# If the TCF corrected exactly, log(elapsed) = race effect - log(TCF) + noise,
# i.e. a slope of -1. A slope b between -1 and 0 means the TCF spreads ships
# further apart than their real speed differences: over-correction. The fair
# rescaling is TCF ** (-b), which leaves log(corrected) independent of log(TCF)
# in expectation.

def fe_slope(d: pd.DataFrame, group, cluster: str = "event_slug"):
    """OLS slope of log(elapsed) on log(tcf) with fixed effects for `group`.

    `d` needs elapsed_s and tcf (clean finishers). Standard error is
    cluster-robust by `cluster` (events share ships). Returns (b, se, n).
    """
    ly, lx = np.log(d.elapsed_s), np.log(d.tcf)
    y = ly - ly.groupby([d[g] for g in np.atleast_1d(group)]).transform("mean")
    x = lx - lx.groupby([d[g] for g in np.atleast_1d(group)]).transform("mean")
    sxx = (x * x).sum()
    b = (x * y).sum() / sxx
    score = (x * (y - b * x)).groupby(d[cluster]).sum()
    return b, np.sqrt((score**2).sum()) / sxx, len(d)


def tobit_slope(d: pd.DataFrame):
    """Right-censored normal regression of log(elapsed) on log(tcf) with
    race dummies (a log-normal AFT model). Time-limit ships enter as
    censored: their true elapsed time is >= the recorded one.

    `d` needs race_id, elapsed_s, tcf and clean (True = observed).
    Returns (b, sigma, n, n_censored).
    """
    from scipy import optimize, stats

    d = d[d.groupby("race_id").clean.transform("sum") >= 2]
    codes, uniq = pd.factorize(d.race_id)
    R = len(uniq)
    y, x, obs = np.log(d.elapsed_s.to_numpy()), np.log(d.tcf.to_numpy()), d.clean.to_numpy()

    def nll(p):
        s = np.exp(p[R + 1])
        z = (y - p[:R][codes] - p[R] * x) / s
        return -(stats.norm.logpdf(z[obs]).sum() - obs.sum() * np.log(s)
                 + stats.norm.logsf(z[~obs]).sum())

    a0 = pd.Series(y).groupby(codes).mean().to_numpy()
    res = optimize.minimize(nll, np.r_[a0, -1.0, np.log(0.1)], method="L-BFGS-B")
    return res.x[R], np.exp(res.x[R + 1]), len(d), int((~obs).sum())


def fe_ols(d: pd.DataFrame, y: str, xs: list[str], group, cluster: str = "event_slug"):
    """OLS of d[y] on d[xs] with fixed effects for `group` (within transform).

    Standard errors are cluster-robust by `cluster`. Returns a DataFrame with
    coef, se, ci_low, ci_high per regressor, and n in .attrs. Rows with a
    missing value in y, xs, group or cluster are dropped (e.g. 22 clean
    finishes in 2019/2022 have no class).
    """
    groups = list(np.atleast_1d(group))
    d = d.dropna(subset=[y, *xs, *groups, cluster])
    keys = [d[g] for g in groups]
    cols = [y, *xs]
    dm = d[cols] - d[cols].groupby(keys).transform("mean")
    X, Y = dm[xs].to_numpy(float), dm[y].to_numpy(float)
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ Y
    resid = Y - X @ beta
    scores = pd.DataFrame(X * resid[:, None]).groupby(d[cluster].to_numpy()).sum().to_numpy()
    se = np.sqrt(np.diag(XtX_inv @ scores.T @ scores @ XtX_inv))
    out = pd.DataFrame({"coef": beta, "se": se, "ci_low": beta - 1.96 * se,
                        "ci_high": beta + 1.96 * se}, index=xs)
    out.attrs["n"] = len(d)
    return out
