"""Sprint 3 (5 Dec 2026): does the minutes model over-punish a start that ended before 60 minutes?

  python -m research.sprints.s03_minutes

Why: on 5 Dec the live model cut Justin, Van Hecke and Tavernier to a 0.58 chance of 60 minutes
because each was taken off early in GW13 after a run of 90s. Team news said all three were tactical
changes, not injuries or demotions. The live model counts a game as "60 minutes or not" with recency
weights 0.6 per GW back (params.json min_decay), so one short game always gives 0.58.

Test: predict "60+ minutes next gameweek" for every player-gameweek in 2023/24, 2024/25 and
2025/26 (gameweeks 7-38, players with at least one appearance in the last 6), using the live
recency weights and four ways of scoring a past game:
  live      1 if 60+ minutes, else 0                              (the live model)
  start     1 if 60+ minutes or he started                        (a start counts in full)
  half      1 if 60+ minutes, 0.5 if he started but went off early, else 0
  learned   1 if 60+ minutes, s if he started but went off early (s fitted on 2023/24 only)
Scored by Brier score and log loss, overall and on the case that matters: last game a start of
under 60 minutes after the four before it were all 60+. FPL injury flags are not in the history,
so players who went off injured are in the sample: the true rate for unflagged players is higher.
"""
import numpy as np
import pandas as pd

from fpl import data

SEASONS = ["2023-24", "2024-25", "2025-26"]
DECAY, WINDOW = 0.6, 6   # live params.json values
FIT_SEASON = "2023-24"


def season_games(season):
    df = data.load_past_season(season)
    g = df.groupby(["element", "gw"]).agg(minutes=("minutes", "sum"), starts=("starts", "sum"),
                                          n=("fixture", "nunique")).reset_index()
    g["season"] = season
    return g


def rows(games):
    """One row per player and target gameweek with the window's weighted game scores."""
    out = []
    for (season, el), d in games.groupby(["season", "element"]):
        d = d.set_index("gw").sort_index()
        for g in d.index:
            if g < 7 or d.at[g, "n"] != 1:
                continue
            win = d[(d.index >= g - WINDOW) & (d.index < g)]
            if not len(win) or (win["minutes"] > 0).sum() == 0:
                continue
            w = DECAY ** (g - 1 - win.index.values)
            full = (win["minutes"] >= 60).values.astype(float)
            early = ((win["starts"] > 0) & (win["minutes"] < 60)).values.astype(float)
            last = win.iloc[-1]
            prev4 = d[(d.index >= g - 5) & (d.index < g - 1)]
            out.append({"season": season, "element": el, "gw": g, "w": w.sum(),
                        "full_w": (w * full).sum(), "early_w": (w * early).sum(),
                        "last_early": bool(last["starts"] > 0 and 0 < last["minutes"] < 60 and win.index[-1] == g - 1),
                        "prev4_full": len(prev4) == 4 and bool((prev4["minutes"] >= 60).all()),
                        "y": float(d.at[g, "minutes"] >= 60)})
    return pd.DataFrame(out)


def predict(r, s):
    return ((r["full_w"] + s * r["early_w"]) / r["w"]).clip(0, 1)


def scores(p, y):
    p = p.clip(0.01, 0.99)
    return {"brier": round(float(((p - y) ** 2).mean()), 4),
            "logloss": round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()), 4)}


def main():
    games = pd.concat([season_games(s) for s in SEASONS], ignore_index=True)
    r = rows(games)
    fit = r[r["season"] == FIT_SEASON]
    grid = np.round(np.arange(0, 1.01, 0.05), 2)
    s_fit = min(grid, key=lambda s: scores(predict(fit, s), fit["y"])["logloss"])
    rules = {"live": 0.0, "half": 0.5, "start": 1.0, f"learned (s={s_fit})": s_fit}
    case = r["last_early"] & r["prev4_full"]
    out = []
    for season in SEASONS + ["test (2024-26)"]:
        d = r[r["season"].isin(SEASONS[1:])] if season.startswith("test") else r[r["season"] == season]
        c = d[case.loc[d.index]]
        for name, s in rules.items():
            out.append({"period": season, "rule": name, **scores(predict(d, s), d["y"]),
                        "case_n": len(c), "case_actual_60": round(c["y"].mean(), 3),
                        "case_pred": round(predict(c, s).mean(), 3),
                        **{f"case_{k}": v for k, v in scores(predict(c, s), c["y"]).items()}})
    res = pd.DataFrame(out)
    print(res.to_string(index=False))
    return res


if __name__ == "__main__":
    main()
