"""Sprint 8 (1 Jan 2027): do unflagged early-off starters play 60+ next week far more often? (backlog item 4)

  python -m research.sprints.s08_early_off_flags   # reuses sprint 6's cached history snapshots

Sprint 3 found that after a start of under 60 minutes, only 44% played 60+ the next week, while the live
minutes rule gives about 0.58. Injured players are mixed into that 44%. The collector has recorded FPL's
flags at each deadline since 28 Nov 2026, so for GW13-17 (next week GW14-18):
  case     started in GW g and played under 60 minutes
  flag     FPL status at the GW g+1 deadline (not 'a' = flagged)
  outcome  60+ minutes in GW g+1
and the live model's own p60 for GW g+1 (predictions/2026-27/gw<g+1>.csv, logged at brief time).
If unflagged cases play 60+ clearly more often than the model says, a flag-aware minutes rule is a
candidate for the live model (which needs Vuk's agreement; nothing here changes it).
"""
import numpy as np
import pandas as pd

from fpl import data
from research.panel import OUT_DIR
from research.sprints.s06_flow_flags import at, snapshots

GWS = [13, 14, 15, 16, 17]


def live(g):
    return {x["id"]: x["stats"] for x in data._json(data.COLLECTOR, f"live/{g}.json")["elements"]}


def cases(stats_g, stats_next):
    """Early-off starters in GW g and whether they played 60+ the next week."""
    rows = []
    for e, s in stats_g.items():
        if s.get("starts", 0) >= 1 and 0 < s.get("minutes", 0) < 60:
            n = stats_next.get(e, {}).get("minutes", 0)
            rows.append({"element": e, "min_g": s["minutes"], "min_next": n, "played60": int(n >= 60)})
    return pd.DataFrame(rows)


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def build():
    boot = data._json(data.COLLECTOR, "bootstrap.json")
    dl = {e["id"]: pd.Timestamp(e["deadline_time"]) for e in boot["events"]}
    days = sorted({(dl[g + 1] - pd.Timedelta(days=k)).strftime("%Y-%m-%d") for g in GWS for k in (0, 1)})
    s = snapshots(days)
    out = []
    for g in GWS:
        df = cases(live(g), live(g + 1))
        if df.empty:
            continue
        rows, t = at(s, dl[g + 1])
        pred = pd.read_csv(f"predictions/2026-27/gw{g + 1}.csv")
        p60 = pred[pred["gw"] == g + 1].groupby("element")["p60"].mean()
        df["gw"] = g
        df["flagged"] = df["element"].map(rows["status"]).astype(str) != "a"
        df["model_p60"] = df["element"].map(p60)
        df["snap"] = t
        out.append(df)
    return pd.concat(out, ignore_index=True)


def main():
    df = build()
    print("snapshots used:", df.groupby("gw")["snap"].first().to_string())
    for lab, d in (("all", df), ("unflagged", df[~df["flagged"]]), ("flagged", df[df["flagged"]])):
        k, n = int(d["played60"].sum()), len(d)
        m = d["model_p60"].dropna()
        print(f"{lab:10s} n={n:3d}  played 60+ next week {k / n if n else float('nan'):.3f} {wilson(k, n)}  "
              f"model p60 mean {m.mean():.3f} (n={len(m)})")
    df.to_csv(OUT_DIR / "s08_early_off_flags.csv", index=False)
    return df


if __name__ == "__main__":
    main()
