"""Sprint 6 (23 Dec 2026): does transfer flow still warn of blanks once FPL's own flags are known? (backlog items 1 and 2)

  python -m research.sprints.s06_flow_flags      # downloads the collector's history snapshots once

The brief's flow alarm (heavy net selling, no FPL flag) was built on past seasons where the
flags at each deadline were not recorded. The collector has saved them since 28 Nov 2026
(history/2026-27/players/<date>.csv.gz, every run in the 48 hours before a deadline).
For GW13-16, players the live model rated 75%+ to play 60 minutes at brief time
(predictions/2026-27/gw<n>.csv), outcome = played 0 minutes that gameweek:
  item 1  blank rate by flag (status not 'a') and by ownership fall (5%+ of owners sold),
          and a logistic fit blank ~ flagged + fall to see whether fall adds anything
  item 2  the same fall measured at brief time (about 36 hours out) against at the deadline
"""
import gzip
import io
import urllib.request

import numpy as np
import pandas as pd

from fpl import data
from research.panel import OUT_DIR

GWS = [13, 14, 15, 16]
CACHE = OUT_DIR / "history"
BASE = data.COLLECTOR + "history/2026-27/players/{day}.csv.gz"


def snapshots(days):
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for day in days:
        path = CACHE / f"{day}.csv.gz"
        if not path.exists():
            try:
                urllib.request.urlretrieve(BASE.format(day=day), path)
            except OSError:
                continue
        with gzip.open(path, "rt") as f:
            out.append(pd.read_csv(f))
    s = pd.concat(out, ignore_index=True)
    s["fetched_at"] = pd.to_datetime(s["fetched_at"], utc=True)
    return s


def at(s, t):
    """Each player's row from the last snapshot at or before time t."""
    snap = s[s["fetched_at"] <= t]
    last = snap["fetched_at"].max()
    return snap[snap["fetched_at"] == last].set_index("id"), last


def fall(rows, total):
    sel = rows["selected_by_percent"].astype(float) / 100 * total
    net = rows["transfers_in_event"].astype(float) - rows["transfers_out_event"].astype(float)
    return (1 - sel / (sel - net).clip(lower=1)), net


def build():
    boot = data._json(data.COLLECTOR, "bootstrap.json")
    total = boot["total_players"]
    dl = {e["id"]: pd.Timestamp(e["deadline_time"]) for e in boot["events"]}
    days = sorted({(dl[g] - pd.Timedelta(days=k)).strftime("%Y-%m-%d") for g in GWS for k in (0, 1, 2)})
    s = snapshots(days)
    rows = []
    for g in GWS:
        pred = pd.read_csv(f"predictions/2026-27/gw{g}.csv")
        pred = pred[pred["gw"] == g].groupby("element").agg(p60=("p60", "mean"), xp=("xp", "sum"))
        live = {x["id"]: x["stats"]["minutes"] for x in data._json(data.COLLECTOR, f"live/{g}.json")["elements"]}
        d_rows, d_t = at(s, dl[g])
        b_rows, b_t = at(s, dl[g] - pd.Timedelta(hours=36))
        f_d, n_d = fall(d_rows, total)
        f_b, _ = fall(b_rows, total)
        df = pred[pred["p60"] >= 0.75].copy()
        df["gw"] = g
        df["flagged"] = df.index.map(d_rows["status"]).astype(str) != "a"
        df["fall_dl"] = df.index.map(f_d)
        df["net_dl"] = df.index.map(n_d)
        df["fall_brief"] = df.index.map(f_b)
        df["blank"] = (df.index.map(live).fillna(0) == 0).astype(int)
        df["snap_dl"], df["snap_brief"] = d_t, b_t
        rows.append(df.reset_index())
    return pd.concat(rows, ignore_index=True)


def auc(score, y):
    score, y = np.asarray(score, float), np.asarray(y, int)
    pos, neg = score[y == 1], score[y == 0]
    if not len(pos) or not len(neg):
        return np.nan
    return float((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean())


def logit(X, y, iters=50):
    """Plain Newton-Raphson logistic regression; returns coefficients and standard errors."""
    X = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-6 * np.eye(len(b))
        b = b + np.linalg.solve(H, X.T @ (y - p))
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return b, se


def main():
    df = build().dropna(subset=["fall_dl", "fall_brief"])
    print("snapshots used:", df.groupby("gw")[["snap_brief", "snap_dl"]].first().to_string())
    df["sold5"] = df["fall_dl"] >= 0.05
    tab = df.groupby(["flagged", "sold5"])["blank"].agg(["count", "mean"]).round(3)
    print("\nBlank rate (0 minutes) among players rated 75%+ to play 60, GW13-16:\n" + tab.to_string())
    un = df[~df["flagged"]]
    print(f"\nUnflagged: AUC of ownership fall for blanks, at deadline {auc(un['fall_dl'], un['blank']):.3f}, "
          f"at brief time {auc(un['fall_brief'], un['blank']):.3f} (n={len(un)}, blanks={un['blank'].sum()})")
    b, se = logit(np.column_stack([df["flagged"].astype(float), df["fall_dl"].clip(-0.5, 0.5) * 10]),
                  df["blank"].to_numpy(float))
    print(f"Logit blank ~ flagged + fall(x10): flagged {b[1]:.2f} (z {b[1] / se[1]:.2f}), "
          f"fall {b[2]:.2f} (z {b[2] / se[2]:.2f})")
    df.to_csv(OUT_DIR / "s06_flow_flags.csv", index=False)
    return df


if __name__ == "__main__":
    main()
