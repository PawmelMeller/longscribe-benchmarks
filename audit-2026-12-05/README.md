# Post-hoc audit additions, 2026-12-05

Three descriptive additions made during the December 5, 2026 audit of the published reports. None was
pre-registered, none changes a published score, ranking or decision rule, and none uses module S (addendum S of the
free-tools wave, collection open until 2027-01-31) or wave R data. LongScribe designs, funds and publishes these
studies and is one of the products tested: this is not an independent review.

| File | Report | What it is | Rebuild from this repository |
| --- | --- | --- | --- |
| `results/capability-matrix.csv` | YouTube tools | Declared vs observed capabilities per product (24 products, 598 entries, 188 unattempted) | Yes, byte-identical |
| `results/leave-one-cluster-out.csv` | public30 | Paired WER difference after deleting each of 22 speaker-linked clusters | Yes, byte-identical |
| `results/free_tools_cer_2026-12.csv` | Free tools | Character error rate next to N1 WER for Tests A to C | No: product exports are not published (see below) |

## Rebuild

```
python audit-2026-12-05/scripts/youtube_capability_matrix.py youtube-tools/results-v1.0.0/run_matrix.csv \
  youtube-tools/results-v1.0.0/rescore.json youtube-tools/tools_manifest.csv youtube-tools/dataset_manifest.csv \
  youtube-tools/realworld_set.csv capability-matrix.csv
python audit-2026-12-05/scripts/public30_leave_one_cluster_out.py public30/v1.0.0/reanalysis.json \
  public30/v1.0.0/speaker_clusters.json leave-one-cluster-out.csv
```

`tests/test_audit_2026_12_05.py` runs both and compares bytes.

## Capability matrix

"yes (k of n)" means k of n attempted, applicable entries showed the capability; "not tested" means no applicable
entry was attempted; unattempted entries never count. "Language kept" means a complete transcript of a non-English
reference video scored at most 50% N1 WER; it was not measured on unscored functional videos. The declared category
is the vendor claim recorded before testing. A caption extractor returning nothing for a video with no caption track
is expected behavior. A transcript returned for a video with no caption track is not proof that a product ran its own
speech recognition. Not a ranking; columns are not combined.

## Leave-one-cluster-out (public30)

Uses the released per-clip error attribution from the original global alignment; no re-alignment. For each pair the
minimum and maximum difference over the 22 deletions are reported. It does not establish significance.

## Character error rate (free tools)

Character-level Levenshtein distance (spaces count) over the characters of the reference, after N1 (as for WER) or
N2 normalization, sentence units joined with one space (jiwer 3.1.0). Every `wer_N1` in the file equals the
published N1 WER of the same run. `export_sha256` identifies each product export. The exports themselves are not in
this repository (vendor terms and, for Test B, AMI and ICSI excerpts), so CER cannot be recomputed from public
material: it can only be checked against the hashes by someone holding the exports. The script is
`scripts/cer_free_tools.py` (it reads `free-tools/runs*/` run records plus the exports next to them, and the public30
references rebuilt by `extensions-2026-12/scripts/reconstruct_public30.py`).
