"""Tree cover loss per regency from Global Forest Watch, using only years already published.

GFW publishes a year's loss around April of the next year. Quarters 1 and 2 of year Y therefore
use the loss of year Y-2, and quarters 3 and 4 use the loss of year Y-1.

  python src/features/forest.py
"""
import re

import pandas as pd
from rapidfuzz import fuzz, process

from common import INTERIM, QUARTERS, SUMATRA, norm_province, norm_regency, sumatra_regencies

GFW_XLSX = "data/raw/gfw_IDN.xlsx"
SHEET = "Subnational 2 tree cover loss"
THRESHOLD = 30   # canopy cover, the threshold GFW uses by default


def match_regencies(names: pd.DataFrame, regs: pd.DataFrame) -> dict:
    """Map (province, GFW name) to GID_2: exact names first, then close spellings among the rest."""
    regs = regs.assign(prov=regs["NAME_1"].map(norm_province), norm=regs["NAME_2"].map(lambda n: norm_regency(n)[0]))
    exact = {(r.prov, r.NAME_2): r.GID_2 for r in regs.itertuples()}
    out = {k: exact[k] for k in names.itertuples(index=False, name=None) if k in exact}
    left = regs[~regs["GID_2"].isin(out.values())]
    for prov, raw in names.itertuples(index=False, name=None):
        pool = left[left["prov"] == prov]
        if (prov, raw) in out or pool.empty:
            continue
        hit = process.extractOne(norm_regency(raw)[0], pool["norm"].tolist(), scorer=fuzz.ratio, score_cutoff=85)
        if hit:
            row = pool.iloc[hit[2]]
            out[(prov, raw)] = row["GID_2"]
            left = left[left["GID_2"] != row["GID_2"]]
            print(f"Close match, check it: GFW '{raw}' -> '{row['NAME_2']}' ({row['NAME_1']})")
    return out


if __name__ == "__main__":
    gfw = pd.read_excel(GFW_XLSX, sheet_name=SHEET)
    gfw.columns = [str(c).strip() for c in gfw.columns]
    needed = ["subnational1", "subnational2", "threshold", "extent_2000_ha"]
    loss_cols = [c for c in gfw.columns if re.fullmatch(r"tc_loss_ha_\d{4}", c)]
    if not loss_cols or any(c not in gfw.columns for c in needed):
        raise SystemExit(f"Unexpected columns in '{SHEET}': {list(gfw.columns)}")
    gfw["prov"] = gfw["subnational1"].map(norm_province)
    gfw = gfw[(gfw["threshold"] == THRESHOLD) & gfw["prov"].isin(SUMATRA)].copy()

    regs = sumatra_regencies().drop(columns="geometry")
    lookup = match_regencies(gfw[["prov", "subnational2"]].drop_duplicates(), regs)
    gfw["GID_2"] = [lookup.get(k) for k in zip(gfw["prov"], gfw["subnational2"])]
    print("GFW rows not used:", gfw.loc[gfw["GID_2"].isna(), "subnational2"].tolist())
    print("Regencies without GFW data:", regs.loc[~regs["GID_2"].isin(gfw["GID_2"]), "NAME_2"].tolist())
    gfw = gfw.dropna(subset=["GID_2"])
    assert gfw["GID_2"].is_unique, "a regency matched more than one GFW row"

    long = gfw.melt(id_vars=["GID_2", "extent_2000_ha"], value_vars=loss_cols, var_name="year", value_name="loss_ha")
    long["year"] = long["year"].str[-4:].astype(int)
    long["loss_ha"] = long["loss_ha"].fillna(0)
    long = long.sort_values(["GID_2", "year"])
    extent = long["extent_2000_ha"].clip(lower=1)
    long["forest_loss_share"] = long["loss_ha"] / extent
    long["forest_remaining_share"] = 1 - long.groupby("GID_2")["loss_ha"].cumsum() / extent
    long = long.rename(columns={"loss_ha": "forest_loss_ha"})

    grid = pd.MultiIndex.from_product([gfw["GID_2"], QUARTERS], names=["GID_2", "quarter"]).to_frame(index=False)
    q = grid["quarter"].dt
    grid["year"] = q.year - q.quarter.map({1: 2, 2: 2, 3: 1, 4: 1})
    feat = grid.merge(long, on=["GID_2", "year"], how="left", validate="many_to_one").drop(columns="year")
    feat.to_parquet(INTERIM / "feat_forest.parquet", index=False)

    print(f"\nLoss years in the file: {loss_cols[0][-4:]} to {loss_cols[-1][-4:]}")
    print("Sumatra tree cover loss by year (thousand ha):")
    print((long[long["year"] >= 2013].groupby("year")["forest_loss_ha"].sum() / 1000).round(0).astype(int).to_string())
