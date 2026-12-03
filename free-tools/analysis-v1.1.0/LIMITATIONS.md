# Limitations: free-tools analysis 1.1.0

- Vendor study; LongScribe results come from an administrator account or from post-freeze Free runs and are never
  ranked.
- One attempt per product and file; free plans and existing accounts (Clipchamp, TurboScribe) as described in D-009
  and D-021.
- Test A: about two minutes and 250-263 reference words per language, read speech only. Intervals are wide; most
  pairs are not distinguishable.
- Sentence-unit intervals assume FLEURS sentences are independent; FLEURS does not publish reliable speaker IDs.
- The 20 % deletion threshold for "complete" was set after the results (D-019).
- Timing: browser and web products are upper bounds from polling; local times are CPU-specific (AMD Ryzen 3 5300U).
- No 120-minute test: about 58 minutes of unique English FLEURS sentences exist and looping is excluded.
- Product exports are not published; third parties cannot re-score our runs.
- D-026: one Test B export cannot be shown to come from a separate run.
- Not distinguishable is not equivalent: no equivalence margin was pre-registered, so no equivalence claim is made.
- Multiplicity is corrected within each test and language, not across the whole benchmark.
- Percentile bootstrap intervals with 8-22 units are too narrow; the permutation check (D-028) is the robustness
  reference. It was added after the results were known.
