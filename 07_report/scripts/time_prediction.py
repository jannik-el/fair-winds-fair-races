"""Predict elapsed time from ship attributes, and compare with the TCF (time prediction sections).

The report version of 09_time_prediction/time_prediction.ipynb: the same data filters, model and
cross-validation, plus the comparison with the TCF and the model for legs not seen in training.

Model: log elapsed time = leg baseline + ship features (least squares). Scored on held-out vessels
(5-fold cross-validation grouped by vessel, repeated over N_SPLITS random splits) by the
concordance within legs and the median relative error. For unseen legs, the leg baseline is
replaced by log course distance and the start wind, and whole legs are held out.

Reads tallships.db, __data_store/__race_courses/leg_geometry.csv and
10_race_weather/point_weather.csv. Writes 07_report/generated/time_prediction.svg and
time_prediction.typ.

    uv run python 07_report/scripts/time_prediction.py
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "__data_store" / "__database" / "tallships.db"
GEOMETRY = ROOT / "__data_store" / "__race_courses" / "leg_geometry.csv"
WEATHER = ROOT / "10_race_weather" / "point_weather.csv"
OUT = ROOT / "07_report" / "generated"

INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"
SERIES, SERIES_2, ACCENT = "#2a78d6", "#0b4f9c", "#eb6834"

N_SPLITS = 50
N_BOOT = 500
K = 5
RNG = np.random.default_rng(0)

FEATURE_SETS = {
    "class": ["cls"],
    "class + LOA": ["cls", "log_loa"],
    "class + LOA + rig type": ["cls", "log_loa", "rig_type"],
    "class + LOA + displacement": ["cls", "log_loa", "log_disp"],
    "class + LOA + displacement + rig type": ["cls", "log_loa", "log_disp", "rig_type"],
}
REF = "class + LOA"
BEST = "class + LOA + displacement + rig type"
LEG_FEATS = ["cls", "log_loa", "log_disp", "rig_type"]


# ---------------------------------------------------------------- data

def load() -> tuple[pd.DataFrame, dict]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    raw = pd.read_sql('''
        SELECT e.race_id, r.event_id, e.vessel_id, e.class, e.elapsed_s, e.corrected_s, e.rating,
               e.finished_at_time_limit AS flagged, e.needs_review
        FROM race_entry e JOIN race r USING (race_id)
        WHERE r.kind = 'leg' AND e.status = 'finished' ''', con)
    vessels = pd.read_sql("SELECT vessel_id, rig, loa_m, sail_area_m2, displacement_t FROM vessel", con)
    con.close()

    raw["cls"] = raw["class"].replace({"A+": "A"})
    # scored at the time limit: flagged, or a whole number of hours shared by two or more ships
    shared = raw[raw.elapsed_s % 3600 == 0].groupby(["race_id", "elapsed_s"]).size()
    raw["at_limit"] = raw.flagged.astype(bool) | np.array(
        [shared.get((r, e), 0) >= 2 for r, e in zip(raw.race_id, raw.elapsed_s)])
    df = raw[~raw.at_limit & (raw.needs_review == 0) & raw.elapsed_s.gt(0)].copy()
    # stopped races: five or more ships within 5% of each other
    spread = df.groupby("race_id").elapsed_s.agg(["size", "min", "max"])
    stopped = spread[(spread["size"] >= 5) & (spread["max"] / spread["min"] < 1.05)].index
    df = df[~df.race_id.isin(stopped)]
    df = df[df.groupby("race_id").race_id.transform("size") >= 2]
    df["y"] = np.log(df.elapsed_s / 3600)

    # ship features; missing displacement from the power law on LOA (Methods, scaling fits)
    v = vessels[vessels.loa_m.notna()].copy()
    have = v.displacement_t.notna()
    b, log_a = np.polyfit(np.log(v.loa_m[have]), np.log(v.displacement_t[have]), 1)
    v["displacement"] = v.displacement_t.fillna(np.exp(log_a) * v.loa_m ** b)
    n_rig = v[v.vessel_id.isin(df.vessel_id)].rig.value_counts()
    v["rig_type"] = v.rig.where(v.rig.map(n_rig).fillna(0) >= 3, "rare")
    rig_types = [r for r in v[v.vessel_id.isin(df.vessel_id)].rig_type.value_counts().index if r != "Ketch"]
    df = df.merge(v[["vessel_id", "loa_m", "displacement", "rig_type"]], on="vessel_id", how="left")
    df["log_loa"], df["log_disp"] = np.log(df.loa_m), np.log(df.displacement)

    # TCF per ship and event: the printed rating, else the lowest corrected / elapsed of the event
    t = raw[~raw.at_limit & (raw.needs_review == 0) & raw.elapsed_s.gt(0) & raw.corrected_s.notna()]
    fac = (t.corrected_s / t.elapsed_s).where(lambda f: f.between(0.3, 2.0))
    tcf = fac.groupby([t.vessel_id, t.event_id]).min()
    printed = raw[raw.rating.notna()].groupby(["vessel_id", "event_id"]).rating.first()
    tcf = tcf.where(~tcf.index.isin(printed.index), printed).combine_first(printed)
    df["log_tcf"] = np.log([tcf.get(k, np.nan) for k in zip(df.vessel_id, df.event_id)])

    info = {"n-sailed": len(df), "n-limit": int(raw.at_limit.sum()), "n-legs-all": df.race_id.nunique(),
            "n-annotated-vessels": int(len(v)), "n-real-disp": int(have.sum()), "disp-b": b}
    return df, {"rig_types": rig_types, **info}


def add_leg_data(d: pd.DataFrame) -> pd.DataFrame:
    geo = pd.read_csv(GEOMETRY)[["race_id", "course_nm", "course_verified"]]
    wx = pd.read_csv(WEATHER)
    start = (wx[wx.start_phase & (wx.point == "start")].groupby("race_id")
             .agg(wind=("wind_kn", "mean")))
    d = d.merge(geo, on="race_id", how="left").merge(start, on="race_id", how="left")
    d = d[d.course_nm.notna() & d.wind.notna()].copy()
    per_leg = d.drop_duplicates("race_id").wind
    d["wind_z"] = (d.wind - per_leg.mean()) / per_leg.std()
    d["log_dist"] = np.log(d.course_nm)
    d.attrs["wind_sd"] = per_leg.std()
    return d


# ---------------------------------------------------------------- model

def design(d, features, rig_types):
    cols = []
    for f in features:
        if f == "cls":
            cols += [(d.cls == c).values for c in "BCD"]
        elif f == "rig_type":
            cols += [(d.rig_type == r).values for r in rig_types]
        else:
            cols.append(d[f].values)
    return np.column_stack(cols).astype(float) if cols else np.zeros((len(d), 0))


def make_model(rig_types, leg_baseline=True):
    def fit(d, features):
        X = design(d, features, rig_types)
        if leg_baseline:
            legs = np.array(sorted(d.race_id.unique()))
            X0 = (d.race_id.values[:, None] == legs[None, :]).astype(float)
        else:
            legs, X0 = None, np.ones((len(d), 1))
        coef, *_ = np.linalg.lstsq(np.hstack([X0, X]), d.y.values, rcond=None)
        k = X0.shape[1]
        return {"alpha": dict(zip(legs, coef[:k])) if leg_baseline else coef[0], "beta": coef[k:],
                "features": features}

    def predict(m, d):
        base = d.race_id.map(m["alpha"]).values if leg_baseline else m["alpha"]
        return base + design(d, m["features"], rig_types) @ m["beta"]
    return fit, predict


def concordance(d, y="y", m="mu"):
    """Share of pairs in one leg (and fold) that m puts in the same order as y."""
    good = total = 0
    for _, g in d.groupby(["fold", "race_id"]):
        yy, mm = g[y].values, g[m].values
        i, j = np.triu_indices(len(g), 1)
        keep = yy[i] != yy[j]
        same = np.sign(yy[i] - yy[j]) == np.sign(mm[i] - mm[j])
        tie = mm[i] == mm[j]
        good += (same & ~tie & keep).sum() + 0.5 * (tie & keep).sum()
        total += keep.sum()
    return good / total


def cross_validate(d, features, model, seed, group="vessel_id"):
    fit, predict = model
    ids = d[group].unique()
    fold = dict(zip(ids, np.random.default_rng(seed).permutation(len(ids)) % K))
    f = d[group].map(fold)
    out = []
    for i in range(K):
        train, test = d[f != i], d[f == i]
        if group == "vessel_id":
            test = test[test.race_id.isin(train.race_id)]  # the leg needs other ships to anchor it
        out.append(test.assign(mu=predict(fit(train, features), test), fold=i))
    return pd.concat(out)


def median_error(p) -> float:
    return 100 * np.median(np.abs(np.exp(p.mu - p.y) - 1))


def within(v, p):
    return v - v.groupby([p.fold, p.race_id]).transform("mean")


def summarise(table: pd.DataFrame, ref: str | None = None, higher=True) -> dict:
    """Mean and 2.5/97.5% over splits per column; with ref, the paired share of splits better."""
    out = {}
    for c in table:
        out[c] = {"mean": table[c].mean(), "lo": table[c].quantile(0.025), "hi": table[c].quantile(0.975)}
        if ref is not None:
            better = table[c] > table[ref] if higher else table[c] < table[ref]
            out[c]["better"] = better.mean()
    return out


# ---------------------------------------------------------------- analyses

def seen_legs(a, rig_types):
    """Feature sets, the TCF and TCF + features on the same held-out pairs."""
    model = make_model(rig_types)
    conc, err, tcf_rows, cal = {}, {}, [], []
    for s in range(N_SPLITS):
        for name, feats in FEATURE_SETS.items():
            p = cross_validate(a, feats, model, s)
            conc.setdefault(name, []).append(concordance(p))
            err.setdefault(name, []).append(median_error(p))
            if name == BEST:
                # ranking by the TCF on the same pairs: higher TCF = predicted faster
                tcf_c = concordance(p.assign(mu=-p.log_tcf))
                # calibration: within-leg slope of log time on the prediction (exact: model 1, TCF -1)
                yy, mm, tt = within(p.y, p), within(p.mu, p), within(p.log_tcf, p)
                cal.append({"model-slope": (yy * mm).sum() / (mm * mm).sum(),
                            "tcf-b": (yy * tt).sum() / (tt * tt).sum(),
                            # concordance on corrected time (fair 0.5, below = over-correction)
                            "model-corr": concordance(p.assign(yc=p.y - p.mu), y="yc", m="mu"),
                            "tcf-corr": concordance(p.assign(yc=p.y + p.log_tcf, m=-p.log_tcf), y="yc", m="m")})
        row = {"TCF": tcf_c, BEST: conc[BEST][-1]}
        for name, feats in {"TCF + class": ["log_tcf", "cls"], "TCF + rig type": ["log_tcf", "rig_type"],
                            "TCF + all": ["log_tcf"] + LEG_FEATS}.items():
            row[name] = concordance(cross_validate(a, feats, model, s))
        tcf_rows.append(row)
    return (summarise(pd.DataFrame(conc), REF), summarise(pd.DataFrame(err), REF, higher=False),
            summarise(pd.DataFrame(tcf_rows), "TCF"), summarise(pd.DataFrame(cal)))


def unseen_legs(d, rig_types):
    sets = {"vessel features": LEG_FEATS, "+ course distance": LEG_FEATS + ["log_dist"],
            "+ course distance + start wind": LEG_FEATS + ["log_dist", "wind_z"]}
    model = make_model(rig_types, leg_baseline=False)
    err, conc = {}, {}
    for s in range(N_SPLITS):
        for name, feats in sets.items():
            p = cross_validate(d, feats, model, s, group="race_id")
            err.setdefault(name, []).append(median_error(p))
            conc.setdefault(name, []).append(concordance(p))
        err.setdefault("leg baseline (seen leg)", []).append(
            median_error(cross_validate(d, LEG_FEATS, make_model(rig_types), s)))
    # coefficients, with a bootstrap over legs (the leg effects are learned from the legs)
    feats = sets["+ course distance + start wind"]
    fit = model[0]
    n_dist, n_wind = -2, -1
    full = fit(d, feats)["beta"]
    legs = d.race_id.unique()
    groups = {i: g for i, g in d.groupby("race_id")}
    boot = np.array([fit(pd.concat([groups[i] for i in RNG.choice(legs, len(legs))]), feats)["beta"]
                     for _ in range(N_BOOT)])
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    coef = {"gamma": (full[n_dist], lo[n_dist], hi[n_dist]), "delta": (full[n_wind], lo[n_wind], hi[n_wind])}
    err = pd.DataFrame(err)
    wind_better = (err["+ course distance + start wind"] < err["+ course distance"]).mean()
    return summarise(err, "vessel features", higher=False), summarise(pd.DataFrame(conc)), coef, wind_better


# ---------------------------------------------------------------- figure

def style(ax) -> None:
    ax.tick_params(colors=INK_2, length=2, labelsize=6.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.6)
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def figure(conc, tcf, err_unseen) -> None:
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(3.3, 3.0), gridspec_kw={"height_ratios": [6, 4]})
    rows = [("class", conc["class"], SERIES), ("class + LOA", conc["class + LOA"], SERIES),
            ("+ displacement + rig type", conc[BEST], SERIES),
            ("TCF", tcf["TCF"], ACCENT), ("TCF + rig type", tcf["TCF + rig type"], ACCENT)]
    for i, (name, s, col) in enumerate(rows[::-1]):
        a1.plot([s["lo"], s["hi"]], [i, i], color=col, lw=1.2)
        a1.plot(s["mean"], i, "o", color=col, ms=3.5)
        a1.text(s["hi"] + 0.004, i, f"{s['mean']:.3f}", va="center", fontsize=6.5, color=INK_2)
    a1.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]], fontsize=7)
    a1.set_xlim(0.58, 0.77)
    a1.set_xlabel("(a) concordance within legs, held-out vessels", fontsize=7, color=INK)
    style(a1)

    names = ["vessel features", "+ course distance", "+ course distance + start wind",
             "leg baseline (seen leg)"]
    for i, name in enumerate(names[::-1]):
        s = err_unseen[name]
        col = INK_2 if name.startswith("leg") else SERIES
        a2.plot([s["lo"], s["hi"]], [i, i], color=col, lw=1.2)
        a2.plot(s["mean"], i, "o", color=col, ms=3.5)
        a2.text(s["hi"] + 0.6, i, f"{s['mean']:.1f}%", va="center", fontsize=6.5, color=INK_2)
    a2.set_yticks(range(len(names)), ["vessel features only", "+ course distance", "+ distance + start wind",
                                      "leg baseline (leg seen)"][::-1], fontsize=7)
    a2.set_xlim(0, 38)
    a2.set_xlabel("(b) median error of the elapsed time, held-out legs", fontsize=7, color=INK)
    style(a2)
    fig.tight_layout(h_pad=1.2)
    fig.savefig(OUT / "time_prediction.svg", bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    plt.close(fig)


# ---------------------------------------------------------------- output

def f2(x) -> str:
    v = round(float(x), 2) + 0.0
    return '"' + f"{v:.2f}".replace("-", "−") + '"'


def f3(x) -> str:
    v = round(float(x), 3) + 0.0
    return '"' + f"{v:.3f}".replace("-", "−") + '"'


def f1(x) -> str:
    return '"' + f"{float(x):.1f}" + '"'


def pct(x) -> int:
    return int(round(100 * float(x)))


def spct(x) -> str:
    """Signed percent as a Typst string, typographic minus."""
    return '"' + str(pct(x)).replace("-", "\u2212") + '"'


def main() -> None:
    df, info = load()
    rig_types = info["rig_types"]
    a = df[df.loa_m.notna() & df.log_tcf.notna()].copy()
    conc, err, tcf, cal = seen_legs(a, rig_types)
    d = add_leg_data(a)
    err_unseen, conc_unseen, coef, wind_better = unseen_legs(d, rig_types)

    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT,
                         "font.size": 8, "mathtext.fontset": "cm"})
    OUT.mkdir(parents=True, exist_ok=True)
    figure(conc, tcf, err_unseen)

    key = {"class": "class", "class + LOA": "loa", "class + LOA + rig type": "rig",
           "class + LOA + displacement": "disp", BEST: "best"}
    s = {
        "n-splits": N_SPLITS, "n-boot": N_BOOT, "n-sailed": info["n-sailed"], "n-limit": info["n-limit"],
        "n-finishes": len(a), "n-vessels": a.vessel_id.nunique(), "n-legs": a.race_id.nunique(),
        "n-real-disp": info["n-real-disp"], "n-rig-types": len(rig_types) + 1,
        **{f"c-{k}": f3(conc[n]["mean"]) for n, k in key.items()},
        **{f"c-{k}-lo": f3(conc[n]["lo"]) for n, k in key.items()},
        **{f"c-{k}-hi": f3(conc[n]["hi"]) for n, k in key.items()},
        **{f"c-{k}-better": pct(conc[n]["better"]) for n, k in key.items() if n != REF},
        **{f"err-{k}": f1(err[n]["mean"]) for n, k in key.items()},
        "c-tcf": f3(tcf["TCF"]["mean"]), "c-tcf-lo": f3(tcf["TCF"]["lo"]), "c-tcf-hi": f3(tcf["TCF"]["hi"]),
        "best-beats-tcf": pct(tcf[BEST]["better"]),
        "c-tcf-class": f3(tcf["TCF + class"]["mean"]), "tcf-class-better": pct(tcf["TCF + class"]["better"]),
        "c-tcf-rig": f3(tcf["TCF + rig type"]["mean"]), "c-tcf-rig-lo": f3(tcf["TCF + rig type"]["lo"]),
        "c-tcf-rig-hi": f3(tcf["TCF + rig type"]["hi"]), "tcf-rig-better": pct(tcf["TCF + rig type"]["better"]),
        "c-tcf-all": f3(tcf["TCF + all"]["mean"]), "tcf-all-better": pct(tcf["TCF + all"]["better"]),
        "model-slope": f2(cal["model-slope"]["mean"]), "model-slope-lo": f2(cal["model-slope"]["lo"]),
        "model-slope-hi": f2(cal["model-slope"]["hi"]),
        "tcf-b": f2(cal["tcf-b"]["mean"]), "tcf-b-lo": f2(cal["tcf-b"]["lo"]), "tcf-b-hi": f2(cal["tcf-b"]["hi"]),
        "model-corr": f2(cal["model-corr"]["mean"]), "model-corr-lo": f2(cal["model-corr"]["lo"]),
        "model-corr-hi": f2(cal["model-corr"]["hi"]),
        "tcf-corr": f2(cal["tcf-corr"]["mean"]), "tcf-corr-lo": f2(cal["tcf-corr"]["lo"]),
        "tcf-corr-hi": f2(cal["tcf-corr"]["hi"]),
        # unseen legs
        "u-finishes": len(d), "u-legs": d.race_id.nunique(),
        "u-verified": int(d.drop_duplicates("race_id").course_verified.sum()),
        "u-err-vessel": f1(err_unseen["vessel features"]["mean"]),
        "u-err-dist": f1(err_unseen["+ course distance"]["mean"]),
        "u-err-dist-lo": f1(err_unseen["+ course distance"]["lo"]),
        "u-err-dist-hi": f1(err_unseen["+ course distance"]["hi"]),
        "u-err-wind": f1(err_unseen["+ course distance + start wind"]["mean"]),
        "u-wind-better": pct(wind_better),
        "u-err-seen": f1(err_unseen["leg baseline (seen leg)"]["mean"]),
        "u-c-dist": f3(conc_unseen["+ course distance"]["mean"]),
        "gamma": f2(coef["gamma"][0]), "gamma-lo": f2(coef["gamma"][1]), "gamma-hi": f2(coef["gamma"][2]),
        "wind-sd": f1(d.attrs["wind_sd"]),
        "wind-pct": spct(np.exp(-coef["delta"][0]) - 1),
        "wind-pct-lo": spct(np.exp(-coef["delta"][2]) - 1), "wind-pct-hi": spct(np.exp(-coef["delta"][1]) - 1),
    }
    lines = [f"  {k}: {v},\n" for k, v in s.items()]
    (OUT / "time_prediction.typ").write_text(
        "// Generated by 07_report/scripts/time_prediction.py. Do not edit by hand.\n\n"
        "#let time-prediction = (\n" + "".join(lines) + ")\n", encoding="utf-8")
    print("wrote generated/time_prediction.svg and time_prediction.typ:")
    for k, v in s.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
