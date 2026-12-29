"""Sprint 7 (29 Dec 2026): is FPL's starting price an unbiased prior the model underweights? (backlog item 1)

  python -m research.sprints.s07_start_price

v1 (the `overlay` variant) uses the current price (`value`), which mixes FPL's pre-season valuation
with crowd-driven price changes. The starting price is FPL's own judgement, fixed before a ball is
kicked, so it carries no crowd information:
  value_start  = value - value_chg   (price at the player's first panel row of the season)
Two new versions on v1's residual setup:
  overlay_sp   v1 features with `value` replaced by `value_start`
  overlay_sp2  v1 features plus `value_start` (current price kept)
Test: walk-forward on the research gate's untouched periods (2025/26 GW25-38 and 2026/27), paired
against v1 per gameweek: rank IC (1 GW ahead) and top-20 points, with t-statistics.
No ownership levels are used: `value_chg` only enters through the subtraction that recovers the
starting price, and is not a feature itself.
"""
import pandas as pd

from research import combiner
from research.panel import OUT_DIR


def add_start_price(P):
    """Starting price per row; never changes an existing column."""
    P = P.copy()
    P["value_start"] = P["value"] - P["value_chg"]
    return P


def main():
    P = add_start_price(combiner.load_panel())
    v1 = combiner.FEATURES["overlay"]
    combiner.FEATURES["overlay_sp"] = [c for c in v1 if c != "value"] + ["value_start"]
    combiner.FEATURES["overlay_sp2"] = v1 + ["value_start"]
    combiner.RESIDUAL.update({"overlay_sp", "overlay_sp2"})
    res = combiner.walk_forward(P, ["2025-26", "2026-27"], ["overlay", "overlay_sp", "overlay_sp2"])
    res.to_parquet(OUT_DIR / "s07_start_price.parquet")
    rows = []
    for k, mask in combiner.periods(res).items():
        if not mask.any():
            continue
        r = res[mask]
        for v in ("overlay_sp", "overlay_sp2"):
            rows.append({"period": k, "version": v,
                         **{x: round(y, 4) for x, y in combiner.paired(r, "pred_overlay", "pred_" + v).items()}})
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    return out


if __name__ == "__main__":
    main()
