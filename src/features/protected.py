"""Share of each regency inside protected areas, and inside a 10 km band around them.

Uses terrestrial and coastal areas with a national designation. International labels (World
Heritage, Ramsar, biosphere reserves) mostly repeat national areas, and biosphere reserves add
large zones where people live and farm, so they are left out. Both features are static.

  python src/features/protected.py
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd

from common import INTERIM, sumatra_regencies

WDPA_DIR = Path("data/raw/wdpa")   # every part of the Protected Planet download, unzipped
BAND_M = 10_000
CRS = "+proj=laea +lat_0=-1 +lon_0=102 +datum=WGS84 +units=m"   # equal-area, centred on Sumatra
BBOX = (94.0, -7.5, 110.0, 7.0)                                 # Sumatra plus a margin

if __name__ == "__main__":
    files = sorted(WDPA_DIR.rglob("*polygons.shp"))
    if not files:
        raise SystemExit(f"No *polygons.shp files in {WDPA_DIR}. Unzip every part first.")
    pa = pd.concat([gpd.read_file(f, bbox=BBOX) for f in files], ignore_index=True)
    pa = pa[pa["STATUS"].isin(["Designated", "Inscribed", "Established"])
            & pa["REALM"].isin(["Terrestrial", "Coastal"])
            & (pa["DESIG_TYPE"] == "National")]
    pa = pa.set_geometry(pa.geometry.make_valid()).to_crs(CRS)
    union = pa.geometry.union_all().buffer(0)
    band = union.buffer(BAND_M).difference(union)

    regs = sumatra_regencies().to_crs(CRS)
    regs["geometry"] = regs.geometry.make_valid()
    regs["pa_share"] = regs.geometry.intersection(union).area / regs.area
    regs["pa_band_share"] = regs.geometry.intersection(band).area / regs.area
    regs[["GID_2", "pa_share", "pa_band_share"]].to_parquet(INTERIM / "feat_protected.parquet", index=False)

    print(f"{len(files)} shapefiles, {len(pa)} protected areas used")
    print(f"{(regs['pa_share'] > 0).sum()} of {len(regs)} regencies contain a protected area")
    print("\nHighest protected share:")
    print(regs.nlargest(8, "pa_share")[["NAME_2", "NAME_1", "pa_share", "pa_band_share"]]
          .to_string(index=False, float_format="%.2f"))
    print("\nBengkulu:")
    print(regs[regs["NAME_1"] == "Bengkulu"][["NAME_2", "pa_share", "pa_band_share"]]
          .to_string(index=False, float_format="%.2f"))
