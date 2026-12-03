# LongScribe benchmark upgrade plan (audit of 2026-12-03)

Scope: the three existing LongScribe benchmarks. Goal: the most credible, reproducible and citable data source we can
produce at zero extra cost, not a better position for LongScribe. LongScribe publishes and participates in all three;
none of this is an independent evaluation.

Audited: the three public HTML reports (HTTP 200, canonical self-referencing, indexable), the private research
branches (`research/free-ai-transcription-benchmark-20261129`, `research/youtube-transcription-benchmark-2026`,
`research/benchmark-v3-public-corpus-30-20261128`, imported into `research/benchmark-upgrade-20261203`), the public
repository `PawmelMeller/longscribe-benchmarks` (8 tags, 1 release), Zenodo record 24712359, the three Hugging Face
datasets, `docs/growth/authority-rankings-tracker.csv`, all raw exports and run records.

## 1. Ratings before the upgrade (1-10, auditor's judgement)

| Dimension | Free AI tools | public30 WER | YouTube tools |
| --- | --- | --- | --- |
| Methodology | 6.5 | 6 | 6 |
| Statistics | 4 | 4 | 3.5 |
| Representativeness | 4.5 | 4 | 3 |
| Reproducibility | 6 | 4 | 4 |
| Transparency | 8 | 7.5 | 7.5 |
| Data quality | 6 | 7 | 6.5 |
| GEO potential | 7.5 | 6 | 5 |
| **Overall** | **6.1** | **5.5** | **5.1** |

Main reasons: free-tools has a registered protocol, a DOI and a numbers check, but Test A rests on ~255 words per
language with no intervals and headline claims that the data cannot carry; public30 uses the wrong resampling unit and
cannot be re-scored from public material; the YouTube study closed early with 3 videos shared by LongScribe and its
competitors, has no versioned data release, no DOI and no structured data on the page.

## 2. Problems and fixes

Status legend: **done** = implemented on branch `research/benchmark-upgrade-20261203`; **ready** = prepared, needs a
publication decision; **blocked** = needs an owner action or zero-cost capacity that does not exist today.

### P0 (wrong or unsupported statements, or reproducibility claims that do not hold)

| ID | Benchmark | Problem | Fix | Status |
| --- | --- | --- | --- | --- |
| P0-1 | public30 | 95 % intervals resample 30 clips as independent units and use timestamp attribution (Addendum F shows it is unreliable). 8 of 10 ICSI clips share participants (`me013` in 7), 2 AMI clips share `MIO016`: 22 speaker-linked clusters, not 30 clips. | Global-alignment attribution for every run; cluster bootstrap over 22 clusters (10,000 draws); clip and stratified bootstraps and Bonferroni as sensitivity (`reanalyze_public30.py`). | done |
| P0-2 | public30 | "Reproducing the scoring" is impossible from the public repo: references and exports are absent, `build_public30_benchmark.py` imports private modules, the selection intake list is private. | Standalone `reconstruct_public30.py` (stdlib + ffmpeg) rebuilds clips, references and combined WAV from publisher sources and checks every SHA-256; tested in a clean venv. Publisher references for LibriSpeech, AMI and ICSI are derivable, so they no longer need to be shipped. | done (see section 4) |
| P0-3 | free-tools | Test A main table shows Faster-Whisper at 30.0/28.3/65.1 % although most of it is the TXT export's time ranges being scored as words (16.4/10.8/16.1 % without them). | Format-cleaned N3 column for every product, not only for one; primary stays as delivered. | done (data and page, not deployed) |
| P0-4 | free-tools | TL;DR says Clipchamp had the lowest WER "on the English and Polish clips". English rests on 263 words (sentence-bootstrap 95 % CI 0-23 %); Polish depends on counting TurboScribe's promotional line (without it TurboScribe is lower: 2.4 vs 3.1 %). | Reword to "lowest observed, not distinguishable" with N and intervals; never a Test A winner. | done on branch (TL;DR, FAQ, JSON-LD), not deployed |
| P0-5 | free-tools | The TurboScribe Test B export (recorded as uploaded 2026-11-30) is byte-identical to the public30 TurboScribe export of 2026-11-28 (SHA-256 `c16fd4d1...`). Deterministic decoding can explain it, but the stored data cannot prove a second run. | Disclose in DEVIATIONS/LIMITATIONS; mark the Test B TurboScribe cell `provenance_unverifiable_duplicate_export`; keep the value. Same check found LongScribe ES Test A identical across the admin and post-fix Free runs (deterministic ASR, disclosed). | done (disclosure text) |
| P0-6 | YouTube | No versioned data release, no results in the public repo, no DOI, no Article/Dataset structured data on the page; aggregates are in a file named `wyniki.json`. | Release v1.0.0 package: matrix CSV (598 records), scored runs, comparisons, data dictionary, checksums, CITATION, CHANGELOG; English file names (`wyniki.json` kept as an alias); JSON-LD. | done on branch (page JSON-LD, release folder); repo push and deploy pending |
| P0-7 | all | Page numbers for public30 and YouTube are not tested against the data (only free-tools has `check_report_numbers.py`). | `check_page_numbers.py` cross-checks HTML vs JSON/CSV for all three pages; pytest wrapper. | done |

### P1 (methodological weaknesses)

| ID | Benchmark | Problem | Fix | Status |
| --- | --- | --- | --- | --- |
| P1-1 | all | Different normalizers across tests (free-tools A/C `asr-text-v1`, B Whisper EN; YouTube non-English `asr-text-v1`). | N0 (historical) reproduced exactly; N1/N2/N3 sensitivity for every run. | done |
| P1-2 | public30 | 78 paired differences reported with "distinguishable" wording and no multiplicity control. | Rule 1.6: distinguishable only if the cluster, stratified, clip and Bonferroni intervals all exclude 0 and N1/N2/N3 agree in sign. 7 of 21 first-run pairs pass. | done |
| P1-3 | YouTube | c01-c03 comparison (3 videos) printed as if comparable; earlier bootstrap treated videos as independent although LibriSpeech speakers recur (c01-c05/c06/b02, c02-c07/a01, c03-c06). | Speaker-linked clusters within each set; no interval interpretation under 5 clusters (C-2, disclosed as post-hoc). | done |
| P1-4 | free-tools | Completeness threshold (20 % deletions) chosen after the data (D-019). | Kept, labelled post-hoc; deletion share shown as a continuous column. | done |
| P1-5 | all | Word-count ratio called "coverage" in places. | Separate `deletion_share` and `word_count_ratio`; "coverage" reserved for time coverage. | done (data); page wording ready |
| P1-6 | all | Repetition/hallucination not screened systematically. | Longest insertion run + repeated novel 6-grams for every run; flags: public30 LongScribe HA first run; free-tools whisper.cpp B, Whisper Web A/B/C, Buzz primary C; YouTube per run. | done |
| P1-7 | public30, free-tools | LongScribe results come from the admin account. | Never ranked; LongScribe Free tests planned for the 2027-01-01 quota renewal (frozen module). | blocked (quota) |
| P1-8 | public30 | Protocol commit and dataset freeze live in the private repo; timeline not independently verifiable. | State it on the page; publish commit hashes and times in the release; future protocols are registered in the public repo first (already the case for free-tools and YouTube). | ready |
| P1-9 | free-tools | Test A has 11 sentences (about 255 words) per language; read speech only. | Sentence-bootstrap intervals; read/spontaneous split reported only where data exist (Test B: LibriSpeech vs AMI/ICSI); extension sentences frozen for a later zero-cost wave. | done / blocked |
| P1-10 | all | Timing quantities mixed. | Three separate fields (e2e upper bound, processing, RTF). | done (dictionary) |
| P1-11 | YouTube | 7 runs have caption-state changes during the run. | `ambiguous_source` class, excluded from WER comparisons, listed. | done |

### P2 (presentation, packaging, GEO)

| ID | Problem | Fix | Status |
| --- | --- | --- | --- |
| P2-1 | No per-benchmark README/CHANGELOG/LIMITATIONS/data dictionary in the public repo for public30 and YouTube. | Added under `public30/` and `youtube-tools/` in the public repo package. | ready |
| P2-2 | Hugging Face cards do not cite versions/DOI consistently. | Card text prepared; upload needs owner sign-in (no token on this machine). | blocked |
| P2-3 | public30 and YouTube have no Zenodo DOI; the free-tools record needs a new version for v1.1.0. | Release ZIPs prepared; Zenodo versioning needs the owner's Zenodo session. | blocked |
| P2-4 | Research Hub lacks versions, dates and a methods-quality summary. | Hub block with version, test dates, N and limitations per benchmark. | done on branch, not deployed |
| P2-5 | No "vendor responses and corrections" section. | free-tools and public30 already had one; kept. No vendor reply is recorded, so nothing was added. | done (no change needed) |

## 3. Zero-cost capacity (see `CREDIT_INVENTORY.csv`)

On 2026-12-03 the built-in browser was signed out of every service and of Google, and the Chrome extension was
disconnected. The tester does not type passwords, so no hosted product could be checked live. From the last recorded
evidence: LongScribe Free 0 jobs until 2027-01-01; YouTubeTranscript.dev 1 credit until 2027-01-01; Notta 10 min with
exports locked until 2026-12-28; Happy Scribe and Transkriptor 0; TurboScribe 3 files per rolling 24 h (needs sign-in);
Otter second account on a trial ending about 2026-12-05 (trial class only). Local tools (whisper.cpp, Buzz,
Faster-Whisper, Whisper Web) are unlimited but already cover every planned file. **New hosted tests run today: 0.**

## 4. Execution order

1. Freeze extension protocols (done: `PROTOCOL_EXTENSIONS_2026-12.md`, commit f3b0f1c1, pushed).
2. Re-analysis on existing raw data (done: three scripts, results in `results/`).
3. Standalone public30 reconstruction + clean-environment test.
4. Integrity tests (HTML vs data, hashes, reproduction of historical numbers).
5. Release packages (public repo folders, CHANGELOG, DEVIATIONS, LIMITATIONS, data dictionaries, CITATION).
6. Page updates (TL;DR with N, quick answers, limitations, conflict of interest, versions, JSON-LD, corrections log).
7. Owner actions: sign-ins for the conditional test waves, Zenodo/HF versioning, deployment approval.

## 5. Ratings after the upgrade (same auditor, same scale; not an external assessment)

| Dimension | Free AI tools | public30 WER | YouTube tools |
| --- | --- | --- | --- |
| Methodology | 7 | 7 | 6.5 |
| Statistics | 7.5 | 8 | 6 |
| Representativeness | 4.5 | 4 | 3 |
| Reproducibility | 7 | 8 | 5.5 |
| Transparency | 9 | 8.5 | 8.5 |
| Data quality | 7 | 7.5 | 7 |
| GEO potential | 8 | 7 | 6.5 |
| **Overall** | **7.1** | **7.1** | **6.1** |

Why not 9.5-10: representativeness cannot rise without new samples, and every new hosted test needs free capacity
that does not exist today (section 3) or the owner's sign-in. Run-to-run variation is unmeasured (one upload per
product). No external review has been received. These are the gaps that remain, in order of value:

1. Conditional test waves of `PROTOCOL_EXTENSIONS_2026-12.md` when quotas renew (LongScribe Free and
   YouTubeTranscript.dev on 2027-01-01, Notta exports after 2026-12-28, TurboScribe daily with sign-in).
2. Repeat runs of the cheapest products on the same files to measure run-to-run variation.
3. public30 extension clips (frozen module, not started) and spontaneous speech in Test A languages.
4. An external reviewer (package: `EXTERNAL_REVIEW_PACKAGE.md`).
5. Zenodo versions for all three releases and Hugging Face card updates (owner sessions).

## 6. Review of 2026-12-03 (before publication)

A second, stricter review of the statistics found that percentile cluster bootstraps are too narrow with few units.
Clarification C-3 adds a paired sign-flip permutation check with Bonferroni within each comparison set
(`scripts/permutation_check.py`, `results/permutation_check_2026-12.json`). Rule-1.6 labels are kept as
pre-registered; only robust pairs are stated as findings on the pages. Robust / rule-1.6 pairs: public30 2/7,
free-tools Test B 10/16, Test A English 1/5, Spanish 0/12, Polish 14/14, YouTube six-video set 0/2 (unreachable with
6 units), c01-c03 0/0. Every page now states that "not distinguishable" is not equivalence and that multiplicity is
controlled within sets only. D-026 now says the two identical TurboScribe exports count as one observation.
Published releases: tags `transcription-benchmark-2026-11-28-v1.0.0`, `free-ai-transcription-benchmark-2026-v1.1.0`,
`youtube-transcription-tools-benchmark-2026-results-v1.0.0` (public repository PR #1, merge commit b6004f7).
