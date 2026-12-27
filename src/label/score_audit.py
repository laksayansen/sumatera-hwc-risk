"""Score the hand check: share of sampled events that are right, with a 95% Wilson interval.

An event is right when is_event, species_ok, regency_ok and quarter_ok are all y.

  python src/label/score_audit.py
"""
import json
from math import sqrt
from pathlib import Path

import pandas as pd

CHECKS = ["is_event", "species_ok", "regency_ok", "quarter_ok"]
KEEP = ["audit_id", "url", "event_type", "species", "NAME_1", "NAME_2", "incident_date"]


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0.0, mid - half), 3), round(min(1.0, mid + half), 3)


if __name__ == "__main__":
    s = pd.read_csv("data/interim/audit_sheet.csv", dtype=str).fillna("")
    for c in CHECKS:
        s[c] = s[c].str.strip().str.lower()
    # Once is_event is n, the other checks do not apply and may be left blank.
    not_event = s["is_event"] == "n"
    bad = ~s["is_event"].isin(["y", "n"]) | (~not_event & ~s[CHECKS].isin(["y", "n"]).all(axis=1))
    if bad.any():
        raise SystemExit("Fill in y or n for: " + ", ".join(s.loc[bad, "audit_id"]))
    s["correct"] = (s[CHECKS] == "y").all(axis=1)
    k, n = int(s["correct"].sum()), len(s)
    rep = {"n": n, "correct": k, "precision": round(k / n, 3), "ci95": wilson(k, n),
           "is_event_only": round(float((s["is_event"] == "y").mean()), 3),
           "failed_checks": {c: int((s[c] == "n").sum()) for c in CHECKS}}
    s[KEEP + CHECKS + ["correct", "note"]].to_csv("labels/audit_results.csv", index=False)
    Path("reports/audit_precision.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))
    wrong = s.loc[~s["correct"], ["audit_id", "species", "NAME_2", "incident_date"] + CHECKS + ["note"]]
    if len(wrong):
        print("\nEvents marked wrong:\n" + wrong.to_string(index=False))
