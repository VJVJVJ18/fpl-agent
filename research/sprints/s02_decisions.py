"""Sprint 2 (1 Dec 2026): are the decision settings right? Free-transfer value and the hit rule.

  python -m research.sprints.s02_decisions      # needs research/out/panel.parquet (python -m research.panel)
  python -m research.sprints.s02_decisions --summary   # re-print the table from research/out/s02_decisions.csv

Live settings: a rolled free transfer is worth FT_VALUE = 1.5 points (fpl/solver.py, never tested) and a
-4 is taken only if the plan's projected 3-GW gain after the hit is 6+ (Vuk's hit rule).

Test (path-aware same-state windows). The live settings are replayed through a season to get the
state (squad, bank, free transfers) at every gameweek. From the state at every 2nd gameweek, each
candidate setting then runs its own decisions for 6 gameweeks with the live model's point-in-time
projections. A window scores the realized points of its XI and captain (auto-subs by real minutes,
minus hits) plus the value of the state it ends in: the best plan from that state with its own free
transfers and no hits, in projected points over the next 6 gameweeks. Rolling only pays off later,
so the end-state term is what lets a setting that banks transfers get credit for them.
Every candidate faces the same starting states, so differences are not path luck.
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from fpl import backtest, solver
from research import decisions as D
from research.panel import OUT, OUT_DIR

SEASONS = ["2023-24", "2024-25", "2025-26"]
WINDOW = 6
STEP = 2
LIVE = (1.5, 6)
SETTINGS = [LIVE, (0.5, 6), (1.0, 6), (2.5, 6), (1.5, 4), (1.5, 8), (1.5, 99)]


def pick(plans, ft, ft_value, bar):
    ok = [p for p in plans if p["n_transfers"] <= ft or (p["gain_3gw"] is not None and p["gain_3gw"] >= bar)]
    return max(ok, key=lambda p: p["objective"] - p["hit_cost"] + ft_value * p["next_ft"])


class Run:
    def __init__(self, season):
        self.s = backtest.Season(season)
        P = pd.read_parquet(OUT, columns=["season", "origin", "element", "gw", "xp", "pool"])
        P = P[P["pool"] & (P["season"] == season)]
        self.proj = {g: d[["element", "gw", "xp"]] for g, d in P.groupby("origin")}
        self.origins = sorted(self.proj)
        self.actual = self.s.df.groupby(["element", "gw"]).agg(points=("points", "sum"),
                                                               minutes=("minutes", "sum")).reset_index()
        self.cache, self.infos = {}, {}

    def info(self, g):
        if g not in self.infos:
            info, now = D._state_info(self.s, g)
            self.infos[g] = (info, now, info.set_index("element")["pos"].to_dict())
        return self.infos[g]

    def plans(self, g, squad, bank, ft):
        key = (g, tuple(sorted(squad.items())), round(bank, 1), ft)
        if key not in self.cache:
            info, now, _ = self.info(g)
            pr = self.proj[g]
            gws = sorted(x for x in pr["gw"].unique() if x < g + D.HORIZON)
            sell = {e: round(D.sell_price(b, now.get(e, b)), 1) for e, b in squad.items()}
            self.cache[key] = solver.compare_transfers(pr, info, sell, bank, ft, gws, max_extra=1)
        return self.cache[key]

    def step(self, g, state, setting):
        squad, bank, ft = state
        plan = pick(self.plans(g, squad, bank, ft), ft, *setting)
        info, _, pos = self.info(g)
        pts = D._score(plan, self.actual, pos, 1)
        return pts, plan, D._advance(plan, squad, info, ft)

    def end_value(self, g, state):
        if g not in self.proj:
            return 0.0
        squad, bank, ft = state
        return max(p["objective"] for p in self.plans(g, squad, bank, ft) if p["n_transfers"] <= ft)

    def live_path(self):
        g0 = self.origins[0]
        info, _, _ = self.info(g0)
        gws = sorted(x for x in self.proj[g0]["gw"].unique() if x < g0 + D.HORIZON)
        plan = solver.solve(self.proj[g0], info, {}, 0.0, gws, 0, unlimited=True, budget_total=100.0)
        price = info.set_index("element")["price"]
        state = ({e: float(price[e]) for e in plan["squad"]}, plan["bank_after"], 1)
        states = {}
        for g in self.origins[1:]:
            states[g] = state
            _, _, state = self.step(g, state, LIVE)
        return states

    def windows(self, log=print):
        states, rows = self.live_path(), []
        for g0 in [g for g in self.origins[1:] if (g - self.origins[1]) % STEP == 0]:
            for setting in SETTINGS:
                state, pts, hits, moves = states[g0], 0.0, 0, 0
                for g in range(g0, g0 + WINDOW):
                    if g not in self.proj:
                        break
                    p, plan, state = self.step(g, state, setting)
                    pts, hits, moves = pts + p, hits + plan["hit_cost"], moves + plan["n_transfers"]
                rows.append({"start": g0,
                             "ft_value": setting[0], "hit_bar": setting[1], "points": pts, "hits": hits,
                             "transfers": moves, "end_ft": state[2], "end_value": self.end_value(g0 + WINDOW, state)})
            log(f"  window from GW{g0} done ({len(self.cache)} decisions solved)")
        return pd.DataFrame(rows)


def run_season(season):
    df = Run(season).windows(log=lambda m: print(season, m, flush=True))
    df["season"] = season
    return df


def hac_t(x, lag=WINDOW // STEP):
    """t-statistic of the mean with a Newey-West correction: windows overlap, so neighbours are correlated."""
    x = np.asarray(x, float)
    e, n = x - x.mean(), len(x)
    v = e @ e / n
    for k in range(1, lag + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 1e-12 and abs(x.mean()) > 1e-9 else 0.0


def summary(df):
    base = df[(df["ft_value"] == LIVE[0]) & (df["hit_bar"] == LIVE[1])].set_index(["season", "start"])
    rows = []
    for (fv, bar), d in df.groupby(["ft_value", "hit_bar"]):
        d = d.set_index(["season", "start"])
        diff_real = (d["points"] - base["points"]).sort_index()
        diff_total = (d["points"] + d["end_value"] - base["points"] - base["end_value"]).sort_index()
        row = {"ft_value": fv, "hit_bar": bar}
        for name, x in (("realized", diff_real), ("with_end_state", diff_total)):
            per_gw = x / WINDOW
            row[name + "_per_gw"] = round(per_gw.mean(), 3)
            row[name + "_t"] = round(hac_t(per_gw.values), 2)
            row[name + "_by_season"] = " / ".join(f"{per_gw.loc[s].mean():+.2f}" for s in SEASONS)
        row["windows_changed"] = f"{int((diff_total.abs() > 1e-9).sum())}/{len(diff_total)}"
        row["hits_per_window"] = round(d["hits"].mean() / 4, 2)
        row["transfers_per_gw"] = round(d["transfers"].mean() / WINDOW, 2)
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["hit_bar", "ft_value"])


def main():
    if "--summary" in sys.argv:
        print(summary(pd.read_csv(OUT_DIR / "s02_decisions.csv")).to_string(index=False))
        return
    with ProcessPoolExecutor(2) as ex:
        df = pd.concat(list(ex.map(run_season, SEASONS)), ignore_index=True)
    df.to_csv(OUT_DIR / "s02_decisions.csv", index=False)
    print(summary(df).to_string(index=False))


if __name__ == "__main__":
    main()
