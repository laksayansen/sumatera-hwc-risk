# Decisions log

## 1. Unit of analysis and scope (2026-10-30)
**Decision.** One row per regency (kabupaten/kota) per month, January 2015 to December 2025,
covering all ten Sumatran provinces, with Bengkulu as the case study.
**Why.** Bengkulu alone records too few conflict events to train a model, especially for tigers.
Sumatra-wide data gives enough positive examples while keeping the Bengkulu focus.
**Revisit if.** The Nov 7 checkpoint shows fewer than 250 positive regency-months.

## 2. Python 3.12 from python.org (2026-10-30)
**Decision.** Use the python.org 3.12 installer (3.12.9) for the project environment.
**Why.** Python 3.10 reaches end of life in October 2026, and current pandas and NumPy need 3.11 or later.
The Homebrew 3.12 build failed on macOS 26.2 because of a libexpat version mismatch.
**Exact versions.** Pinned in requirements-lock.txt.

## 3. Fire data from one sensor only (2026-10-30)
**Decision.** Use only VIIRS S-NPP hotspots for every year.
**Why.** Adding NOAA-20 from 2020 onward would create an artificial jump in fire counts
that the model could mistake for a real trend.

## 4. Compressed schedule after a midterm pause (2026-11-08)
**Decision.** Paused Oct 31 to Nov 7 for midterms. Kept the Nov 30 finish by compressing
each phase and moving the label checkpoint to Nov 15.
**Cost.** Optional extras (second labeler, Mongabay as a second source, rainfall feature)
are dropped unless the project gets ahead of schedule.

## 5. Antara cannot be crawled (2026-11-08)
**Finding.** Antara article pages state that taking content, crawling, or automated indexing
for AI is prohibited without written permission from ANTARA.
**Decision.** Do not crawl Antara or send its articles to an LLM. Find a label source whose
terms permit this use, and request permission from Antara in parallel.

## 6. Mongabay Indonesia as the label source (2026-11-08)
**Decision.** Collect conflict events from mongabay.co.id through its public WordPress API.
**Why.** Articles are published under CC BY-ND 4.0 (screenshot in docs/), and robots.txt
sets no restrictions. The project publishes only extracted facts and article URLs,
never article text or edited versions.
**Benchmark.** The NTU human-tiger interaction dataset for Riau (2010 to 2020) will be
used to estimate recall, not for training.
**Risk.** Mongabay publishes fewer incident reports than Antara, so the Nov 15 checkpoint
may require switching to regency-quarters.

## 7. Gold set of 100 articles (2026-11-10)
**Decision.** Hand-label 100 articles (80 candidates, 20 rejects) instead of the planned 150.
**Why.** Mongabay articles are long features that take about 3 minutes each to label,
so 150 would take over 7 hours. 100 still supports precision and recall estimates,
with 20 articles held out for one final score.
**Cost.** Wider uncertainty on the extraction scores, which will be reported as such.

## 8. Fresh holdout set (2026-11-10)
**Problem.** make_gold_sample.py placed the 20 holdout rows at the top of the sheet, so they
were labeled first and reviewed with a second reader while codebook rules were being written.
Rules learned from them would make the holdout extraction score optimistic.
**Decision.** Moved those 20 rows to dev and drew 20 fresh holdout articles (16 candidates,
4 rejects, seed 2026) with refresh_holdout.py. The fresh rows are labeled by me alone and
never used to write or change codebook rules or the extraction prompt.
**Cost.** About one more hour of labeling.

## 9. How label agreement is reported (2026-11-10)
**Finding.** Dev labels were finalized after reading a second reader's review, so their
agreement with that reader is post-adjudication.
**Decision.** Report the dev set as adjudicated labels, not as an inter-rater reliability
score. The 20 holdout articles were labeled by me alone and are used only for the final
extraction score.`

## 10. Correcting dev labels found wrong during error analysis (2026-11-16)
**Finding.** The prompt v1 error analysis showed two dev labels broke the codebook. The Tebo
article (2023-05-24) describes elephants destroying huts on 6 and 7 Nov 2022 but was labeled 0
from its title. The Pasaman Barat dam tiger (2024-03-23) does not meet incursion_response.
**Decision.** Correct a dev label when error analysis shows it breaks the codebook, apply the
change with a committed script (fix_dev_labels_2026_11_16.py), and re-score the previous
prompt on the corrected labels so label fixes and prompt changes are measured separately.
Holdout labels are never changed.
**Limitation.** Only articles where the model disagreed were re-examined, so an error shared
by me and the model would not be found.

## 11. Pasaman Barat label restored (2026-11-17)
**Finding.** The 2026-11-16 correction (decision #10) relied on an incomplete reading of the
Pasaman Barat article. The article says the tiger was still roaming around settlements after
leaving the dam channel, a team checked residents' track reports near Pinaga Aur Kuning, and
BKSDA told residents to limit field work. That meets incursion_response.
**Decision.** Restored the original label with fix_dev_labels_2026_11_17.py and revised the
infrastructure rule (codebook v4). From now on, a label is changed only after reading the full
passage in the article itself, not a summary of it.

## 12. Prompt v3 is the final extraction prompt (2026-11-17)
**Decision.** Stop prompt changes at v3, as planned (at most three versions). With 14 event
articles in dev, a one-article difference between v1 and v2 is within run-to-run variation.
**Rule, written before seeing any v3 result.** Run v3 on dev twice. If the main v3 run has no
failed extractions and a dev F1 of at least 0.85, score the holdout once with v3 and use v3 for
the full run. Otherwise fix only bugs (failed calls, parsing), never rules, and leave the
holdout untouched until that is done.
**Settings.** Claude Haiku 5.5, max_tokens 16,000, no sampling parameters (the model does not
take them), up to 15,000 characters of body text plus photo captions.

## 13. Revised schedule after the fall term (2026-12-17)
**Decision.** Paused Nov 17 to Dec 16 for the end of term. The new finish date is Jan 10, 2027,
at about 12 hours a week alongside internship applications. The label checkpoint moves to Dec 21.
**Cost.** Optional extras (second labeler, second news source, rainfall feature) stay dropped.
The independent-agreement mini-test (decision #9) is dropped unless the project finishes early.

## 14. Measuring extraction precision on the full run (2026-12-17)
**Finding.** The holdout holds only 2 event articles, so its score (F1 0.4) cannot estimate
precision or recall with confidence, and the dev score (F1 0.903) is optimistic because dev
was used to write the prompt and to correct labels.
**Decision.** After the full run, hand-check a random sample of 40 extracted events (fixed
seed) against their articles using the codebook, and report the audited precision with a 95%
interval as the main measure of label quality. Audit results are never used to change the
prompt. Confirmed false events found in the audit are removed from the training labels, and
the README reports both the audited precision and that removal.
**Limitation.** The audit measures precision only. Recall is reported from the dev and
holdout scores and the keyword-filter estimate.

## 15. Label checkpoint rule (2026-12-27)
**Rule.** Count regency-months from 2015 to 2025 with at least one event. With 250 or more, model
at regency-month level. With 120 to 249, switch the panel to regency-quarters. Under 120, pivot
to the fallback project.
**Timing.** The rule was committed in src/label/checkpoint.py on 2026-12-17 (9be3d0e) and is
written up here before the checkpoint is run.

## 16. Regency boundaries and hand-geocoded events (2026-12-27)
**Decision.** Use GADM 4.1 regencies. Events in regencies missing from GADM go to the parent
regency (Musi Rawas Utara to Musi Rawas, Pesisir Barat to Lampung Barat). Events with no regency
in the extraction are placed by their kecamatan, desa, or plantation district.
**Exclusion.** GADM lists Danau (IDN.30.3_1) and Lake Toba (IDN.32.14_1) as level-2 units. They
are treated as lakes and left out of the panel, which leaves 151 units.
**Limitation.** Conflict in a split-off regency is counted under its parent.

## 17. Checkpoint result, panel switches to quarters (2026-12-27)
**Result.** 239 unique events from 2015 to 2025 give 235 positive regency-months and 203 positive
regency-quarters, in 63 regencies.
**Decision.** Following decision #15, the panel is regency by quarter, with 151 regencies and 44
quarters (6,644 rows, 3.1% positive). The monthly count was 15 short of the threshold, and the
rule is applied as written.
**Limitation.** 2024 and 2025 hold 31 events, so test metrics are reported with intervals.
Bengkulu has 9 events and is a case study, not a separate evaluation.

## 18. How the precision audit is scored (2026-12-27)
**Rule, written before the sample is drawn.** Sample 40 geocoded events dated 2015 to 2025 with
seed 42. An event is correct when the article, read against codebook v4, describes an in-scope
event with the right species, regency, and quarter. A wrong event type is noted but does not
count as an error, because the target is any event.

## 19. Audit result and removals (2026-12-27)
**Result.** 38 of 40 sampled events were correct, a precision of 0.95 (95% Wilson interval 0.835
to 0.986). Both errors were elephant snare reports whose articles do not place the snaring on a
farm or link it to conflict. Species, regency, and quarter were right for all 38 real events.
**Decision.** Remove both reports. The Aceh Timur incident (A07) is removed entirely, because its
only other article has the same problem (labels/excluded_reports.csv). The Langkat incident (A05)
stays, because a 2025 article places the snaring inside an oil palm plantation.
**Effect.** 246 unique events, 234 positive regency-months, and 202 positive regency-quarters.
The checkpoint decision (#17) does not change.
**Limitation.** One person did the audit, with an AI assistant helping to apply the codebook to
six rows (A04, A05, A07, A20, A27, A32). A32 was borderline. Only sampled events were checked, so
similar errors remain in the rest of the data. The audit measures precision, not recall.

## 20. Conflict history uses report dates (2026-12-27)
**Finding.** 74 of the 238 events from 2015 to 2025 (31%) were first reported in a later quarter
than they happened. Using them in the history right away would leak future information.
**Decision.** An event enters a regency's history only from the quarter after the earliest
article that reports it. The target still uses the date the event happened.
**Also.** Fire lags that would need data from before January 2015 are left missing, not zero.

## 21. Forest and protected-area features (2026-12-27)
**Forest loss.** Global Forest Watch, 30% canopy threshold. A year's loss is published around
April of the next year, so quarters 1 and 2 use the loss of two years before, and quarters 3 and
4 use the loss of the year before.
**Protected areas.** WDPA, December 2026, terrestrial and coastal areas with a national
designation. International labels are left out because they mostly repeat national areas, and
biosphere reserves add large zones where people live and farm.
**Limitation.** Protected areas are treated as fixed over the whole period. The forest figures
are today's version of past years, which may differ from what was published at the time.

## 22. Modeling plan (2026-12-27)
**Written before any model was run on the real target.**
**Validation.** Predict each year from 2019 to 2023 using only earlier years. The headline metric
is PR-AUC averaged over the five years, with recall at 10 and 20 regencies per quarter beside it.
One validation year has too few events (18 positives in 2023) to choose a model reliably.
**Candidates.** Logistic regression, and LightGBM with 7 or 15 leaves and 100 or 300 rounds. The
baseline ranks regencies by their past event rate.
**Rule.** The candidate with the highest mean PR-AUC is chosen, even if it does not beat the
baseline. No further tuning. The chosen model is also run with history features only and with
environment features only, to show what each group adds. These runs do not affect the choice.
**Test.** The chosen model is refit on 2015 to 2023 and scored once on 2024 to 2025, with 95%
intervals from resampling whole regencies, including the difference from the baseline.
**Limitation.** The test years hold 26 positive regency-quarters, so the intervals will be wide.
Recent events may still be unreported, which affects 2025 most.

## 23. Model selected (2026-12-27)
**Result.** Mean PR-AUC over 2019 to 2023: LightGBM with 7 leaves and 300 rounds 0.169, the
other LightGBM settings 0.159 to 0.163, logistic regression 0.138, past event rate baseline
0.148. The share of positive rows is 0.037.
**Decision.** Following decision #22, lgbm_7x300 is the model scored on the test years.
**Caution.** The gain over the baseline is small. The model is ahead in 3 of 5 years, and the
baseline has slightly higher recall at 10 (0.287 against 0.264) and at 20 (0.476 against 0.449).
Picking the best of five candidates also makes the validation score a little optimistic.

## 24. Test result (2026-12-27)
**Result.** Scored once on 2024 to 2025 (1,208 rows, 26 positive, base rate 0.022). PR-AUC was
0.057 for lgbm_7x300 (95% interval 0.029 to 0.118) and 0.067 for the past event rate baseline
(0.030 to 0.139). The difference was -0.011 (-0.043 to 0.014). Recall at 10 was 0.154 against
0.296, and recall at 20 was 0.423 against 0.527.
**Conclusion.** The model did not beat the baseline. Both rank risk better than chance, and the
PR-AUC difference between them is within the uncertainty of a small test set.
**Decision.** This is the reported result. The model is not changed after seeing it.

## 25. Transfer check plan (2026-12-27)
**Written before running it on real labels.** Hold out each province in turn, train on the other
provinces in earlier years, and score 2019 to 2023 with the same metrics. Compare the chosen
model with the province seen and held out, an environment-only version, the past event rate, and
regency size alone. The size comparison shows whether the model learned more than "big regencies
report more events". This describes the model and does not change the choice.

## 26. Transfer check result (2026-12-27)
**Result.** Mean PR-AUC over 2019 to 2023 was 0.169 with the province seen in training, 0.119
with it held out, and 0.112 with environment features only and the province held out. The past
event rate scored 0.148 and regency size alone 0.125.
**Conclusion.** The model does not transfer reliably. In a province it has not seen, it ranks
risk better than chance but no better than regency size.
**Caution.** Province scores rest on 5 to 28 positives each. The high Bengkulu score (0.413 held
out) comes from 5 positive quarters in Seluma and Mukomuko and is not reported as a finding.

## 27. License evidence added late (2026-12-27)
**Finding.** Decision #6 and the 2026-11-08 DEVLOG entry say a screenshot of Mongabay's license is
in docs/, but it was never committed.
**Fix.** Added two screenshots taken on 2026-12-27.
- mongabay_license.png is Mongabay's English license page, which names CC BY-ND 4.0
  (https://news.mongabay.com/copyright/creative-commons/).
- mongabay_faq.png is Mongabay Indonesia's FAQ, which allows sharing and using its articles with
  credit to Mongabay.co.id (https://mongabay.co.id/pertanyaan-paling-sering-diajukan/).

**Limitation.** The license page is on the English site and does not name Mongabay Indonesia. Both
show the terms on 2026-12-27, not on the date the articles were collected.

## 28. Website instead of a Streamlit dashboard (2026-12-29)
**Decision.** Present the results as a static website on GitHub Pages, served from docs/. It needs
no server, and the test-year rankings do not change.
**Boundaries.** The site uses geoBoundaries (Statistics Indonesia, WFP and OCHA, 2020, CC BY 3.0
IGO), because GADM shapes may not be redistributed. Lakes are left out, and three newer regencies
are merged into their parents, as in decision #16.
**Presentation.** The map opens on reported events, not on a risk ranking, and the page says it is
not a warning system. Dots are placed at random inside each regency, and the page says so.
