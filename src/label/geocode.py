"""Attach each extracted event to a GADM regency (GID_2).

Events come from prompt-v3 extractions of candidate articles and pass the same scope rules as the
labels (four species, six event types, Sumatra). Names are matched within the event's province,
cities only to cities and regencies only to regencies. Events that do not match are listed in
labels/geocode_unmatched.csv: fill in GID_2 (or DROP), copy the rows into
labels/geocode_manual.csv, and run again.

  python src/label/geocode.py
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
from rapidfuzz import fuzz, process

from config import PROMPT_VERSION
from places import SUMATRA, norm_province, norm_regency

GADM = "data/raw/gadm41_IDN.gpkg"
MANUAL = Path("labels/geocode_manual.csv")
UNMATCHED = Path("labels/geocode_unmatched.csv")
LOOKUP = Path("data/interim/regencies_sumatra.csv")   # GID_2 lookup table, not committed (GADM licence)
OUT = Path("data/interim/events_geocoded.csv")
KEY = ["kabupaten_raw", "kecamatan_raw", "desa_raw", "province_raw"]
TYPES = {"human_attack", "animal_harmed", "livestock", "property_damage", "crop_damage",
         "incursion_response"}
SPECIES = {"tiger", "elephant", "crocodile", "sun_bear"}
CUTOFF = 85

# Common abbreviations in Sumatran news. Used only for geocoding, so the evaluator is unchanged.
REGENCY_ALIASES = {
    "abdya": "acehbaratdaya", "agara": "acehtenggara", "inhu": "indragirihulu",
    "inhil": "indragirihilir", "kuansing": "kuantansingingi", "madina": "mandailingnatal",
    "tapsel": "tapanuliselatan", "tapteng": "tapanulitengah", "taput": "tapanuliutara",
    "labura": "labuhanbatuutara", "labusel": "labuhanbatuselatan", "palas": "padanglawas",
    "paluta": "padanglawasutara", "pasbar": "pasamanbarat", "oki": "ogankomeringilir",
    "oku": "ogankomeringulu", "okutimur": "ogankomeringulutimur",
    "okuselatan": "ogankomeringuluselatan", "muba": "musibanyuasin", "mura": "musirawas",
    "muratara": "musirawasutara", "pali": "penukalabablematangilir",
    "tanjabbar": "tanjungjabungbarat", "tanjabtim": "tanjungjabungtimur",
    "lambar": "lampungbarat", "lamtim": "lampungtimur", "lamsel": "lampungselatan",
    "lamteng": "lampungtengah", "lampura": "lampungutara", "tuba": "tulangbawang",
    "tubaba": "tulangbawangbarat", "pesibar": "pesisirbarat",
}


def key_of(values) -> tuple:
    return tuple(str(v).strip().lower() if isinstance(v, str) and v.strip() else "" for v in values)


def level2_layer(path: str) -> str:
    layers = [row[0] for row in pyogrio.list_layers(path)]
    hits = [name for name in layers if name.upper().endswith("_2")]
    if not hits:
        raise SystemExit(f"No level-2 layer in {path}. Layers found: {layers}")
    return hits[0]


def load_regencies() -> pd.DataFrame:
    adm2 = gpd.read_file(GADM, layer=level2_layer(GADM))
    adm2["prov"] = adm2["NAME_1"].map(norm_province)
    adm2 = adm2[adm2["prov"].isin(SUMATRA)].copy()
    adm2["is_city"] = adm2["TYPE_2"].astype(str).str.lower().str.contains("kota|city")
    adm2["name"] = adm2["NAME_2"].map(lambda n: norm_regency(n)[0])
    regs = pd.DataFrame(adm2[["GID_2", "NAME_1", "NAME_2", "TYPE_2", "prov", "name", "is_city"]])
    LOOKUP.parent.mkdir(parents=True, exist_ok=True)
    regs.sort_values(["NAME_1", "NAME_2"])[["GID_2", "NAME_1", "NAME_2", "TYPE_2"]].to_csv(LOOKUP, index=False)
    return regs


def load_events() -> pd.DataFrame:
    with open("data/interim/candidates.jsonl") as f:
        candidates = {json.loads(line)["url"] for line in f}
    latest = {}
    with open("data/interim/llm_cache.jsonl") as f:
        for line in f:
            rec = json.loads(line)
            if rec["prompt_version"] == PROMPT_VERSION and rec["url"] in candidates and rec["parsed"]:
                latest[rec["url"]] = rec["parsed"]
    rows = []
    for url, parsed in latest.items():
        if parsed.get("aggregate_only"):
            continue
        for e in parsed.get("events") or []:
            if (e.get("event_type") in TYPES and e.get("species") in SPECIES
                    and norm_province(e.get("province")) in SUMATRA):
                rows.append({"url": url, "event_type": e["event_type"], "species": e["species"],
                             "kabupaten_raw": e.get("kabupaten"), "kecamatan_raw": e.get("kecamatan"),
                             "desa_raw": e.get("desa"), "province_raw": e.get("province"),
                             "incident_date": e.get("incident_date"),
                             "date_precision": e.get("date_precision"),
                             "evidence": e.get("evidence")})
    return pd.DataFrame(rows)


def load_manual() -> dict:
    if not MANUAL.exists():
        return {}
    m = pd.read_csv(MANUAL, dtype=str).fillna("")
    m = m[m["GID_2"].str.strip() != ""]
    return {key_of(r[KEY]): r["GID_2"].strip() for _, r in m.iterrows()}


def match(ev, regs, manual):
    k = key_of(ev[KEY])
    if k in manual:
        return manual[k], "manual"
    name, is_city = norm_regency(ev["kabupaten_raw"])
    name = REGENCY_ALIASES.get(name, name)
    if not name:
        return None, "no_kabupaten"
    pool = regs[regs["prov"] == norm_province(ev["province_raw"])]
    same_type = pool[pool["is_city"] == is_city]
    pool = same_type if len(same_type) else pool
    hit = process.extractOne(name, pool["name"].tolist(), scorer=fuzz.ratio, score_cutoff=CUTOFF)
    if not hit:
        return None, "no_match"
    return pool.iloc[hit[2]]["GID_2"], f"fuzzy_{int(hit[1])}"


def main():
    regs = load_regencies()
    print(f"{len(regs)} Sumatran regencies in GADM")
    print(regs.groupby("NAME_1").size().to_string())
    events = load_events()
    manual = load_manual()
    res = events.apply(lambda ev: match(ev, regs, manual), axis=1, result_type="expand")
    events["GID_2"], events["match_method"] = res[0], res[1]
    events = events.merge(regs[["GID_2", "NAME_1", "NAME_2"]], on="GID_2", how="left")

    dropped = events["GID_2"] == "DROP"
    matched = events["GID_2"].notna() & ~dropped & events["NAME_2"].notna()
    bad_manual = events["GID_2"].notna() & ~dropped & events["NAME_2"].isna()
    events[matched].to_csv(OUT, index=False)

    todo = events[~matched & ~dropped].copy()
    todo["GID_2"] = ""
    todo[KEY + ["GID_2", "match_method", "url", "evidence"]].drop_duplicates(KEY).to_csv(UNMATCHED, index=False)

    method = events["match_method"].str.replace(r"_\d+$", "", regex=True)
    print("\nMatch methods:", method.value_counts().to_dict())
    print(f"{matched.sum()} of {len(events)} events geocoded, {dropped.sum()} dropped by hand, "
          f"{len(todo)} still unmatched ({todo[KEY].drop_duplicates().shape[0]} distinct names) "
          f"in {UNMATCHED}")
    if bad_manual.any():
        print("WARNING: these manual GID_2 values are not Sumatran regencies in GADM:",
              sorted(events.loc[bad_manual, "GID_2"].unique()))
    low = events[matched & events["match_method"].str.match(r"fuzzy_(8[5-9]|9\d)$")]
    if len(low):
        print("\nFuzzy matches below 100, check these look right:")
        print(low[["kabupaten_raw", "province_raw", "NAME_2", "NAME_1", "match_method"]]
              .drop_duplicates().to_string(index=False))


if __name__ == "__main__":
    main()
