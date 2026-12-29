"""Build docs/data.json for the website: regency shapes, events, and test-year rankings.

Shapes come from geoBoundaries (CC BY 3.0 IGO), because GADM shapes may not be redistributed.
GADM is used here only to match each geoBoundaries unit to its GID_2.

  python src/site/build_data.py
"""
import json
import re
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from rapidfuzz import fuzz

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from common import EQUAL_AREA, sumatra_regencies  # noqa: E402

SOURCE = "data/raw/geoboundaries/idn_adm2.geojson"
PARENT = {"Penukal Abab Lematang Ilir": "Muara Enim", "Pesisir Barat": "Lampung Barat", "Musi Rawas Utara": "Musi Rawas"}
FULL = {"Toba Samosir": "Toba", "Tanjung Jabung B": "Tanjung Jabung Barat", "Tanjung Jabung T": "Tanjung Jabung Timur",
        "Banyu Asin": "Banyuasin", "Pakpak Barat": "Pakpak Bharat"}
LON0, LAT1 = 94.9, 6.1
SCALE = 1000 / (109.2 - LON0)   # map units per degree


def norm(name):
    return re.sub(r"^(kota|kabupaten)\s+", "", name.lower()).replace(" ", "")


def match(units, regs):
    """GID_2 for each geoBoundaries unit, from overlap and name. Lakes get none."""
    o = gpd.overlay(units[["u", "shapeName", "geometry"]], regs, how="intersection", keep_geom_type=True)
    o["share"] = o.to_crs(EQUAL_AREA).area / o["u"].map(units.set_index("u").to_crs(EQUAL_AREA).area)
    out = {}
    for u, c in o.groupby("u"):
        name = c["shapeName"].iloc[0]
        if name.startswith("Danau"):
            continue
        if name in PARENT:
            c = c[c["NAME_2"] == PARENT[name]]
        else:
            c = c[(c["share"] > 0.3) & (c["is_city"] == int(name.startswith("Kota ")))]
        if len(c):
            out[u] = max(zip([max(fuzz.ratio(norm(name), norm(n)), fuzz.ratio(norm(name), norm(FULL.get(n, n))))
                              for n in c["NAME_2"]], c["GID_2"]))[1]
    return out


def to_map(xy):
    return np.column_stack([(xy[:, 0] - LON0) * SCALE, (LAT1 - xy[:, 1]) * SCALE])


if __name__ == "__main__":
    regs = sumatra_regencies().to_crs("EPSG:4326")
    regs["geometry"] = regs.geometry.make_valid()
    units = gpd.read_file(SOURCE).set_crs("EPSG:4326", allow_override=True)
    units["geometry"] = units.geometry.make_valid()
    units = units[units.intersects(shapely.box(*regs.total_bounds))].copy()
    units["u"] = range(len(units))
    units["GID_2"] = units["u"].map(match(units, regs))
    shapes = units.dropna(subset=["GID_2"]).dissolve("GID_2").reset_index()[["GID_2", "geometry"]]
    shapes = shapes.merge(regs[["GID_2", "NAME_1", "NAME_2"]], on="GID_2")
    assert len(shapes) == 151, f"matched {len(shapes)} of 151 regencies"
    geo = [shapely.transform(g, to_map) for g in shapely.coverage_simplify(shapes.geometry.values, 0.012)]

    pred = pd.read_parquet("reports/test_predictions.parquet")
    for col, key in (("ev_hist_rate", "b"), ("model", "m")):
        pred[key] = pred.groupby("quarter")[col].rank(ascending=False, method="average")
    quarters = sorted(pred["quarter"].unique())

    regencies, main = [], {}
    for i, (r, g) in enumerate(zip(shapes.itertuples(), geo)):
        parts = list(getattr(g, "geoms", [g]))
        big = max(p.area for p in parts)
        parts = [p for p in parts if p.area == big or p.area > max(0.25, big * 0.004)]
        path = "".join("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in ring.coords[:-1]) + "Z"
                       for p in parts for ring in [p.exterior, *p.interiors])
        x = pred[pred["GID_2"] == r.GID_2].set_index("quarter").loc[quarters]
        main[r.GID_2] = (i, max(parts, key=lambda p: p.area))
        name = r.NAME_2 if r.NAME_2 == "Toba Samosir" else FULL.get(r.NAME_2, r.NAME_2)
        regencies.append(dict(n=name, p=r.NAME_1, d=path, b=[round(v, 1) for v in x["b"]],
                              m=[round(v, 1) for v in x["m"]], z=[int(v == 0) for v in x["ev_hist_rate"]],
                              y=[int(v) for v in x["y"]]))

    # Events are known only by regency, so each dot gets a random place inside it.
    rng = np.random.default_rng(3)
    ev = pd.read_csv("data/processed/events.csv")
    ev = ev[ev["incident_date"].between("2015-01-01", "2025-12-31")].sort_values("incident_date")
    events = []
    for e in ev.itertuples():
        i, poly = main[e.GID_2]
        x0, y0, x1, y1 = poly.bounds
        inner = poly if poly.buffer(-1.2).is_empty else poly.buffer(-1.2)
        while True:
            a, b = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if inner.contains(shapely.Point(a, b)):
                break
        events.append(dict(r=i, s=e.species, d=e.incident_date, k=e.date_precision, t=e.event_types,
                           u=re.findall(r"https?://[^\s|;,]+", e.urls), x=round(a, 1), y=round(b, 1)))
    Path("docs/data.json").write_text(
        json.dumps(dict(quarters=quarters, regencies=regencies, events=events), separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8")
    print(f"{len(regencies)} regencies and {len(events)} events written to docs/data.json")
