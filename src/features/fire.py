"""Quarterly VIIRS fire hotspot counts per regency, lagged so quarter t only sees fires up to t-1.

The FIRMS file starts in January 2015, so lags that would need 2014 are left missing, not zero.

  python src/features/fire.py
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd

from common import INTERIM, QUARTERS, sumatra_regencies

FIRMS_DIR = Path("data/raw/firms")
LON, LAT = (94.5, 109.5), (-6.5, 6.5)   # Sumatra plus a margin

if __name__ == "__main__":
    frames = []
    for csv in sorted(FIRMS_DIR.glob("*.csv")):
        df = pd.read_csv(csv, usecols=["latitude", "longitude", "acq_date", "acq_time", "confidence", "type"])
        frames.append(df[df["longitude"].between(*LON) & df["latitude"].between(*LAT)])
    if not frames:
        raise SystemExit(f"No CSV files in {FIRMS_DIR}")
    fires = pd.concat(frames, ignore_index=True).drop_duplicates()
    fires = fires[(fires["confidence"].astype(str).str.lower() != "l") & (fires["type"] == 0)]
    fires["quarter"] = pd.to_datetime(fires["acq_date"]).dt.to_period("Q")

    regs = sumatra_regencies()
    pts = gpd.GeoDataFrame(fires[["quarter"]], crs="EPSG:4326",
                           geometry=gpd.points_from_xy(fires["longitude"], fires["latitude"]))
    joined = gpd.sjoin(pts, regs[["GID_2", "geometry"]].to_crs("EPSG:4326"), predicate="within")

    # Full grid, so quarters with no fires are zeros.
    grid = pd.MultiIndex.from_product([regs["GID_2"], QUARTERS], names=["GID_2", "quarter"])
    q = joined.groupby(["GID_2", "quarter"]).size().reindex(grid, fill_value=0).rename("fires").reset_index()
    g = q.groupby("GID_2")["fires"]
    q["fires_lag1"] = g.shift(1)
    q["fires_sum_4"] = g.transform(lambda s: s.shift(1).rolling(4).sum())
    q["fires_same_q_last_yr"] = g.shift(4)
    q.drop(columns="fires").to_parquet(INTERIM / "feat_fire.parquet", index=False)

    print(f"{len(fires):,} hotspots kept, {len(joined):,} inside Sumatran regencies")
    print("\nHotspots by year (2015 and 2019 should stand out):")
    print(joined.groupby(joined["quarter"].dt.year).size().to_string())
