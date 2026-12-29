# Sumatra Human-Wildlife Conflict Risk Model

Tigers, elephants, sun bears and crocodiles come into conflict with people across Sumatra, but
there is no open dataset that records where and when. This project builds one from Indonesian
news, then tests whether forest loss, fires and protected areas can predict which regencies will
report a conflict in the next quarter. Bengkulu, my home province, is the case study.

**[Explore the interactive map: The Neglected Island](https://laksayansen.github.io/sumatera-hwc-risk/)**

## Findings

- **A new dataset.** 246 unique conflict events extracted from 1,851 news articles with an LLM,
  238 of them from 2015 to 2025. In a hand check of 40 random events, 38 were correct (95%
  interval 84% to 99%).
- **A simple baseline is hard to beat.** Ranking regencies by their past conflict rate did as well
  as a gradient boosting model on the 2024 to 2025 test years.
- **The model does not transfer.** In a province it never trained on, it ranked risk no better than
  regency size alone.

![Reported conflict events by year](reports/figures/events_by_year.png)

## Results

The test years were scored once, after the model and the rule for choosing it had been committed.
Watching 10 of 151 regencies at random would catch about 7% of events.

| Test, 2024 to 2025 | PR-AUC (95% interval) | Caught watching 10 regencies | Caught watching 20 |
| --- | --- | --- | --- |
| Past conflict rate (baseline) | 0.067 (0.030 to 0.139) | 30% | 53% |
| LightGBM | 0.057 (0.029 to 0.118) | 15% | 42% |
| Random guessing | 0.022 | 7% | 13% |

Both rankings beat chance. The PR-AUC gap between them is within the uncertainty of a test set with
26 positive rows (difference -0.011, 95% interval -0.043 to 0.014).

| Validation, 2019 to 2023 | Mean PR-AUC |
| --- | --- |
| LightGBM, province seen in training | 0.169 |
| Past conflict rate | 0.148 |
| Regency size alone | 0.125 |
| LightGBM, province held out | 0.119 |

**Where the model failed.** All five crocodile events in the test years ranked 50th or lower out of
151, because the features describe forests and not rivers or coasts. The model also gave conflict
history only 8% of its total weight, while the baseline relies on it entirely.

![What the final model relies on](reports/figures/shap_importance.png)

SHAP values show what the model uses. They do not show what causes conflict.

## Where conflict is reported

![Reported events by regency](reports/figures/events_map.png)

Ten regencies hold 43% of all events, led by Langkat and Aceh Timur. In Bengkulu, all
events from 2015 to 2025 were in Seluma and Mukomuko.

![Event rate by protected-area share](reports/figures/rate_by_protected_area.png)

Regencies with some land in or near protected areas report events far more often than those with
almost none. Part of this gap may reflect regency size.

## How it works

```mermaid
flowchart LR
  A[2,981 Mongabay Indonesia articles] --> B[Keyword filter, 1,851 candidates]
  B --> C[LLM extraction, 414 reports]
  C --> D[Geocoding and merging, 246 events]
  D --> E[Regency-quarter panel, 6,644 rows]
  F[Forest loss, fires, protected areas] --> E
  E --> G[Model selection, 2019 to 2023]
  G --> H[One test, 2024 to 2025]
```

1. **Collect.** Articles come from Mongabay Indonesia's public API.
2. **Extract.** Claude Haiku 5.5 reads each article using a written [codebook](labels/codebook.md)
   and returns species, event type, place and date. The full run cost US$1.62.
3. **Merge.** Reports of the same species in the same regency within 14 days become one event.
4. **Build features.** Each row is one regency in one quarter from 2015 to 2025. About 3% of rows
   have an event.
5. **Model.** Each year from 2019 to 2023 is predicted using only earlier years. The best of five
   candidates is then tested once.

### Preventing leakage

- 31% of events were first reported in a later quarter than they happened. An event enters a
  regency's history only after it was reported.
- Forest loss is used only after its usual publication date.
- The modeling plan, selection rule and transfer check were committed before they were run on real
  labels. All major choices are in the [decisions log](docs/decisions.md).

## Label quality

| Check | Result |
| --- | --- |
| Audit of 40 random events from the full run | 95% precision (95% interval 84% to 99%) |
| 100 development articles, used to write the prompt | precision 0.82, recall 1.00 |
| 20 holdout articles, scored once | precision 0.33, recall 0.50 |

The holdout holds only 2 articles with events, so its score says little either way. The audit is the
main measure of quality. It measures precision, not how many events the pipeline missed.

## Limitations

- **Reported conflict is not all conflict.** The labels come from one outlet, so places and events
  that Mongabay does not cover are missing.
- **There are few events.** 202 positive rows in total and 26 in the test years make every score
  uncertain.
- **Recent years are incomplete.** Some events from 2025 have probably not been reported yet.
- **One person labeled the data.** An AI assistant helped apply the codebook to some rows, as noted
  in the decisions log.
- **This is not an operational warning system.** It should not be used to direct patrols without
  local knowledge and official records.

## Reproduce

Python 3.12. Model selection and testing need only files in this repository.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt
python src/model/train.py            # model selection
python src/model/transfer.py         # held-out provinces
```

`reports/test_results.json` holds the one test run, so `train.py --final` will not overwrite it.
Move that file aside to reproduce the test.

Rebuilding the features also needs four free downloads in `data/raw/`.

| Source | Used for |
| --- | --- |
| [GADM 4.1](https://gadm.org) | Regency boundaries |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov), VIIRS S-NPP | Fire hotspots |
| [Global Forest Watch](https://www.globalforestwatch.org) | Tree cover loss |
| [Protected Planet](https://www.protectedplanet.net), December 2026 | Protected areas |

Then run `build_panel.py`, `fire.py`, `forest.py`, `protected.py` and `assemble.py` in
`src/features/`.

| Folder | Contents |
| --- | --- |
| `data/processed/` | The event dataset (`events.csv`) and the modeling table (`panel.parquet`) |
| `labels/` | Codebook, hand labels and audit results |
| `src/` | Collection, labeling, features and modeling code |
| `reports/` | Scores and figures |
| `docs/` | The website, and `decisions.md` with every major choice, its reason and date |

## Data and ethics

Mongabay Indonesia publishes under CC BY-ND 4.0. This repository shares article links and extracted
facts, never article text or victims' names. Raw GADM and Protected Planet files are not included
because their terms do not allow redistribution.

The website map uses [geoBoundaries](https://www.geoboundaries.org) (Statistics Indonesia, World Food
Programme and OCHA, 2020), CC BY 3.0 IGO, simplified.

UNEP-WCMC and IUCN (2026), Protected Planet: The World Database on Protected and Conserved Areas
(WDPCA) [On-line], December 2026, Cambridge, UK. www.protectedplanet.net

I used Claude, an AI assistant, to help write code and review my work.

## Author

Laksa Fadhil Yansen, Applied Statistics and CCIT, University of Toronto Mississauga
[GitHub](https://github.com/laksayansen)
