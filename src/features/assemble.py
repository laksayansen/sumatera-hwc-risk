"""Join every feature table onto the base panel and save the modeling table.

  python src/features/assemble.py
"""
import pandas as pd

from common import INTERIM

if __name__ == "__main__":
    panel = pd.read_parquet(INTERIM / "panel_base.parquet")
    n, positives = len(panel), panel["y"].sum()
    for name, keys in [("fire", ["GID_2", "quarter"]), ("forest", ["GID_2", "quarter"]), ("protected", ["GID_2"])]:
        panel = panel.merge(pd.read_parquet(INTERIM / f"feat_{name}.parquet"), on=keys, how="left",
                            validate="many_to_one")
    panel["forest_cover_2000_share"] = (panel["extent_2000_ha"] / (panel["area_km2"] * 100)).clip(upper=1)
    assert len(panel) == n and panel["y"].sum() == positives, "a merge changed the rows"

    # A feature that separates the classes almost perfectly by itself would point to a leak.
    # Training years only, so the validation and test targets stay unseen.
    skip = {"GID_2", "NAME_1", "NAME_2", "quarter", "year", "n_events", "y"}
    feats = [c for c in panel.columns if c not in skip]
    train = panel[panel["year"] <= 2022]
    corr = train[feats].corrwith(train["y"], method="spearman").sort_values(key=abs, ascending=False)

    panel["quarter"] = panel["quarter"].astype(str)
    panel.sort_values(["GID_2", "quarter"]).to_parquet("data/processed/panel.parquet", index=False)

    print(f"{n:,} rows, {len(feats)} features, {positives} positive regency-quarters")
    missing = panel[feats].isna().mean()
    print("\nMissing share (columns with any):")
    print(missing[missing > 0].round(3).to_string() if missing.any() else "none")
    print("\nRank correlation with the target, training years only:")
    print(corr.round(3).to_string())
