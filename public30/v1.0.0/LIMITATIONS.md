# Limitations: public30 release 1.0.0

1. **Vendor study.** LongScribe designed, ran, scored and published it and is one of the products.
2. **LongScribe ran on its administrator account**, which bypasses plan limits. Its rows are `admin_diagnostic` and
   are not free-plan results. Sonix and the Otter follow-up ran on trials (`existing_trial`).
3. **One upload per configuration.** The 30 clips are one file and one product run. Intervals describe variation over
   speakers and clips, not how a product varies between runs (LongScribe High Accuracy ranged 17.4-30.4 % over six
   runs of the same file, including one run with a repeat bug).
4. **Few independent units.** 22 speaker-linked clusters; ICSI contributes only 3 because 8 of its 10 clips share
   participants. Per-corpus ICSI figures have no meaningful interval.
5. **Post-hoc analysis.** The 1.0.0 methods were written after the 0.9.0 numbers were known (aligned attribution was
   itself added after a cue-boundary artefact was found, Addendum F). They are applied to every run identically and
   frozen before this analysis was run, but they are not a pre-registration.
6. **Public corpora.** LibriSpeech, AMI and ICSI are widely used and may be in the training data of tested models. The
   set is not a guaranteed holdout.
7. **English only; read speech and meetings only.** Nothing is claimed about other languages or domains.
8. **Reference conventions.** Meeting references are publisher NXT words grouped into speaker turns; overlapping
   speech cannot be reproduced exactly by a single-stream transcript, which inflates meeting WER for every product.
9. **Exports are not published.** The meeting recordings involve identifiable people and the compilation has not had
   a personality-rights review, so product transcripts stay private. Others can rebuild the test and score new runs,
   not re-score ours; verification of stored exports can be arranged on request.
10. **Timeline.** Protocol commit `a617f8ec` and dataset freeze `6a304cd2` are in LongScribe's private repository.
11. **Lossy upload.** Every product received the same 48 kbit/s MP3, not the WAV.
12. **Distinguishability is descriptive.** Rule 1.6 is conservative, but with 21 comparisons and correlated clusters it
    is not a formal test; no overall winner is declared. A permutation check added in review (C-3) confirms only 2 of
    the 7 rule-1.6 pairs; percentile bootstraps over 22 clusters are too narrow.
13. **Not distinguishable is not equivalent.** No equivalence margin was set, so no pair is called equivalent.
    Multiplicity is controlled within the 21 first-run pairs, not across the three benchmarks.
