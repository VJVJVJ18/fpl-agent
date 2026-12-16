"""Sprint 5 (16 Dec 2026): does v1 flatten the top end, and does a tail-weighted fit fix captaincy? (backlog item 1)

  python -m research.sprints.s05_top_end      # needs a fresh research/out/panel.parquet

Captaincy is decided by the top few projections, where learned models tend to shrink towards the
mean. Two new residual versions on v1's features, fitted the same way except:
  overlay_tw   sample weights (1 + xp)^2, so the residual fit cares most about high-xP rows
  overlay_q60  LightGBM quantile objective at 0.6 (residual), which leans the fit upward
Scored on h=0 rows, per gameweek, on the research gate's untouched periods:
  captain pts  realized points of each model's top-1 projection (top-3 mean also shown)
  top-20 bias  mean projection minus mean points among each model's own top 20 (flattening shows
               up as a positive bias at the top)
  rank IC and top-20 points as usual, paired against v1 with t-statistics.
"""
import numpy as np
import pandas as pd
import lightgbm as lgb

from research import combiner
from research.panel import OUT_DIR

NEW = ["overlay_tw", "overlay_q60"]
_fit_orig = combiner.fit


def fit(train, variant):
    if variant not in NEW:
        return _fit_orig(train, variant)
    feats = combiner.FEATURES["overlay"]
    params = dict(combiner.PARAMS)
    w = None
    if variant == "overlay_tw":
        w = (1 + train["xp"].clip(lower=0)) ** 2
    else:
        params.update(objective="quantile", alpha=0.6)
    m = lgb.LGBMRegressor(**params)
    m.fit(train[feats], train["points"] - train["xp"], sample_weight=w)
    return m


def captain_table(res, col):
    one = res[res["h"] == 0].sort_values(col, ascending=False)
    g = one.groupby(["season", "origin"])
    top1 = g.head(1).set_index(["season", "origin"])["points"]
    top3 = g.head(3).groupby(["season", "origin"])["points"].mean()
    t20 = g.head(20).groupby(["season", "origin"]).apply(lambda d: d[col].mean() - d["points"].mean())
    return pd.DataFrame({"cap": top1, "top3": top3, "bias20": t20})


def tstat(x):
    x = x.dropna()
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 1 and x.std(ddof=1) > 0 else np.nan


def main():
    P = combiner.load_panel()
    for v in NEW:
        combiner.FEATURES[v] = combiner.FEATURES["overlay"]
        combiner.RESIDUAL.add(v)
    combiner.fit = fit
    res = combiner.walk_forward(P, ["2025-26", "2026-27"], ["overlay"] + NEW)
    res.to_parquet(OUT_DIR / "s05_top_end.parquet")
    rows = []
    for k, mask in combiner.periods(res).items():
        if not mask.any():
            continue
        r = res[mask]
        tabs = {c: captain_table(r, "pred_" + c) for c in ["base", "overlay"] + NEW}
        for c in ["base", "overlay"] + NEW:
            t, v1 = tabs[c], tabs["overlay"]
            pr = combiner.paired(r, "pred_overlay", "pred_" + c) if c != "overlay" else {}
            rows.append({"period": k, "model": c, "gws": len(t), "cap_pts": round(t["cap"].mean(), 2),
                         "cap_vs_v1": round((t["cap"] - v1["cap"]).mean(), 2),
                         "cap_t": round(tstat(t["cap"] - v1["cap"]), 2) if c != "overlay" else None,
                         "top3_pts": round(t["top3"].mean(), 2), "top20_bias": round(t["bias20"].mean(), 2),
                         "rank_vs_v1": round(pr.get("d_rank", 0.0), 4), "rank_t": round(pr.get("t_rank", np.nan), 2),
                         "top20_vs_v1": round(pr.get("d_top20", 0.0), 2)})
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    return out


if __name__ == "__main__":
    main()
