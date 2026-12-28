"""Merge reports of the same incident into one event.

Two extracted events are the same incident when they share regency and species and fall within
14 days of each other. An event known only to the month (dated the 1st) is merged into an event
of the same regency and species in that calendar month, if there is one.

Reports marked wrong in the hand audit (labels/audit_results.csv) are removed first. Any other
report of the same regency and species within 14 days is printed, because it may describe the
same out-of-scope incident. Reports checked and rejected that way are listed in
labels/excluded_reports.csv and removed too.

  python src/label/dedup.py
"""
from pathlib import Path

import pandas as pd

WINDOW_DAYS = 14
IN, OUT = "data/interim/events_geocoded.csv", "data/processed/events.csv"
PRECISION_RANK = {"day": 0, "publication": 1, "month": 2}
AUDIT = Path("labels/audit_results.csv")
EXCLUDED = Path("labels/excluded_reports.csv")
AUDIT_KEY = ["url", "event_type", "species", "NAME_2", "incident_date"]


def drop_audited(events: pd.DataFrame) -> pd.DataFrame:
    if not AUDIT.exists():
        return events
    audit = pd.read_csv(AUDIT, dtype={"incident_date": str})
    wrong = audit[~audit["correct"].astype(bool)]
    is_wrong = pd.MultiIndex.from_frame(events[AUDIT_KEY]).isin(pd.MultiIndex.from_frame(wrong[AUDIT_KEY]))
    kept = events[~is_wrong]
    print(f"Removed {is_wrong.sum()} reports for {len(wrong)} events marked wrong in the audit")
    if EXCLUDED.exists():
        ex_key = ["url", "species", "NAME_2"]
        ex = pd.MultiIndex.from_frame(pd.read_csv(EXCLUDED)[ex_key])
        out = pd.MultiIndex.from_frame(kept[ex_key]).isin(ex)
        kept = kept[~out]
        print(f"Removed {out.sum()} more reports listed in {EXCLUDED}")
    dates = pd.to_datetime(kept["incident_date"], errors="coerce")
    for _, w in wrong.iterrows():
        near = kept[(kept["species"] == w["species"]) & (kept["NAME_2"] == w["NAME_2"])
                    & ((dates - pd.Timestamp(w["incident_date"])).abs().dt.days <= WINDOW_DAYS)]
        print(f"\n{w['audit_id']}: {len(near)} other reports nearby in time and place")
        for _, r in near.iterrows():
            print(f"  {r['incident_date']} {r['event_type']} {r['url']}\n    {r['evidence']}")
    print()
    return kept


def dedup(events: pd.DataFrame, window_days: int = WINDOW_DAYS) -> pd.DataFrame:
    ev = events.copy()
    ev["incident_date"] = pd.to_datetime(ev["incident_date"], errors="coerce")
    n_bad = int(ev["incident_date"].isna().sum())
    if n_bad:
        print(f"Dropping {n_bad} events with an unreadable date")
    ev = ev.dropna(subset=["incident_date"]).sort_values(["GID_2", "species", "incident_date"])
    ev["date_precision"] = ev["date_precision"].fillna("day")

    # 1. Chain events of the same regency and species that are at most 14 days apart.
    gap = ev.groupby(["GID_2", "species"])["incident_date"].diff().dt.days
    ev["cluster"] = (gap.isna() | (gap > window_days)).cumsum()

    # 2. A cluster made only of month-level dates joins a cluster of the same regency and
    #    species that has a day-level date in the same calendar month.
    ev["ym"] = ev["incident_date"].dt.to_period("M")
    month_only = ev.groupby("cluster")["date_precision"].apply(lambda s: (s == "month").all())
    dated = ev[ev["date_precision"] != "month"]
    target = dated.groupby(["GID_2", "species", "ym"])["cluster"].first()
    for c in month_only[month_only].index:
        row = ev[ev["cluster"] == c].iloc[0]
        t = target.get((row["GID_2"], row["species"], row["ym"]))
        if t is not None:
            ev.loc[ev["cluster"] == c, "cluster"] = t

    def best_date(g):
        known = g[g["date_precision"] != "month"]
        return (known if len(known) else g)["incident_date"].min()

    out = (ev.groupby("cluster")
             .apply(lambda g: pd.Series({
                 "GID_2": g["GID_2"].iloc[0], "NAME_1": g["NAME_1"].iloc[0],
                 "NAME_2": g["NAME_2"].iloc[0], "species": g["species"].iloc[0],
                 "incident_date": best_date(g).date(),
                 "date_precision": min(g["date_precision"], key=lambda p: PRECISION_RANK.get(p, 3)),
                 "event_types": "|".join(sorted(set(g["event_type"]))),
                 "n_reports": len(g), "n_articles": g["url"].nunique(),
                 "urls": " ".join(sorted(set(g["url"])))}), include_groups=False)
             .reset_index(drop=True))
    out.insert(0, "event_id", [f"E{i:04d}" for i in range(1, len(out) + 1)])
    return out


if __name__ == "__main__":
    raw = pd.read_csv(IN)
    raw = drop_audited(raw)
    out = dedup(raw)
    out.to_csv(OUT, index=False)
    print(f"{len(raw)} geocoded events -> {len(out)} unique events, written to {OUT}")
