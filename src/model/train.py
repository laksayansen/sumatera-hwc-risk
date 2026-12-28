"""Choose a model on 2019 to 2023, then score 2024 to 2025 once.

Plan and selection rule: docs/decisions.md #22, written before any model was run.

  python src/model/train.py           # model selection only, never reads the test target
  python src/model/train.py --final   # one time, after the selection is committed
"""
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

from common import (CONFIGS, ENVIRONMENT, FEATURES, FOLDS, HISTORY, TEST_START, bootstrap, fit, load_panel,
                    metrics)

SELECTION, RESULT = Path("reports/model_selection.json"), Path("reports/test_results.json")


def cross_validate(dev, config, feats):
    folds = []
    for year in FOLDS:
        train, valid = dev[dev["year"] < year], dev[dev["year"] == year]
        score = valid["ev_hist_rate"] if config == "history_rate" else fit(config, train, feats)[1](valid)
        folds.append(metrics(valid.assign(p=score), "p"))
    df = pd.DataFrame(folds, index=list(FOLDS))
    return df.mean().to_dict(), df["pr_auc"].round(4).to_dict()


def select(dev):
    base = dev[dev["year"].isin(FOLDS)]["y"]
    print(f"Validation 2019 to 2023: {len(base):,} rows, {base.sum()} positive ({base.mean():.2%})\n")
    runs = {"history_rate": cross_validate(dev, "history_rate", None)}
    runs |= {c: cross_validate(dev, c, FEATURES) for c in CONFIGS}
    chosen = max(CONFIGS, key=lambda c: runs[c][0]["pr_auc"])
    ablation = {"history only": cross_validate(dev, chosen, HISTORY),
                "environment only": cross_validate(dev, chosen, ENVIRONMENT)}
    print("Mean over the five validation years:")
    print(pd.DataFrame({k: v[0] for k, v in runs.items()}).T.round(3).to_string())
    print(f"\nChosen: {chosen}\n\nPR-AUC by year:")
    print(pd.DataFrame({k: runs[k][1] for k in ["history_rate", chosen]}).round(3).to_string())
    print(f"\n{chosen} with fewer features:")
    print(pd.DataFrame({k: v[0] for k, v in ablation.items()}).T.round(3).to_string())
    SELECTION.write_text(json.dumps({"chosen": chosen, "base_rate": base.mean(), "runs": runs,
                                     "ablation": ablation, "features": FEATURES}, indent=2))


def final(dev, test):
    if RESULT.exists():
        raise SystemExit(f"{RESULT} exists. The test years are scored once.")
    chosen = json.loads(SELECTION.read_text())["chosen"]
    model, predict = fit(chosen, dev, FEATURES)
    test = test.assign(model=predict(test))
    res = {"config": chosen, "rows": len(test), "positives": int(test["y"].sum()), "base_rate": test["y"].mean(),
           "model": metrics(test, "model"), "history_rate": metrics(test, "ev_hist_rate"),
           "pr_auc_ci95": bootstrap(test, "model", "ev_hist_rate")}
    Path("models").mkdir(exist_ok=True)
    joblib.dump(model, "models/final.joblib")
    test[["GID_2", "NAME_1", "NAME_2", "quarter", "y", "ev_hist_rate", "model"]].to_parquet(
        "reports/test_predictions.parquet", index=False)
    RESULT.write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    panel = load_panel()
    dev = panel[panel["year"] < TEST_START]
    if "--final" in sys.argv:
        final(dev, panel[panel["year"] >= TEST_START])
    else:
        select(dev)
