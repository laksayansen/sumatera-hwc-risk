"""What the final model uses (SHAP), and which test events it missed.

SHAP values describe how the model uses each feature. They do not show causes.

  python src/model/explain.py
"""
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import FEATURES, HISTORY, TEST_START, load_panel

FIG = Path("reports/figures")
INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
LABELS = {
    "ev_lag1": "Events last quarter", "ev_sum_4": "Events in past 4 quarters", "ev_hist_rate": "Past event rate",
    "quarters_since_event": "Quarters since last event", "area_km2": "Regency size (km2)",
    "fires_lag1": "Fires last quarter", "fires_sum_4": "Fires in past 4 quarters",
    "fires_same_q_last_yr": "Fires, same quarter last year", "extent_2000_ha": "Tree cover in 2000 (ha)",
    "forest_loss_ha": "Latest published forest loss (ha)", "forest_loss_share": "Forest loss, share of 2000 cover",
    "forest_remaining_share": "Tree cover not yet lost since 2000", "forest_cover_2000_share": "Tree cover share in 2000",
    "pa_share": "Share in protected areas", "pa_band_share": "Share within 10 km of protected areas",
    "is_city": "City (kota)", "quarter_of_year": "Quarter of the year"}
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.axisbelow": True})

if __name__ == "__main__":
    panel = load_panel()
    dev = panel[panel["year"] < TEST_START]
    model = joblib.load("models/final.joblib")
    shap = pd.DataFrame(model.predict(dev[FEATURES], pred_contrib=True)[:, :-1], columns=FEATURES)
    weight = shap.abs().mean().sort_values()

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh([LABELS[f] for f in weight.index], weight, height=0.65,
            color=[ORANGE if f in HISTORY else BLUE for f in weight.index])
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.tick_params(axis="y", colors=INK)
    ax.grid(axis="x", color=GRID)
    ax.set_xlim(0, weight.max() * 1.08)
    ax.set_xlabel("Average size of effect on the prediction (mean absolute SHAP value)")
    ax.set_title("What the final model relies on", loc="left", fontsize=12, fontweight="bold")
    for color, name in [(BLUE, "Environment and geography"), (ORANGE, "Conflict history")]:
        ax.bar(0, 0, color=color, label=name)
    ax.legend(frameon=False, loc="lower right")
    fig.savefig(FIG / "shap_importance.png", dpi=160, bbox_inches="tight", facecolor="white")

    top = weight.index[::-1][:4]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharey=True)
    for ax, f in zip(axes.flat, top):
        ax.scatter(dev[f], shap[f], s=9, alpha=0.25, color=BLUE, linewidths=0)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        if dev[f].min() >= 0 and dev[f].max() > 1000:
            ax.set_xscale("symlog", linthresh=max(1, np.percentile(dev[f].dropna(), 5)))
            ax.set_xlim(0, dev[f].max() * 1.3)
        ax.set_xlabel(LABELS[f])
        ax.grid(axis="y", color=GRID)
    for ax in axes[:, 0]:
        ax.set_ylabel("Effect on risk (SHAP)")
    fig.suptitle("How the four strongest features move the prediction", x=0.07, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "shap_top_features.png", dpi=160, bbox_inches="tight", facecolor="white")
    print("Mean absolute SHAP value:\n" + weight[::-1].round(3).to_string())
    print(f"Conflict history holds {weight[HISTORY].sum() / weight.sum():.0%} of the total")

    # Test events, ranked within their quarter (1 = highest risk of 151).
    pred = pd.read_parquet("reports/test_predictions.parquet")
    for col, name in [("model", "model_rank"), ("ev_hist_rate", "baseline_rank")]:
        pred[name] = pred.groupby("quarter")[col].rank(ascending=False, method="average")
    ev = pd.read_csv("data/processed/events.csv", parse_dates=["incident_date"])
    ev["quarter"] = ev["incident_date"].dt.to_period("Q").astype(str)
    info = ev.groupby(["GID_2", "quarter"]).agg(species=("species", lambda s: "|".join(sorted(set(s)))),
                                                urls=("urls", " ".join)).reset_index()
    hits = pred[pred["y"] == 1].merge(info, on=["GID_2", "quarter"], how="left")
    hits["known_history"] = hits["ev_hist_rate"] > 0
    hits = hits.sort_values("model_rank")
    hits.to_csv("reports/test_events_ranked.csv", index=False)
    print(f"\nThe {len(hits)} test events by rank (1 is highest risk, 151 lowest):")
    print(hits[["quarter", "NAME_2", "NAME_1", "species", "model_rank", "baseline_rank", "known_history"]]
          .to_string(index=False, float_format="%.0f"))
    print("\nMedian rank by known history:")
    print(hits.groupby("known_history")[["model_rank", "baseline_rank"]].agg(["size", "median"]).to_string())
