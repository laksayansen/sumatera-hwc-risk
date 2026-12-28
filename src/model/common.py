"""Shared settings and loaders for the feature scripts."""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "label"))
from places import SUMATRA, norm_province, norm_regency  # noqa: E402,F401

GADM = "data/raw/gadm41_IDN.gpkg"
QUARTERS = pd.period_range("2015Q1", "2025Q4", freq="Q")
LAKES = {"IDN.30.3_1", "IDN.32.14_1"}   # Danau and Lake Toba (docs/decisions.md #16)
EQUAL_AREA = "EPSG:6933"                # metres, equal-area
INTERIM = Path("data/interim")


def sumatra_regencies() -> gpd.GeoDataFrame:
    layer = next(row[0] for row in pyogrio.list_layers(GADM) if row[0].upper().endswith("_2"))
    adm2 = gpd.read_file(GADM, layer=layer)
    adm2 = adm2[adm2["NAME_1"].map(norm_province).isin(SUMATRA) & ~adm2["GID_2"].isin(LAKES)].copy()
    adm2["is_city"] = adm2["TYPE_2"].astype(str).str.lower().str.contains("kota|city").astype(int)
    regs = adm2[["GID_2", "NAME_1", "NAME_2", "is_city", "geometry"]].reset_index(drop=True)
    assert len(regs) == 151 and regs["GID_2"].is_unique, f"expected 151 regencies, got {len(regs)}"
    return regs
