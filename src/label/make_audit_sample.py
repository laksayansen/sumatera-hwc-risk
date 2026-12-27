"""Draw a random sample of extracted events for a hand check (docs/decisions.md #14).

Samples 40 geocoded events dated 2015 to 2025 with a fixed seed. The sheet holds the model's
evidence text, so it stays in data/interim and is not committed.

  python src/label/make_audit_sample.py
"""
from pathlib import Path

import pandas as pd

SEED, N = 42, 40
SHEET = Path("data/interim/audit_sheet.csv")
SHOW = ["url", "event_type", "species", "NAME_1", "NAME_2", "kecamatan_raw", "desa_raw",
        "incident_date", "date_precision", "evidence"]
CHECKS = ["is_event", "species_ok", "regency_ok", "quarter_ok"]

if __name__ == "__main__":
    if SHEET.exists():
        raise SystemExit(f"{SHEET} already exists. Delete it only if you have not started checking.")
    ev = pd.read_csv("data/interim/events_geocoded.csv")
    date = pd.to_datetime(ev["incident_date"], errors="coerce")
    ev = ev[date.between("2015-01-01", "2025-12-31")]
    ev = ev.sort_values(["url", "incident_date", "species", "event_type", "GID_2"], kind="stable")
    s = ev.sample(n=N, random_state=SEED)[SHOW].reset_index(drop=True)
    s.insert(0, "audit_id", [f"A{i:02d}" for i in range(1, N + 1)])
    for c in CHECKS + ["note"]:
        s[c] = ""
    s.to_csv(SHEET, index=False)
    print(f"Sampled {N} of {len(ev)} events from {s['url'].nunique()} articles into {SHEET}")
