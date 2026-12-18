"""Merge reports of the same incident into one event.

Two extracted events are the same incident when they share regency and species and fall within
14 days of each other. An event known only to the month (dated the 1st) is merged into an event
of the same regency and species in that calendar month, if there is one.

  python src/label/dedup.py
"""
import pandas as pd

WINDOW_DAYS = 14
IN, OUT = "data/interim/events_geocoded.csv", "data/processed/events.csv"
PRECISION_RANK = {"day": 0, "publication": 1, "month": 2}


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
    out = dedup(raw)
    out.to_csv(OUT, index=False)
    print(f"{len(raw)} geocoded events -> {len(out)} unique events, written to {OUT}")
