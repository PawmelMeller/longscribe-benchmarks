# External review package (2026-12-03)

Status: **prepared, not sent, no review received.** LongScribe publishes and participates in all three benchmarks.
Nothing on our pages may call them independently reviewed until a reviewer has actually reviewed them and agreed to be
named. Three methodology contacts already made on 2026-12-03 (TranscribeBench, Donato, WhipScribe) are recorded in
`docs/growth/authority-rankings-tracker.csv`; this package is the material to send if any of them replies. Do not
contact them again before a reply, and log every new contact in the tracker.

## What we ask a reviewer to check

1. **Resampling unit (public30, free-tools Test B).** 30 clips grouped into 22 speaker-linked clusters
   (`public30_speaker_clusters.json`): 8 of 10 ICSI clips share participants, 2 AMI clips share one speaker. Is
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

## How to reproduce

- Rebuild the public30 test set byte-exactly from the publishers (Python standard library + ffmpeg):
  `extensions-2026-12/scripts/reconstruct_public30.py` in the public repository; 72/72 artefacts matched in a clean
  venv on 2026-12-03 (`public30/v1.0.0/clean-env-reproduction/verification.json`).
- Score your own runs against the rebuilt references: `reanalyze_public30.py` (pinned `requirements.txt`).
- Free-tools Tests A and C rebuild from FLEURS with the existing manifests and seeds (release
  `free-ai-transcription-benchmark-2026-v1.0.0`).
- Re-check every table: `SHA256SUMS` per release folder, `tests/test_release_integrity.py`.

What a reviewer cannot do from public material: re-score our product exports (not published because AMI/ICSI meeting
excerpts are embedded in them; we can arrange a verification session that shows exports and hashes).

## Known limitations we already state

- One upload per product configuration: intervals cover speakers and clips, not run-to-run variation.
- Free-tools Test A: about 250 words and 8-13 sentences per language; read speech only.
- YouTube study closed early (owner cutoff); 28 unattempted cells; 3 videos shared with LongScribe.
- LongScribe ran on an administrator account in public30 and free-tools; never ranked.
- The 20 % completeness threshold (free-tools) was set after the data (D-019).
- Product versions change; results describe the test dates only.

## Contact and credit

Reviewers are credited only with their consent and only for what they reviewed. Disagreements are published next to
the result they concern, with the original result kept.
