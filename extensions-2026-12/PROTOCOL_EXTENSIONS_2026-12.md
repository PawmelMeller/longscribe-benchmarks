# Benchmark upgrade 2026-12: frozen extension protocols for the three LongScribe benchmarks

Status: **frozen 2026-12-03**, committed before any analysis defined here was run and before any new product test.
Owner and publisher: LongScribe, which is also a participant in every benchmark. This is a vendor study, not an
independent evaluation. Nothing here replaces, re-ranks or silently merges historical results.

Scope: the three existing benchmarks only. No fourth benchmark.

| Benchmark | Canonical URL (kept) | Current release | Next release under this protocol |
| --- | --- | --- | --- |
| Free AI Transcription Tools Benchmark 2026 | /research/free-ai-transcription-benchmark/ | v1.0.0 (DOI 10.5281/zenodo.24712359) | v1.1.0 (analysis extension; minor) |
| English WER benchmark, public30 | /research/transcription-benchmark-2026-11-28/ | v0.9.0 | v1.0.0 (re-analysis; see section 2.6 for why 1.0 and not 0.10) |
| YouTube Transcription Tools Benchmark 2026 | /research/youtube-transcription-tools-benchmark/ | study cutoff 2026-12-02 (no numbered data release) | v1.0.0 (first versioned data release) |

## 0. What is known before freezing (honest pre-state)

- The historical results of all three benchmarks have been seen by the analyst. Every analysis below is therefore
  **pre-specified relative to its own outputs but post-hoc relative to the original registrations**. Reports must
  label it "re-analysis (protocol extension 2026-12, written after the original results were known)".
- Known structural facts found during the audit, before freezing (they motivate the methods; they are not results):
  - public30: clips are not independent units. Global speaker IDs from the publisher metadata link 8 of 10 ICSI
    clips through shared participants (for example `me013` appears in 7 windows) and 2 AMI clips through `MIO016`
    (IS1000b, IN1014). LibriSpeech clips have one distinct speaker each. Result: 22 speaker-connected clusters,
    not 30 independent clips.
  - youtube-tools: several LibriSpeech speakers occur in more than one video (c01 with c05, c06 and b02; c02 with
    c07 and a01; c03 with c06; c05 with c06; b01 with c07). The six-video set c01-c04, c08, c09 has no shared
    LibriSpeech speaker; FLEURS videos carry no speaker IDs, so their independence cannot be verified.
  - free-tools Test A has about 250-263 reference words per language (11 short FLEURS read sentences). Any
    ranking on it is fragile.
- Credit state: see `CREDIT_INVENTORY.csv`. On 2026-12-03 the test browsers were signed out of the owner's
  accounts and the Chrome extension was disconnected; the tester does not type passwords. New hosted-product tests
  therefore wait for an owner sign-in (section 4). LongScribe Free has 0 jobs left until 2027-01-01.

## 1. Rules common to all three benchmarks

1. **Separation of result classes.** Every row carries `access_class` from {free, existing_trial, public_demo,
   paid, admin_diagnostic, local_free} and `analysis_class` from {pre_registered, extension_2026_12, exploratory}.
   Rankings, if any, use only `free`/`local_free` rows of one class and one period. Trials, demos, admin runs and
   later-period runs are shown in separate tables and never merged into an earlier ranking.
2. **No imputation.** Missing, failed, partial, limited and unsupported runs keep their outcome code. WER is
   computed only on runs that produced an export; completion rate (completed / attempted) is reported next to it
   with its own denominator.
3. **Outcome codes** (unchanged meaning): `completed`, `partial` (output stops before the end or deletion share
   > 20 %), `failed`/`processing_failed`, `timeout`, `limit`/`quota_exceeded`, `paywall`, `unsupported`,
   `not_tested`, `not_tested_due_to_quota`, `ambiguous_source` (new, YouTube: caption state uncertain) and
   `source_unknown` (new, YouTube: provenance of the text cannot be established).
4. **Retries.** One retry after a technical failure, at least 10 minutes later, recorded as a retry. Never a
   retry because of a bad score.
5. **Sample size next to every metric.** Each published figure states reference words N and the number of
   independent clusters it rests on.
6. **No winner from small differences.** A product is described as lower/higher than another only when the 95 %
   interval of the paired difference excludes 0 under the primary method **and** under every sensitivity method
   listed for that benchmark. Otherwise the wording is "not distinguishable on this sample". With k products there
   are k(k-1)/2 comparisons; at 95 % about 1 in 20 null comparisons will look "distinguishable" by chance, so a
   Bonferroni-adjusted interval is reported as a sensitivity column.
7. **WER definition.** (S + D + I) / N with N = normalized reference words, `jiwer==3.1.0` alignment, pooled over
   the unit (micro-WER = ratio of sums). Macro-WER = unweighted mean of per-unit WER and is reported only as a
   secondary column.
8. **Completeness is not word-count ratio.** `deletion_share = D / N` measures missing reference words;
   `word_count_ratio = hypothesis words / N` is reported separately and never called coverage of the recording.
9. **Repetition / hallucination screen** (descriptive, never used to exclude runs): (a) longest run of
   consecutive inserted words in the global alignment; (b) number of hypothesis word 6-grams that occur at least
   twice in the hypothesis but never in the reference; (c) inserted words share I / N. Flags: (a) >= 15 or
   (b) >= 3.
10. **Normalization sensitivity.** Three pipelines applied identically to references and hypotheses:
    - `N1` (primary, unchanged): `whisper-normalizer==0.1.12` EnglishTextNormalizer for English,
      BasicTextNormalizer for other languages (as in the original free-tools scorer).
    - `N2` (minimal): Unicode NFKC, lowercase, remove punctuation except intra-word apostrophes, collapse spaces.
      No filler removal, no number or spelling standardization.
    - `N3` (format-cleaned): N1 after removing product formatting that is not speech: speaker-label prefixes at
      line or cue start (`^[A-Z][\w .'-]{0,30}:\s`, `Speaker \d+`, `Unknown:`), inline timestamps
      (`\[?\d{1,2}:\d{2}(:\d{2})?([.,]\d+)?\]?` and `-->` ranges) and bracketed sound tags (`[music]`, `(laughs)`).
      N3 is applied to every product, not only to the products where formatting was noticed.
    Reported: WER under N1, N2, N3 per run; the primary figure stays N1 on the as-delivered export.
11. **Promotional / advertising lines** inserted by a product: scored as delivered (primary) and with the
    recorded regex removed (secondary), as in the original protocols.
12. **Timing.** Three separate quantities, never merged: `e2e_upper_bound_s` (submit/upload start to the first
    observation of a finished result; browser polling makes it an upper bound), `processing_s` (server-side or
    local process time when the product or OS reports it) and `rtf` (processing time / audio duration, local
    tools only). No speed ranking across measurement types.
13. **Data handling.** No account data, e-mail addresses, tokens, cookies or private transcripts in any public
    file. AMI/ICSI reference text and product transcripts of meeting audio stay private (personality-rights
    review not done); public files hold counts, hashes and scripts.

## 2. English WER benchmark, public30 (re-analysis; no new product runs required)

### 2.1 Questions
- Q1. What are the global WER, S/D/I and per-corpus WER of every completed run when every product is scored with
  the same global-alignment attribution (Addendum F method)?
- Q2. How large is the uncertainty once dependent clips (shared speakers / sessions) are resampled together?
- Q3. Which paired differences, if any, are distinguishable under the rules of section 1.6?
- Q4. How sensitive are the figures to normalization (N1/N2/N3) and to micro vs macro aggregation?

### 2.2 Units (stated explicitly in every table)
30 clips; 4 corpus groups; 22 speaker-connected clusters (10 LibriSpeech speakers, 9 AMI clusters, 3 ICSI
clusters); 1 upload file; 17 run directories (11 first-run configurations + 5 LongScribe post-fix repeats + 1
trial-account follow-up). One upload per product run: clip resampling describes item variation, not run-to-run
variation.

Cluster construction (frozen): clips are linked when they share at least one global participant ID (LibriSpeech
speaker; AMI `global_name` from `corpusResources/meetings.xml` for the agents in the clip reference; ICSI
`participant` of any segment overlapping the clip window in `ICSI/Segments`). Clusters = connected components.
The list is committed in `public30_speaker_clusters.json` before scoring.

### 2.3 Primary re-analysis method
- Point estimates: global alignment of the full normalized hypothesis to the 30 concatenated references (as in the
  historical global WER). S/D/I are attributed to clips: S and D to the clip owning the reference word, I to the
  clip of the preceding reference word (leading insertions to clip 1).
- Interval: **cluster bootstrap**, 10,000 draws, numpy `default_rng(20261203)`, resampling the 22 clusters with
  replacement, statistic = ratio of summed errors to summed reference words; 2.5/97.5 percentiles.
- Paired differences: the same resampled cluster indices for every run; interval of the difference in micro-WER.
- Sensitivity methods: (a) clip bootstrap on aligned attribution (30 units, seed 20261128 draws re-used as in
  the original script, 2,000 draws); (b) cluster bootstrap stratified by corpus group (clusters resampled within
  group; ICSI has only 3 clusters, so this is reported but not interpreted on its own); (c) Bonferroni-adjusted
  intervals (1 - 0.05/m) for the m pairs among first-run complete configurations.
- Per-corpus WER with N and number of clusters; no per-corpus interval for ICSI (3 clusters) beyond a range.
- Historical timestamp-based intervals stay in the historical JSON and are labelled "superseded for inference".

### 2.4 Comparison set
First-run complete configurations only: Descript Free, LongScribe Standard, LongScribe Accurate, LongScribe High
Accuracy (official first run), Rev Free (AI), Sonix free trial (existing_trial, shown in a separate class),
TurboScribe Free. The LongScribe post-fix repeats and the Otter trial run get point estimates and intervals but
no pairwise comparison against first runs. LongScribe ran on the admin account (`admin_diagnostic`), so its rows
are never presented as free-plan results.

### 2.5 Standalone reconstruction
A script that depends only on public sources (OpenSLR SLR12, AMI annotation 1.6.2 and Mix-Headset audio, ICSI
core NXT and `interaction.wav`) and on the public manifest must rebuild the 30 clips, the combined WAV, the
upload MP3 and the 30 references, and verify every SHA-256 in the manifest. A clean-environment test (fresh
virtual environment with pinned requirements, no LongScribe repository on the path) must pass before the release
claims reproducibility. If a byte-exact rebuild of any artefact is impossible (for example the MP3 encoder
version), the release says exactly which artefacts are verified and which are not.

### 2.6 Versioning
The population, test file and product runs do not change, but the inferential method and the comparison wording
change. That would be a minor release (0.10.0) under semantic versioning; it is published as **1.0.0** because
the 0.x line marked "pre-review draft" and this release is the first complete one with independent
reconstruction. The historical 0.9.0 files are kept unchanged under their tag.

### 2.7 Additional 30-70 clips
Allowed only with zero-cost access. Selection (frozen now, run later only if credits exist): the same S0 and
selection rules as v3.1 with seed `longscribe-public30-ext-2026-12`, excluding every session and speaker used in
public30, free-tools or youtube-tools; target 40 clips = 10 LibriSpeech test-clean, 10 test-other, 10 AMI, 10 ICSI,
at most one window per session **and at most one window per ICSI participant group**. Products: only those with
documented zero-cost capacity at run time. Results form a separate table "public30-ext" and are never pooled with
public30 unless a later protocol says so. On 2026-12-03 no hosted product had confirmed zero-cost capacity for a
23-minute file, so this module is **not started**.

## 3. Free AI Transcription Tools Benchmark (analysis extension + conditional new tests)

### 3.1 Analysis extension (runs on existing exports)
- Rescore every stored export with one script (N1 primary, N2, N3 sensitivity) and check every number in
  `results/final_results.csv` and the published page against the rescoring; any mismatch is a correction, logged
  in DEVIATIONS with its size.
- Test A: report per language micro-WER with sentence bootstrap intervals (unit = FLEURS sentence via global
  alignment attribution; FLEURS gives no reliable speaker IDs, stated as a limitation), N words, and the paired
  difference to the next product. No ranking statement for Test A beyond "lowest observed" when rule 1.6 fails.
- Test B (same audio as public30): adopt the public30 cluster bootstrap (section 2.3) for its intervals.
- Test C (60 min FLEURS): sentence bootstrap; completeness via deletion share; word-count ratio separately.
- Declared versus empirical limits: a table with the vendor-stated limit, the source and date, and the
  empirically observed behaviour with its test id. "Confirmed" only when our run reached the boundary.
- Timing table split per rule 1.12.

### 3.2 Conditional new tests (only with confirmed zero-cost capacity; separate "2026-12 wave" table)
Priority order for any credit (frozen): (1) LongScribe Free on an ordinary account, Test A EN/ES/PL after the
VAD fix, but only after 2027-01-01 when its quota renews (0 jobs left now); (2) products with an empty Test A
cell and free capacity (Clipchamp/TurboScribe already complete; Pinpoint needs owner file picking; Otter only on
its existing trial, reported as trial); (3) new deterministic FLEURS sentences: seed `free-tools-2026-12-ext`,
first 11 sentences per language by `sha256(seed|id)` not used in Test A/C, read speech; (4) spontaneous speech
module: none available under CC BY with speaker-level consent for EN/ES/PL in the existing corpora except AMI/ICSI
(EN only); therefore the read-vs-spontaneous split is reported only for English from Test B groups (LibriSpeech =
read, AMI/ICSI = spontaneous meeting speech). (5) Length module: 2-, 10-, 23-, 30- and 60-minute points already
exist; a 120-minute test is not built because there are only about 58 minutes of unique English FLEURS sentences
and looping audio is excluded.

## 4. YouTube Transcription Tools Benchmark (matrix, re-scoring, conditional common core)

### 4.1 Matrix and classification (existing data)
- Rebuild the full product x video x attempt matrix automatically from `runs/*/*/run.json`, with outcome,
  caption state before/after, `transcript_source` and access class. Every number on the page is regenerated from it.
- Tool families are never pooled: `caption_extractor` (returns an existing caption track), `asr_from_audio`
  (transcribes audio), `hybrid` (captions when present, otherwise ASR, for example LongScribe Auto) and `local_asr`.
- A WER on a caption-free video counts as audio transcription only when `caption_state_before` and
  `caption_state_after` are both "none" and the record has no caption change during the run; otherwise the run is
  `ambiguous_source` and is excluded from WER comparisons (kept in the matrix). If a product returns text on a
  video that had no caption track and the record cannot show where the text came from, it is `source_unknown`.
- Re-score every completed caption-free run (c- and p-videos) with S/D/I, deletion share, word-count ratio,
  repetition screen and N1/N2/N3.
- Uncertainty: video-level cluster bootstrap where clusters are videos linked by shared LibriSpeech speakers
  (section 0); 10,000 draws, seed 20261203. Paired differences only on identical video sets.

### 4.2 Common core (frozen; executed only when credits exist)
Core set for competitor comparisons: c01, c02, c03 (the only videos LongScribe Free completed) plus c04, c08, c09.
Order of credit use: (1) any product with completed c01-c03 missing a core cell; (2) LongScribe Free c04, c08,
c09 after 2027-01-01 renewal (3 jobs); (3) b01-b04/a01-a04 caption-path module for hybrid and extractor tools; (4)
long-video module c05/c06. Before and after each run the caption state is checked with `caption_state.py`; any
automatic track appearing during a run makes it `ambiguous_source`. The 2026-12 wave forms a separate period table;
it is not merged with the 2026-12-02 cutoff results.

## 5. Stopping rules
- Analysis modules stop when every listed output exists and the integrity tests pass.
- Data-collection modules stop at the first of: confirmed zero remaining free capacity on every listed product;
  2026-12-31 (no extension into January except the LongScribe Free renewal module of 3.2(1) and 4.2(2), which is
  a separate later wave); or an owner decision. Every unattempted cell is listed with its reason before any of
  the wave's results are scored.

## 6. Pre-registered vs exploratory
Everything above is the 2026-12 extension. Anything else computed later (new subgroupings, other metrics) is
labelled `exploratory` and shown in a separate section.

## 7. Clarifications logged before execution

- **C-1 (2026-12-03, before the free-tools rescoring was run).** Section 1.10 says the original free-tools scorer
  used the Whisper/Basic normalizers. That is wrong: free-tools Test A and Test C were scored with
  `asr-text-v1` (`free-tools/scripts/transcription_metrics.py`: NFKC, casefold, punctuation removal, diacritics
  kept) and only Test B used the Whisper English normalizer. The rescoring therefore adds `N0` = the historical
  normalizer of each test, used only to reproduce the published numbers. N1/N2/N3 stay as defined in 1.10 and
  are applied to every test, so free-tools English WER under N1 becomes comparable with public30 and youtube-tools.
- **C-2 (2026-12-03, written after a first run of the YouTube comparison script; disclosed as post-hoc).**
  (a) Speaker clusters for a comparison set are computed within that set only. The first run linked c01 and c03
  through c06, a video outside the set that shares a speaker with each; c01 and c03 share no speaker.
  (b) A paired difference is labelled distinguishable only when the set has at least 5 independent clusters.
  With 3 units a percentile bootstrap has 10 distinct resamples and its intervals are degenerate. The first run had
  labelled LongScribe Free as distinguishable from Recall and whisper.cpp on c01-c03; under (b) no pair on c01-c03
  is interpretable. The rule removes a statement favourable to the publisher; it is applied to every comparison set
  in every benchmark (public30 has 22 clusters, free-tools Test B 22, Test A/C 11-328 sentence units).
- **C-3 (2026-12-03, written after all results were known; post-hoc robustness review, disclosed).** An external-style
  review of the analysis found that the percentile cluster bootstrap is too narrow when the number of independent
  units is small (6 YouTube videos, 8-13 Test A sentences) and only moderately reliable at 22 clusters.
  `scripts/permutation_check.py` therefore adds, for every paired comparison, an exact (up to 20 clusters) or
  Monte Carlo (200,000 draws, seed 20261204) paired sign-flip permutation test on cluster-level error differences,
  with Bonferroni within each comparison set. Rule 1.6 stays the pre-registered decision rule and its results are
  not changed. Reports add a second label: a rule-1.6 pair is called **robust** only if its permutation p-value is
  below 0.05/m. Only statements about robust pairs may be phrased as findings; other rule-1.6 pairs are reported as
  "distinguishable under the pre-registered rule, not robust in the permutation check". The review can only weaken
  claims, and it weakens statements in favour of and against the publisher alike. Further limits stated with it:
  (a) a non-distinguishable difference is not evidence of equivalence; no equivalence margin was pre-registered,
  so no equivalence claim is made; (b) Bonferroni is applied within each comparison set, not across tests,
  languages and benchmarks; (c) FLEURS metadata used here carries no speaker identity, so Test A and Test C
  sentence units may share speakers and their intervals may be too narrow; (d) the Bonferroni-adjusted bootstrap
  intervals rest on few draws in each tail (about 9 to 25 of 10,000 for 7 to 28 pairs), which the exact or Monte
  Carlo permutation p-values do not; (e) the permutation test is exact under exchangeability of the two products'
  error counts within each independent cluster; clusters with a zero difference carry no information, so the
  smallest attainable p-value is 2/2^k for k clusters with a non-zero difference; Monte Carlo p-values use
  (b+1)/(M+1). Sensitivity columns, which do not change any label: Holm-adjusted p-values and the same test on the
  unweighted mean of per-cluster WER differences (the word-weighted statistic lets large clusters dominate).

## 8. Addendum R: repeat-run and wave execution module (frozen 2026-12-03, before any run of the 2026-12 wave)

Registered before any wave run, after the re-analysis results were known. It adds measurements, not decision rules
for existing results.

- **R-1 Repeat runs.** A repeat is a new upload of a byte-identical file (same SHA-256 as the earlier run) with the
  same settings, on the same access class. It never replaces the first run, which stays the reported result. Repeats
  are reported per product as: first-run WER, repeat WER, absolute difference, S/D/I of both, and whether the two
  exports are byte-identical. Byte-identical exports are reported as "identical output", which is evidence of
  deterministic decoding or caching, not of two independent measurements; they count as one observation (D-026).
- **R-2 No pooling.** Repeat runs are not averaged into a product's result and are not used in paired comparisons
  of section 1.6 or C-3. With at most two runs per product, no run-to-run interval is estimated; the differences
  are descriptive.
- **R-3 Order.** Value per credit, frozen in `EXPERIMENT_QUEUE_2026-12.md` (2026-12-03). Credits are spent in that
  order; a product whose balance cannot be read is skipped, not guessed.
- **R-4 Trial class.** Otter (second account) and Sonix run on existing trials: `existing_trial`, never ranked with
  free plans, reported in a separate table. A run is stopped before any step that asks for a payment method, a plan
  upgrade or a trial extension.
- **R-5 Scoring.** Every wave run is scored with N0 (the test's historical normalizer), N1, N2, N3, S/D/I, deletion
  share, word-count ratio and the repetition screen, exactly as in sections 3.1 and 4.1. Unattempted cells are
  listed with reasons before any wave result is scored.
- **R-6 Extension sentences (3.2(3)).** Built deterministically from FLEURS test (revision recorded in the manifest):
  rank all test utterances not used in Test A or Test C by `sha256("free-tools-2026-12-ext|" + id)`, take the first
  11 per language with distinct sentence ids, join with 1 s gaps, encode exactly like Test A. The manifest with
  hashes is committed before the first upload.
