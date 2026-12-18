"""Summarize the full extraction run: coverage, failures, and the events that pass the scope rules.

  python src/label/summarize_extraction.py

Counts only extractions of candidate articles with the current prompt version, and applies the
same scope rules as the labels and the evaluator (four species, six event types, Sumatra).
Writes reports/extraction_summary_<version>.json.
"""
import json
from collections import Counter
from pathlib import Path

from config import PROMPT_VERSION
from places import SUMATRA, norm_province

TYPES = {"human_attack", "animal_harmed", "livestock", "property_damage", "crop_damage",
         "incursion_response"}
SPECIES = {"tiger", "elephant", "crocodile", "sun_bear"}
PRICE_IN, PRICE_OUT = 0.10, 0.50          # US$ per million tokens, Claude Haiku 5.5

with open("data/interim/candidates.jsonl") as f:
    candidates = {json.loads(line)["url"] for line in f}

ok, failed, tokens_in, tokens_out = {}, {}, 0, 0
with open("data/interim/llm_cache.jsonl") as f:
    for line in f:
        rec = json.loads(line)
        if rec["prompt_version"] != PROMPT_VERSION or rec["url"] not in candidates:
            continue
        tokens_in += rec.get("input_tokens") or 0
        tokens_out += rec.get("output_tokens") or 0
        if rec["parsed"] is not None:
            ok[rec["url"]] = rec["parsed"]
        else:
            failed[rec["url"]] = rec.get("error") or ""
failed = {u: e for u, e in failed.items() if u not in ok}
missing = candidates - set(ok) - set(failed)

events, dropped, aggregate_only, death_unknown = [], Counter(), 0, 0
for url, parsed in ok.items():
    if parsed.get("aggregate_only"):
        aggregate_only += 1
        continue
    death_unknown += len(parsed.get("death_unknown") or [])
    for e in parsed.get("events") or []:
        prov = norm_province(e.get("province"))
        if e.get("species") not in SPECIES:
            dropped["species_out_of_scope"] += 1
        elif e.get("event_type") not in TYPES:
            dropped["event_type_out_of_scope"] += 1
        elif prov not in SUMATRA:
            dropped["outside_sumatra"] += 1
        else:
            events.append({**e, "url": url, "prov": prov})

year = Counter(str(e.get("incident_date", ""))[:4] for e in events)
report = {
    "prompt_version": PROMPT_VERSION,
    "candidates": len(candidates),
    "extracted": len(ok),
    "failed": len(failed),
    "not_yet_extracted": len(missing),
    "articles_with_events": len({e["url"] for e in events}),
    "events_in_scope": len(events),
    "events_dropped_by_scope": dict(dropped),
    "aggregate_only_articles": aggregate_only,
    "death_unknown_listed": death_unknown,
    "events_without_kabupaten": sum(1 for e in events if not e.get("kabupaten")),
    "events_outside_2015_2025": sum(n for y, n in year.items() if not "2015" <= y <= "2025"),
    "by_province": dict(Counter(e["prov"] for e in events).most_common()),
    "by_species": dict(Counter(e.get("species") for e in events).most_common()),
    "by_event_type": dict(Counter(e.get("event_type") for e in events).most_common()),
    "by_year": dict(sorted(year.items())),
    "by_date_precision": dict(Counter(e.get("date_precision") for e in events).most_common()),
    "tokens_in": tokens_in, "tokens_out": tokens_out,
    "cost_usd": round(tokens_in / 1e6 * PRICE_IN + tokens_out / 1e6 * PRICE_OUT, 3),
}
Path("reports").mkdir(exist_ok=True)
Path(f"reports/extraction_summary_{PROMPT_VERSION}.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
if failed:
    print("\nFailed articles (rerun extract_llm.py to retry):")
    for u, err in list(failed.items())[:10]:
        print(" ", u, "|", err[:100])
