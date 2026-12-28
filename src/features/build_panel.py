"""Regency-quarter grid with the target, conflict history, calendar and static features.

Framing: predict quarter t using only information available by the end of quarter t-1.
An event counts toward the history only from the quarter after it was first reported, because
many incidents are first described in articles published months or years later.

  python src/features/build_panel.py
"""
import re

import pandas as pd

from common import EQUAL_AREA, INTERIM, QUARTERS, sumatra_regencies

NEVER = len(QUARTERS)   # value of quarters_since_event when no event is known yet


def first_published(urls: str) -> pd.Timestamp:
    return min(pd.Timestamp(year=int(y), month=int(m), day=int(d))
               for y, m, d in re.findall(r"/(\d{4})/(\d{2})/(\d{2})/", urls))


def history(ev: pd.DataFrame, t: pd.Period) -> dict:
    """Conflict history of one regency as it was known at the end of quarter t-1."""
    known = ev[(ev["quarter"] < t) & (ev["known"] < t)]
    n_past = (t - QUARTERS[0]).n
    return {
        "ev_lag1": int((known["quarter"] == t - 1).sum()),
        "ev_sum_4": int((known["quarter"] >= t - 4).sum()),
        "ev_hist_rate": known["quarter"].nunique() / n_past if n_past else 0.0,
        "quarters_since_event": (t - known["quarter"].max()).n if len(known) else NEVER,
    }


if __name__ == "__main__":
    regs = sumatra_regencies()
    regs["area_km2"] = regs.to_crs(EQUAL_AREA).area / 1e6

    ev = pd.read_csv("data/processed/events.csv", parse_dates=["incident_date"])
    ev["quarter"] = ev["incident_date"].dt.to_period("Q")
    ev["known"] = ev["urls"].map(first_published).dt.to_period("Q")
    ev = ev[ev["quarter"].isin(QUARTERS)]
    missing = set(ev["GID_2"]) - set(regs["GID_2"])
    assert not missing, f"events in regencies outside the panel: {missing}"

    by_reg = dict(list(ev.groupby("GID_2")))
    rows = []
    for gid in regs["GID_2"]:
        e = by_reg.get(gid, ev.iloc[:0])
        for t in QUARTERS:
            rows.append({"GID_2": gid, "quarter": t, "n_events": int((e["quarter"] == t).sum()),
                         **history(e, t)})
    panel = pd.DataFrame(rows)
    panel["y"] = (panel["n_events"] > 0).astype(int)
    panel["quarter_of_year"] = panel["quarter"].dt.quarter
    panel["year"] = panel["quarter"].dt.year
    panel = panel.merge(regs.drop(columns="geometry"), on="GID_2", validate="many_to_one")
    assert len(panel) == len(regs) * len(QUARTERS)
    panel.to_parquet(INTERIM / "panel_base.parquet", index=False)

    late = ev["known"] > ev["quarter"]
    print(f"{len(panel):,} rows, {panel['y'].sum()} positive regency-quarters ({panel['y'].mean():.2%})")
    print(f"{late.sum()} of {len(ev)} events were first reported in a later quarter ({late.mean():.0%})")

    # Show one late-reported event, to confirm that history ignores it until it was reported.
    gap = (ev["known"].dt.year - ev["quarter"].dt.year) * 4 + ev["known"].dt.quarter - ev["quarter"].dt.quarter
    solo = ev[(gap >= 2) & (gap <= 5) & (ev.groupby("GID_2")["GID_2"].transform("size") <= 3)
              & (ev["known"] < QUARTERS[-1])]
    if len(solo):
        s = solo.iloc[0]
        window = panel[(panel["GID_2"] == s["GID_2"]) & (panel["quarter"] >= s["quarter"] - 1)
                       & (panel["quarter"] <= s["known"] + 1)]
        print(f"\nCheck: {s['species']} event in {s['NAME_2']}, happened {s['quarter']}, first reported {s['known']}")
        print(window[["quarter", "y", "ev_lag1", "ev_sum_4", "ev_hist_rate", "quarters_since_event"]]
              .to_string(index=False, float_format="%.3f"))
