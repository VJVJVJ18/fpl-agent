"""Sprint 4 (8 Dec 2026): is rotation after European and cup matches predictable? (backlog item 1)

  python -m research.sprints.s04_rotation      # downloads ~5 MB once to research/out/fci/

The live model and v1 only see Premier League minutes. Managers rotate around midweek European and
cup games, and minutes multiply every other term. New features from all-competition match data
(olbauday/FPL-Core-Insights, player IDs are FPL element IDs, 2025/26 on), all known at the origin
gameweek's first kickoff:
  rot_all_min14   minutes in all competitions in the previous 14 days
  rot_cup_min14   minutes outside the Premier League in the previous 14 days
  rot_squad14     matches in the matchday squad (any competition) in the previous 14 days
  rot_cup_squad14 non-Premier League matchday squads in the previous 14 days
  rot_rest        days since his last matchday squad (any competition), capped at 30
Test: walk-forward v1 overlay against overlay plus these features (residual LightGBM, same settings),
scored on the research gate's untouched periods (2025/26 GW25-38 and 2026/27). Seasons before
2025/26 have no such data; LightGBM treats the features as missing there.
"""
import urllib.request

import numpy as np
import pandas as pd

from research import combiner
from research.panel import OUT, OUT_DIR

SRC = "https://raw.githubusercontent.com/olbauday/FPL-Core-Insights/main/data/{season}/By%20Gameweek/GW{gw}/{f}.csv"
CACHE = OUT_DIR / "fci"
SEASONS = {"2025-2026": ("2025-26", 38), "2026-2027": ("2026-27", None)}
ROT = ["rot_all_min14", "rot_cup_min14", "rot_squad14", "rot_cup_squad14", "rot_rest"]


def download(last_gw_current):
    CACHE.mkdir(parents=True, exist_ok=True)
    for folder, (_, n) in SEASONS.items():
        for gw in range(1, (n or last_gw_current) + 1):
            for f in ("matches", "playermatchstats"):
                path = CACHE / f"{folder}_GW{gw}_{f}.csv"
                if not path.exists():
                    try:
                        urllib.request.urlretrieve(SRC.format(season=folder, gw=gw, f=f), path)
                    except OSError as err:
                        print(f"missing {path.name}: {err}")


def load():
    ms, ps = [], []
    for path in sorted(CACHE.glob("*_matches.csv")):
        m = pd.read_csv(path, usecols=["gameweek", "kickoff_time", "match_id"])
        m["season"] = SEASONS[path.name.split("_")[0]][0]
        ms.append(m)
    for path in sorted(CACHE.glob("*_playermatchstats.csv")):
        p = pd.read_csv(path, usecols=["player_id", "match_id", "minutes_played"])
        p["season"] = SEASONS[path.name.split("_")[0]][0]
        ps.append(p)
    m = pd.concat(ms).drop_duplicates(["season", "match_id"])
    m["kickoff"] = pd.to_datetime(m["kickoff_time"], utc=True, errors="coerce")
    m["league"] = m["match_id"].astype(str).str.contains("-prem-")
    p = pd.concat(ps).drop_duplicates(["season", "player_id", "match_id"])
    return m, p.merge(m[["season", "match_id", "kickoff", "league"]], on=["season", "match_id"])


def features(m, p):
    """One row per season, origin gameweek and player, as known at the gameweek's first kickoff."""
    first = m[m["league"]].groupby(["season", "gameweek"])["kickoff"].min().dropna()
    rows = []
    for (season, gw), t0 in first.items():
        d = p[(p["season"] == season) & (p["kickoff"] < t0)]
        w = d[d["kickoff"] >= t0 - pd.Timedelta(days=14)]
        cup = w[~w["league"]]
        f = pd.DataFrame({
            "rot_all_min14": w.groupby("player_id")["minutes_played"].sum(),
            "rot_cup_min14": cup.groupby("player_id")["minutes_played"].sum(),
            "rot_squad14": w.groupby("player_id").size(),
            "rot_cup_squad14": cup.groupby("player_id").size(),
            "rot_rest": ((t0 - d.groupby("player_id")["kickoff"].max()).dt.total_seconds() / 86400).clip(upper=30),
        })
        f[ROT[:4]] = f[ROT[:4]].fillna(0)
        rows.append(f.assign(season=season, origin=int(gw)).rename_axis("element").reset_index())
    return pd.concat(rows, ignore_index=True)


def main():
    P = combiner.load_panel()
    download(int(P.loc[P["season"] == "2026-27", "gw"].max()))
    m, p = load()
    F = features(m, p)
    P = P.merge(F, on=["season", "origin", "element"], how="left")
    have = P["season"].isin(["2025-26", "2026-27"])
    print(f"rotation features present on {P.loc[have, 'rot_rest'].notna().mean():.1%} of 2025-27 panel rows")
    combiner.FEATURES["overlay_rot"] = combiner.FEATURES["overlay"] + ROT
    combiner.RESIDUAL.add("overlay_rot")
    res = combiner.walk_forward(P, ["2025-26", "2026-27"], ["overlay", "overlay_rot"])
    res.to_parquet(OUT_DIR / "s04_rotation.parquet")
    per = combiner.periods(res)
    rows = []
    for k, mask in per.items():
        if not mask.any():
            continue
        r = res[mask]
        rows.append({"period": k,
                     **{f"vs_base_{x}": round(y, 4) for x, y in combiner.paired(r, "pred_base", "pred_overlay_rot").items()},
                     **{f"vs_v1_{x}": round(y, 4) for x, y in combiner.paired(r, "pred_overlay", "pred_overlay_rot").items()}})
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    return out


if __name__ == "__main__":
    main()
