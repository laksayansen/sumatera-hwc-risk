"""Label checkpoint: are there enough positive regency-months to model monthly risk?

Applies the rule set in docs/decisions.md before any counts were seen:
  250 or more positive regency-months  -> model at regency-month level
  120 to 249                           -> switch the panel to regency-quarters
  under 120                            -> pivot to the fallback project
Writes reports/checkpoint.json.

  python src/label/checkpoint.py
"""
import json
from pathlib import Path

import pandas as pd

ev = pd.read_csv("data/processed/events.csv", parse_dates=["incident_date"])
n_all = len(ev)
ev = ev[(ev["incident_date"] >= "2015-01-01") & (ev["incident_date"] <= "2025-12-31")]
ev["month"] = ev["incident_date"].dt.to_period("M")
ev["quarter"] = ev["incident_date"].dt.to_period("Q")

pos_month = ev[["GID_2", "month"]].drop_duplicates()
pos_quarter = ev[["GID_2", "quarter"]].drop_duplicates()
n_m, n_q = len(pos_month), len(pos_quarter)
if n_m >= 250:
    decision = "go: regency-month"
elif n_m >= 120:
    decision = "go: switch to regency-quarter"
else:
    decision = "pivot to the fallback project"

bengkulu = ev[ev["NAME_1"].str.lower().str.contains("bengkulu")]
report = {
    "unique_events_all_years": n_all,
    "unique_events_2015_2025": len(ev),
    "positive_regency_months": n_m,
    "positive_regency_quarters": n_q,
    "regencies_with_events": int(ev["GID_2"].nunique()),
    "decision": decision,
    "bengkulu_events": len(bengkulu),
    "bengkulu_positive_regency_months": int(bengkulu[["GID_2", "month"]].drop_duplicates().shape[0]),
    "by_province": ev["NAME_1"].value_counts().to_dict(),
    "by_species": ev["species"].value_counts().to_dict(),
    "by_year": {str(k): int(v) for k, v in ev["incident_date"].dt.year.value_counts().sort_index().items()},
    "articles_per_event": round(float(ev["n_articles"].mean()), 2),
}
Path("reports").mkdir(exist_ok=True)
Path("reports/checkpoint.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
