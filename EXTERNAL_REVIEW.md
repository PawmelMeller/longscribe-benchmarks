# External review package (updated 2026-12-05)

Status: **no external review received.** LongScribe publishes and participates in all four benchmarks (public30, free
tools, YouTube tools, pricing), so this is not an independent study. Nothing on our pages may call the benchmarks
independently reviewed until a reviewer has actually reviewed them and agreed to be named.

This file supersedes `extensions-2026-12/EXTERNAL_REVIEW_PACKAGE.md`, which stays unchanged because it is part of the
hashed 2026-12-03 release. Paths below are relative to the root of this repository unless they name the site
repository.

## What we ask a reviewer to check

1. **Resampling unit (public30, free-tools Test B).** 30 clips grouped into 22 speaker-linked clusters
   (`public30/v1.0.0/speaker_clusters.json`): 8 of 10 ICSI clips share participants, 2 AMI clips share one speaker. Is
   clustering on any shared speaker (transitive) the right unit, or would you treat meetings as the unit?
2. **Decision rule 1.6.** A pair is "distinguishable" only if the cluster, stratified-cluster, clip and
   Bonferroni-adjusted 95 % intervals all exclude zero and N1/N2/N3 agree in sign. Too strict, too loose?
3. **Attribution.** Global word alignment (jiwer 3.1.0) with S/D owned by the reference unit and I by the preceding
   unit (Addendum F). Any bias against products that merge or split segments?
4. **Clarification C-2 (YouTube).** Clusters are computed within each comparison set and intervals are not
   interpreted below 5 clusters. Added after the matrix was built and disclosed as post-hoc. Acceptable?
5. **Normalization sensitivity.** N0 historical, N1 Whisper (English / Basic), N2 minimal, N3 format-cleaned.
   Are the N3 cleaning rules (speaker prefixes, inline timestamps, sound tags) complete and neutral?
6. **Repetition screen.** Longest insertion run >= 15 or >= 3 repeated novel 6-grams. Reasonable thresholds?
7. **Duplicate export (D-026).** The TurboScribe Test B export is byte-identical to the public30 export two days
   earlier. Our handling: keep the value, mark the provenance, rest no conclusion on it. Agree?
8. **Post-hoc additions of 2026-12-05** (all labelled post-hoc on the pages, none changes a published score):
   leave-one-cluster-out for public30 (5 of 6 High Accuracy pairs flip sign; the 7 rule-1.6 pairs keep it),
   character error rate next to N1 WER for free tools, and a declared-vs-observed capability table for YouTube.
   Are any of them misleading as presented?
9. **YouTube wave 2 design** (`youtube-tools/PROSPECTIVE_WAVE2_DESIGN.md`, registered, not started; amendment 1
   after `WAVE2_FEASIBILITY_2026-12-05.md`): are single-speaker no-caption videos with sign-flip tests and the Holm
   families F1/F2 enough for the stated question, and is MLS an acceptable non-English source?
10. **Pricing benchmark 1.4.6** (`pricing-limits/`, DOI 10.5281/zenodo.24862598; 1.4.4 to 1.4.6 change wording only): workload model, plan
   attribution (`evidence/attribution_audit.csv`) and the 24-variant robustness grid. LongScribe's own plans are
   modelled from public prices only.

## How to reproduce

- Rebuild the public30 test set byte-exactly from the publishers (Python standard library + ffmpeg):
  `extensions-2026-12/scripts/reconstruct_public30.py` in the public repository; 72/72 artefacts matched in a clean
  venv on 2026-12-03 (`public30/v1.0.0/clean-env-reproduction/verification.json`).
- Score your own runs against the rebuilt references: `reanalyze_public30.py` (pinned `requirements.txt`).
- Free-tools Tests A and C rebuild from FLEURS with the existing manifests and seeds (release
  `free-ai-transcription-benchmark-2026-v1.0.0`).
- Re-check every table: `SHA256SUMS` per release folder, `tests/test_release_integrity.py`, `tests/test_audit_2026_12_05.py`.

What a reviewer cannot do from public material: re-score our product exports (not published because AMI/ICSI meeting
excerpts are embedded in them; we can arrange a verification session that shows exports and hashes).

## What changed since the package was first prepared

- 2026-12-05 audit: free-tools `checksums.sha256` had a wrong `DEVIATIONS.md` digest (fixed); pricing 1.4.3 fixed a
  long-file finding that printed "0 of 22"; every served checksum file and linked download is now tested against the
  served bytes (`tests/test_research_audit_integrity.py` in the site repository).
- `audit-2026-12-05/` in the public repository: capability matrix and leave-one-cluster-out rebuild byte-identically
  from released files (`tests/test_audit_2026_12_05.py`, run in CI); CER cannot be recomputed from public material.
- `.gitattributes` keeps hashed root manifests byte-exact on Windows (autocrlf had changed the public30 manifest
  hash on Windows checkouts).
- Module S (free-tools addendum S) is still collecting until 2027-01-31 and is not scored; its publication tables are
  prepared and tested on synthetic data only.

## Known limitations we already state

- One upload per product configuration: intervals cover speakers and clips, not run-to-run variation.
- Pricing: public list prices on the capture dates only; prices and limits change after capture.
- Free-tools Test A: about 250 words and 8-13 sentences per language; read speech only.
- YouTube study closed early (owner cutoff); 28 unattempted cells; 3 videos shared with LongScribe.
- LongScribe ran on an administrator account in public30 and free-tools; never ranked.
- The 20 % completeness threshold (free-tools) was set after the data (D-019).
- Product versions change; results describe the test dates only.

## Contact and credit

Reviewers are credited only with their consent and only for what they reviewed. Disagreements are published next to
the result they concern, with the original result kept.
