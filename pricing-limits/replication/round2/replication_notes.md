# Replication notes (METHODOLOGY.md 1.4.0)

Implemented from METHODOLOGY.md 1.4.0, plans.csv and scenarios.csv only. The section
"Evaluation order and edge rules" settled almost every point. One point was left to
interpretation.

## Remaining interpretation

1. **"Only the first N minutes are transcribed" treated as a per-file duration limit.**
   The rows are Transcribethis.io Free (`max_file_minutes = 5`) and Notta Free (`max_file_minutes = 3`).
   Model §1 and G6 make `max_file_minutes` a published per-file duration gate. The notes for these
   rows say longer files are truncated, not rejected. I applied the column as a strict gate:
   `file_minutes > max_file_minutes` means `excluded`. Treating the files as truncated would give the
   same result, because a workload that is only partly transcribed is not delivered. Notta Free is
   excluded on every workload under G7 anyway, so this choice only affects Transcribethis.io Free.

## Implementation choices that follow directly from the text (not ambiguities)

- These plans are identified by name because no CSV column flags them:
  - Notta Free: no export (G7).
  - Transkriptor Team and Notta Business: seat minimum unpublished (G10).
  - LongScribe Accurate and High Accuracy: separate tiers (Model 6, G15).
  - LongScribe Free + one-time top-up (G3).
- Sanity check only. Nothing was tuned to these numbers. The quoted counts match the output: 309
  `estimate`, 2,488 standard numeric results, and 117 `separate_tier`.
