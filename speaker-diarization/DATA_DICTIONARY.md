# Data dictionary

## data/

- `dataset_manifest.csv/json`: `recording_id` (C2-1 ... N56-2; N56-1 withdrawn, kept in `data/withdrawn/N56-1/`), `type` (C controlled synthetic mixture of real speech,
  N natural meeting excerpt), `bucket` (speaker-count bucket), `n_speakers` (reference speakers with >= 1 word),
  `duration_s`, `speech_s` (union of reference speech), `overlap_s` (time with >= 2 reference speakers),
  `n_ref_words`, `file`, `sha256` (of the 16 kHz mono WAV), `sources` (utterance ids or session/window, speaker map,
  condition profile).
- `reference.rttm`: NIST RTTM, one line per reference speaker segment; speakers are anonymous `spk1..spkN` per
  recording.
- `uem.uem`: scored region per recording (`<rec> 1 <start> <end>`), the whole file.
- `reference.public.json`: segments `{speaker, start, end, text}`; `text` is null for N recordings.
- `reference.public.stm`: STM for C recordings.
- `selection.json`, `selection_log.txt`, `build_log.txt`: the deterministic selection and build records.
- `excluded_sessions.txt`: AMI/ICSI sessions used in earlier LongScribe benchmarks.
- `pilot/P-1.reference.json`: pilot file (never scored in any comparison).

## runs/<product>/<config>/<recording>/attempt-NN/run.json

`product`, `access_class` (free, public_free_tool, existing_trial, paid, local_open_source, public_demo), `config`
(auto, known_count), `settings`, `recording`, `input_file`, `input_sha256`, `started_utc`, `runtime_s`, `outcome`
(PROTOCOL 5), `error`, `export_files` (name -> SHA-256), `tier` (T1-T4), `labels_origin`, `times_origin`,
`software`/plan fields, `repeat_reason`.

## results/

- `attempts.csv`: every attempt: `product, access_class, config, recording, attempt, outcome, input_sha256_ok`.
- `scores.csv`: first scored attempt per product/config/recording. `tier`; `der_c0` (T1, collar 0, overlap scored),
  `der_c025` (collar +/- 0.25 s), `der_nooverlap` (overlap regions excluded), `missed_s`, `false_alarm_s`,
  `confusion_s`, `scored_s` (reference speech seconds); for T2 the same with prefix `der_approx_`; `jer`;
  `der_independent_c0` and `der_check_abs_diff` (frame-based reference implementation, 1 ms frames); `cpwer`,
  `cpwer_errors`, `ref_words`, `wer` (speaker-agnostic), `speaker_attribution_gap` (cpWER - WER);
  `n_ref_speakers`, `n_hyp_speakers`, `count_error` (hyp - ref), `label_coverage`.
- `summary.csv`: per product/class/config/tier: `recordings_scored`, `attempted`, `completed`, `completion_rate`
  (completed / 6), `<metric>_macro` (mean over recordings), `<metric>_boot95_lo/hi` (percentile bootstrap over
  recordings, 10,000 resamples, descriptive), `<metric>_n`, `der_c0_micro` (pooled errors / pooled speech),
  `cpwer_micro`, `count_exact_rate`, `count_mae`, `overcount`, `undercount`.
- `crosscheck.csv` (CI): published vs pyannote.metrics vs reference-implementation DER, MeetEval cpWER error counts,
  MeetEval tcpWER (collar 5 s).

## Feature matrix (`feature_matrix.csv`)

One row per product x field: `value`, `status` (observed, vendor_claim, unavailable, unknown, not_tested), `evidence`
(file, URL or run id), `checked`.

## Research (`research/`)

- `geo_prompt_matrix.csv`: `prompt_id, prompt, intent, business_potential` (qualitative, no volume data),
  `evidence_needed, report_section, existing_longscribe_page, cannibalization_risk, monitoring_set_v1`.
