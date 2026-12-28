"""Can the model rank risk in a province it never trained on?

Each province is held out in turn. The model trains on the other provinces in earlier years only,
so the setup matches the 2019 to 2023 validation. Nothing here changes the chosen model.

  python src/model/transfer.py
"""
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score

from common import ENVIRONMENT, FEATURES, FOLDS, TEST_START, fit, load_panel, metrics

MIN_POSITIVES = 5
NAMES = {"seen": "chosen model, province seen", "unseen": "chosen model, province held out",
         "unseen_env": "environment only, province held out", "ev_hist_rate": "past event rate",
         "area_km2": "regency size only"}

if __name__ == "__main__":
    dev = load_panel().query("year < @TEST_START")
    chosen = json.loads(Path("reports/model_selection.json").read_text())["chosen"]
    parts = []
    for year in FOLDS:
        train, valid = dev[dev["year"] < year], dev[dev["year"] == year].copy()
        valid["seen"] = fit(chosen, train, FEATURES)[1](valid)
        for prov, rows in valid.groupby("NAME_1"):
            others = train[train["NAME_1"] != prov]
            valid.loc[rows.index, "unseen"] = fit(chosen, others, FEATURES)[1](rows)
            valid.loc[rows.index, "unseen_env"] = fit(chosen, others, ENVIRONMENT)[1](rows)
        parts.append(valid)
    out = pd.concat(parts)

    overall = pd.DataFrame({label: pd.DataFrame([metrics(g, col) for _, g in out.groupby("year")]).mean()
                            for col, label in NAMES.items()}).T
    print("All provinces, mean over 2019 to 2023:")
    print(overall.round(3).to_string())

    rows = [{"province": prov, "positives": int(g["y"].sum()), "base_rate": g["y"].mean(),
             **{col: average_precision_score(g["y"], g[col]) for col in NAMES}}
            for prov, g in out.groupby("NAME_1") if g["y"].sum() >= MIN_POSITIVES]
    by_prov = pd.DataFrame(rows).sort_values("positives", ascending=False)
    print(f"\nPR-AUC within each province with at least {MIN_POSITIVES} positives, 2019 to 2023 pooled:")
    print(by_prov.round(3).to_string(index=False))
    overall.to_csv("reports/transfer_overall.csv")
    by_prov.to_csv("reports/transfer_by_province.csv", index=False)
