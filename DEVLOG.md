# Development log

## 2026-10-30 (1 h)
- Done. Created repo, opened accounts, submitted FIRMS archive request (VIIRS S-NPP, Indonesia, 2015 to 2025), set up Python 3.12 environment and folder structure, pinned package versions in requirements-lock.txt
- Problems. Homebrew python@3.12 could not create a working venv. Its pyexpat module was built against a newer libexpat than macOS 26.2 provides (missing symbol XML_SetAllocTrackerActivationThreshold), so platform.mac_ver() returned an empty string and pip crashed on startup. Fixed by switching to the python.org installer
- Problems. LightGBM failed to import because libomp was missing. Fixed with brew install libomp
- Problems. Rotated the Anthropic API key after a possible exposure; confirmed no key in git history
- Decisions. Python 3.12 from python.org (decisions.md #2); VIIRS S-NPP only for fire data (decisions.md #3)
- Next. Write the codebook, test the Antara crawler on one site and one tag

## 2026-11-08 (4 h)
- Done. Resumed after a midterm pause (Oct 31 to Nov 7) and compressed the schedule, moving the label checkpoint to Nov 15 (decisions.md #4)
- Done. Validated the FIRMS archive. It covers 2015-01 to 2025-12, all 132 months, VIIRS S-NPP collection 2 only, 2.38M detections. Sumatra spikes in 2015, 2019, and 2023 match known El Niño fire years
- Done. Wrote codebook v1 and tested it on real articles. Added rules for species scope (tiger, elephant, crocodile, sun bear only), conflict-linked animal harm, deaths with unknown cause (death_unknown, outside the main target), passing references, rescues with no threat, events outside Sumatra, and location taken from the event rather than the agency name
- Problem. Antara article pages prohibit crawling, content taking, and automated indexing for AI without written permission. Did not crawl Antara (decisions.md #5)
- Fix. Switched the label source to Mongabay Indonesia. Articles are published under CC BY-ND 4.0 (screenshot in docs/) and robots.txt is empty. Only extracted facts and URLs will be published (decisions.md #6)
- Done. Built a collector on Mongabay's public WordPress API instead of crawling pages
- Problem. The first full run failed on page 13 of 19 with a ChunkedEncodingError when the server cut a response short. No data was saved, because the script only wrote files at the end
- Fix. Added retries with exponential backoff (10, 20, 40, 80 seconds), a per-page cache in data/raw/mongabay_pages so interrupted runs resume, and smaller pages (50 articles instead of 100)
- Fix. Changed search terms to exactly the species words used by the candidate filter (harimau, macan, gajah, buaya, beruang). Because WordPress search matches any text containing the term, every article the filter could keep is guaranteed to be retrieved, while roughly halving the downloads
- Data. 2,981 unique articles from 2015 to 2025, 1,851 kept as candidates. Articles per year range from 214 to 344, so early years are not thin and the full 2015 to 2025 panel stays

## 2026-11-10 (3 h)
- Problem. VS Code flagged unusual line terminators in candidates.jsonl. Some article text contained Unicode line and paragraph separators (U+2028, U+2029), which tools such as VS Code and str.splitlines() treat as line breaks and which could split a JSONL record in two
- Fix. Normalized both separators to newlines in clean_html. Verified 0 remaining in articles.jsonl, candidates.jsonl, and rejected.jsonl
- Problem. The collector file was briefly overwritten by the original version, most likely by saving a VS Code tab that still held the old file. A rerun with that version failed on a dropped connection (RemoteDisconnected), since it had no retries
- Fix. Restored the retry and cache version and confirmed it with grep (get_page present, search terms harimau, macan, gajah, buaya, beruang, 85 cached pages). Lesson recorded: close a file's editor tab before replacing the file on disk
- Data. Rebuilt all files from the page cache with no new downloads. 2,981 unique articles and 1,851 candidates, identical to 2026-11-08, which confirms that run already used the retry and cache version and that the cache reproduces results exactly
- Done. Drew the gold sample with make_gold_sample.py. 100 articles (80 candidates and 20 keyword-filter rejects, seed 42), with 20 locked away as a holdout to be scored once at the very end (decisions.md #7)
- Next. Hand-label all 100 articles in labels/gold_labels.csv before running any LLM extraction
- Done. Updated the codebook to v2 before labeling. Limited species to the four focal species, generalized the location and date rules for Mongabay, marked the passing-reference rule as superseded by the species-place-date rule, reconciled the publication-date fallback with that rule, and added labeling conventions for the gold set.
- Done. Labeled the first gold article (siamang species feature, 2015-08-09) as a non-event and added a rule for species-profile features
- Done. Cross-checked 18 gold articles against codebook v2. Added rules for live capture, snares, photo captions, and suspected causes of death, plus glossary entries for harimau dahan, macan tutul, and species words inside place names
- Note. Some cross-checked articles are in the holdout split; rules derived from them may make the holdout extraction score slightly optimistic
- Done. Finished hand-labeling all 100 gold articles
- Done. Cross-ch`ecked the remaining 81 articles,15 read in full and 66 judged from title and location. Added codebook rules for physical evidence of cause of death, trade motive, multi-month incidents, vague timing, protected areas spanning regencies, uncertain attackers, response actions, and related-article links, plus the glossary entry datuk
- Problem. The original holdout rows sat at the top of the sheet and were reviewed while rules were written, so the holdout was no longer unseen
- Fix. Moved them to dev and drew 20 fresh holdout articles with refresh_holdout.py (decisions.md #8)
- Next. Label the 20 fresh holdout articles, then compute agreement with the second reader on the dev set
- Note. Dev labels (100 articles) were finalized after reading the second reader's review, so the 100% is_event agreement is post-adjudication, not independent inter-rater agreement
- Done. Labeled the 20 `fresh holdout articles alone, without the second reader

## 2026-11-16 (3 h)
- Done. Rewrote the extraction prompt to follow codebook v3 (four species, Sumatra only, species-place-date test, physical-evidence, trade-motive, snare, multi-month, and response-action rules), raised the text limit to 15,000 characters, and restricted gold runs to the dev split so the holdout stays unseen (prompt v1)
- Done. Updated evaluate_extraction.py to apply the same scope as the labels, report field accuracy for event type and event count, track token cost, and write a detailed error file

## 2026-11-17 (4 h)
- Data. Prompt v1 on the 100 dev articles scored precision 0.917, recall 0.846, F1 0.88 (11 TP, 1 FP, 2 FN, 86 TN) at a cost of US$0.08. Field accuracy on true positives was 1.0 for event type, species, and province, 0.909 for regency and month, and 0.727 for event count
- Done. Read all 5 error rows. Only one was a prompt problem
- Problem. Pipeline bug. The collector deleted photo captions to keep the keyword filter clean, so the extractor never saw the Seluma sun bear event, which appears only in a caption, even though the codebook counts captions as part of the article
- Fix. The collector now stores captions in a separate captions field, so the keyword filter and candidate split are unchanged, and the extractor sends them after the body under "Keterangan foto". Rebuilt articles.jsonl from the page cache with no new downloads, then rebuilt gold_articles.jsonl with rebuild_gold_text.py
- Problem. The Tesso Nilo reply could not be parsed as JSON, so it counted as a miss. v1 did not record why
- Fix. extract_llm.py now records stop_reason and retries an unparseable reply once, and the evaluator reports failed extractions separately (n_failed) instead of hiding them among false negatives
- Problem. Prompt error. For Bonita, the model gave the undated attacks the date of the April 2018 capture and labeled them human_attack
- Fix. Prompt v2 states that each event needs its own date and that an undated attack never takes the date of a later capture
- Problem. Label errors. The Tebo article (2023-05-24) was labeled 0 from its title, but it describes an elephant herd destroying huts in Muaro Sekalo, Tebo, on 6 and 7 Nov 2022, so the model was right. The Pasaman Barat dam tiger (2024-03-23), labeled incursion_response during adjudication with the second reader, describes no threat and the tiger left on its own, so it does not meet the rule
- Fix. Corrected both dev labels with fix_dev_labels_2026_11_16.py (decisions.md #10) and added codebook rules for infrastructure sites, events needing their own date, and multi-day damage by one herd (codebook v3)
- Note. The model split the Tebo herd into two events on consecutive nights. This is harmless downstream because dedup.py merges same-species events in the same regency within 14 days, so the prompt was not changed for it
- Data. Re-scored prompt v1 on the corrected dev labels (14 event articles): precision 1.0, recall 0.857, F1 0.923 (12 TP, 0 FP, 2 FN), with 1 failed extraction
- Data. Prompt v2 on dev scored precision 0.929, recall 0.929, F1 0.929 (13 TP, 1 FP, 1 FN, 85 TN) at a cost of US$0.08. The caption fix recovered the Seluma sun bear event and the own-date rule fixed Bonita. Field accuracy on true positives was 1.0 for event type, species, regency, province, and month
- Note. v1 and v2 differ by one article each way, which is within run-to-run variation on 14 event articles. The Langkat 2017 elephant death went from correct in v1 to a false positive in v2 although no rule about it changed, and the v2 reply contradicts itself: its notes call the death death_unknown while its events list an animal_harmed event
- Problem. Tesso Nilo failed in both runs. v1 used all 2,000 output tokens and returned no text. v2 used all 3,000 output tokens (stop_reason=max_tokens) and returned only 879 characters of unfinished JSON, so roughly 2,700 tokens went to thinking. Claude Haiku 5.5 thinks before answering by default and thinking tokens count toward max_tokens, so on this article the limit ran out before the answer was finished
- Fix. Raised max_tokens to 16,000, which costs nothing extra because only tokens actually used are billed. Did not set temperature, because Haiku 5.5 takes no sampling parameters
- Problem. My 2026-11-16 correction of the Pasaman Barat label was wrong. It relied on an incomplete reading of the article, which says the tiger roamed around settlements after leaving the dam channel and that BKSDA told residents to limit field work. That meets incursion_response, so v2's reasoning was right
- Fix. Restored the original label with fix_dev_labels_2026_11_17.py (decisions.md #11) and revised the infrastructure rule (codebook v4)
- Note. The remaining v2 count mismatches (Solok Selatan January 2016 bears, Tebo herd on consecutive nights) fall in the same regency-month as the gold events, so they do not change the panel target
- Done. Prompt v3 raises max_tokens to 16,000, revises the infrastructure rule, and ends with a self-check that no death_unknown animal and nothing excluded in the notes appears in events. Added --tag to store a second run separately and compare_runs.py to measure run-to-run agreement
- Decision. v3 is the final prompt, with the rule for using it on the holdout written and committed before running it (decisions.md #12)

- Data. Prompt v3 on dev scored precision 0.824, recall 1.0, F1 0.903 (14 TP, 3 FP, 0 FN, 83 TN), with no failed extractions, at a cost of US$0.09. The 16,000-token limit fixed Tesso Nilo, so every dev event article was found. Field accuracy on true positives was 1.0 for event type, species, regency, province, and month
- Data. A second v3 run (v3-r2) scored precision 0.778, recall 1.0, F1 0.875 (14 TP, 4 FP). The two runs agreed on whether an article had an event for 99 of 100 articles and produced identical regency-month cells for 98 of 100
- Note. Most v3 false positives repeat across both runs, so they are systematic, not random. The model turned an ongoing BBKSDA response to an undated sun bear attack in Mandailing Natal into an event dated to the publication date (Batang Gadis), took the regency for a Kerumutan encounter from a photo caption giving the reserve's location, and counted the Langkat 2017 elephant article as an event because of a snared calf. In one run only, it kept the Leuser tiger as animal_harmed although its own notes say the tiger was killed to be sold, which breaks the trade-motive rule
- Note. Two count mismatches change panel cells. The Solok Selatan January 2016 bears were dropped in one run and kept in the other, and the model dropped the Pasaman January 2024 livestock kill by applying the uncertain-attacker rule, written for human victims, to livestock
- Decision. v3 met the rule committed before the run (no failed extractions and dev F1 of at least 0.85), so prompt changes stop here and the holdout is scored once with v3 (decisions.md #12). Known error patterns go in the README instead of being tuned away

## 2026-12-17 (3 h)
- Note. Paused from 2026-11-17 to 2026-12-16 for the end of the fall term. Revised the schedule to finish by 2027-01-10 (decisions.md #13)
- Data. Scored the 20-article holdout once with prompt v3: precision 0.333, recall 0.5, F1 0.4 (1 TP, 2 FP, 1 FN, 16 TN), no failed extractions, US$0.02. The holdout holds only 2 event articles, so the 95% intervals are very wide (precision about 0.06 to 0.79, recall about 0.09 to 0.91) and the score says little either way
- Note. The 20 holdout articles were already in the extraction cache under v3 from an earlier run, so no new extraction was needed. Nothing in src/ or labels/ has changed since commit f8b258a, which recorded v3 and the holdout rule before any v3 result, so these are valid v3 extractions
- Note. The dev score (F1 0.903) is optimistic because dev was used to write the prompt and to correct labels, and the holdout is too small to correct for that. The false-alarm rate was 3 of 86 non-events on dev and 2 of 18 on the holdout
- Decision. Following decision #12, the holdout result changes nothing: no prompt changes and no holdout label changes, and v3 is used for the full run. Extraction precision will be measured on a random audit of the full run instead (decisions.md #14)
- Done. Ran prompt v3 on all 1,851 candidate articles in under an hour, then retried failures. Added summarize_extraction.py to report coverage and in-scope events (reports/extraction_summary_v3.json)
- Data. Prompt v3 extracted all 1,851 candidate articles with no failures, at a cost of US$1.62. 247 articles (13%) describe at least one in-scope event, for 414 events in total, and the scope filter removed 1 event outside Sumatra. 175 articles were statistics-only and 161 deaths with unknown cause were set aside as death_unknown
- Data. Events by species: tiger 250, elephant 131, crocodile 17, sun bear 16. By province: Aceh 116, Sumatera Utara 72, Sumatera Barat 64, Sumatera Selatan 56, Riau 47, Jambi 32, Lampung 13, Bengkulu 11, Bangka Belitung 2, Kepulauan Riau 1. 7 events have no regency and 9 are dated before 2015
- Note. Bengkulu has only 11 events, so it stays the case study for the map and write-up while the model learns from all of Sumatra. 2025 has 18 events from 272 articles, fewer than most years with a similar article count, so under-reporting in the final test year is a risk to watch

## 2026-12-27
- Data. Name matching placed 404 of 414 events in a GADM regency. The other 10 (9 distinct place names) had no regency in the extraction or named one missing from GADM 4.1
- Fix. Mapped the 9 place names by hand in labels/geocode_manual.csv, with a reason for each, using parent regencies where GADM has no newer one (decisions.md #16)
- Note. Two of the 153 GADM units in Sumatra are lakes (Danau and Lake Toba), so the panel will use 151
- Note. The 10 hand-mapped events were checked one by one. Two are the 1982 Air Sugihan elephant drive, which the model split into November and December, and both fall outside the 2015 to 2025 window
- Data. Deduplication merged 414 events into 247, of which 239 fall in 2015 to 2025 (tiger 130, elephant 84, sun bear 14, crocodile 11)
- Decision. The checkpoint found 235 positive regency-months, so the panel switches to regency-quarters with 203 positives (decisions.md #17)
- Done. Added make_audit_sample.py and score_audit.py for the precision audit, with the scoring rule written before the sample was drawn (decisions.md #18)
- Data. Hand-checked 40 randomly sampled events against their articles. 38 were correct, a precision of 0.95 (95% interval 0.835 to 0.986)
- Note. Both errors were elephant snare cases, so hunters' snares are the model's main known weakness in this sample. An AI assistant helped apply the codebook to six rows
- Fix. dedup.py now removes reports that failed the audit and lists other reports of the same incident for review. This removed 3 reports and 1 incident, leaving 246 events and 202 positive regency-quarters (decisions.md #19)
- Problem. 74 of 238 events were first reported in a later quarter than they happened, which would leak future information into the conflict history
- Fix. build_panel.py counts an event only from the quarter after it was first reported (decisions.md #20)
- Data. Protected areas come from 243 national designations. 105 of 151 regencies contain one. Lebong (0.62) and Mukomuko (0.36) have the highest protected shares in Bengkulu, as expected next to Kerinci Seblat
- Done. Added fire, forest, and protected-area features, using forest loss only after its usual publication date (decisions.md #21), and joined them into data/processed/panel.parquet with 6,644 rows and 17 features

- Done. Added four exploratory figures. The top 10 regencies hold 43% of all events, led by Langkat (13) and Aceh Timur (12)
- Decision. Wrote and pushed the modeling plan before any model was run on the real target (decisions.md #22)
- Data. lgbm_7x300 had the best mean PR-AUC over 2019 to 2023 (0.169 against 0.148 for the past event rate baseline and a base rate of 0.037), but slightly lower recall at 10 and 20 (decisions.md #23)
- Data. The chosen model scored 0.169 with environment features only and 0.138 with history features only, so the environment features carry most of its signal

- Data. Final test on 2024 to 2025, run once. PR-AUC 0.057 for the model and 0.067 for the past event rate baseline, with a difference of -0.011 (95% interval -0.043 to 0.014), so the model did not beat the baseline (decisions.md #24)
- Note. The small validation gain did not carry over to the test years. The model is not changed in response
- Done. Added transfer.py and explain.py, with the transfer plan pushed before running it (decisions.md #25)

- Data. With each province held out, mean PR-AUC fell from 0.169 to 0.119, about the same as ranking by regency size alone (0.125), so the model does not transfer reliably (decisions.md #26)
- Data. SHAP shows the model relies most on tree cover in 2000, the share of land within 10 km of protected areas, fires in the past year, and regency size. Conflict history holds 8% of the total
- Note. All 5 crocodile events in the test years ranked 50th or lower out of 151. The features describe forests, not rivers or coasts
- Done. Modeling is complete. Next are the dashboard, README, and write-up

- Done. Rewrote the README around the dataset, the test result, and the limitations
- Fix. Removed the model's free-text notes from the extraction error reports, because a few named victims from the articles. Also removed them from the Git history, which changed commit ids but not commit dates, messages, or any result
- Fix. The Mongabay license screenshot mentioned on 2026-11-08 was never committed. Added new ones dated 2026-12-27 (decisions.md #27)

## 2026-12-29
- Done. Built the project website, The Neglected Island, with an interactive map, the test result, the limitations, and a personal note. Design direction by me, built with an AI assistant
- Decision. Used a static site on GitHub Pages in place of Streamlit, with geoBoundaries shapes for licensing (decisions.md #28)
- Data. All 151 regencies matched between GADM and geoBoundaries
- Fix. Reversed the map color scale so darker means more events or a higher rank, which is what most readers expect
- Fix. Map colors and hover labels were assigned to the wrong regencies after a click, because the code relied on page order, which changes when a shape is selected. Now each shape uses its own stored index. Checked all 151 regencies against the data after repeated clicks in all three views, with no mismatches. The data and side panel were not affected
