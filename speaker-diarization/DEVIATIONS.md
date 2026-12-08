# Deviations and amendments

Every change to PROTOCOL.md after its first commit (01b4c51, 2026-12-05 21:27 CET) is listed here, with the reason and
what was known when it was made.

## Before the selection run (no window or speaker list had been computed)

- **D-1 (37b9e91, 2026-12-05).** Section 3.4.3: ICSI words without times (about 11% on Bmr011) get times by
  interpolation inside their segment; truncated words are not reference words; the unimplementable "speaker channel
  marked missing" clause of 3.4.4 was removed. Reason: found while reading the annotation format.
- **D-2 (00c62a6, 2026-12-05).** Section 3.3.3-3.3.6 made exact (normal turns 2.5-12 s, interjection indices drawn
  from 2..19, first turn at 0.5 s, file end, noise SNR measured over active-speech samples). Reason: the build script
  needed one unambiguous reading.
- **D-3 (selection run).** Two invocations of `select` crashed in the annotation parsers (AMI attribute order;
  ICSI ids containing commas) before writing any output. Parser fixes only; no rule changed. The first completed run
  is the published `selection.json`.

## After the selection run, before the freeze

- **D-4.** Meeting reference text is written to a private directory; the public data keeps meeting segments without
  text (`reference.public.json`). Reason: SOURCE_LICENCES.md release decision (same as public30). WAV files and
  RTTM are byte-identical to the first build.
- **D-5.** MeetEval could not be built on the Windows machine used for the runs (needs a C++ compiler). cpWER is
  computed locally by the reference implementation in `scripts/sdb_metrics.py`; MeetEval cpWER/tcpWER and
  pyannote.metrics run as the second implementation in the repository's Linux CI on the published C-recording data.
  tcpWER is reported only where CI computed it.

## After the freeze (v1.0.0)

- **D-6 (2026-12-06, protocol v1.1.0). N56-1 withdrawn and replaced by N56-2.** The first scored output on N56-1
  (pyannote community-1, automatic count) had a diarization error rate of 0.92, almost all of it missed speech. On
  inspection the source mix `Btr001.interaction.wav` is digital silence (-72 dBFS) from about 3675 s to its end, while
  the ICSI annotation continues: from 70 s into the 206 s window the audio is silent while the reference marks 124.8 s
  of speech (union over speakers). The reference was
  therefore wrong for this audio, which is the withdrawal condition of section 5. What was known when the decision was
  made: pyannote community-1 (automatic count) outputs on N4-1, C2-1, N56-1, C3-1 and N2-1 (C6-1 running); no other
  product or configuration had run. Changes: rule 3.4.4a (every 10 s block of a chosen window at least -60 dBFS in the source mix) added to
  `build_dataset.py select`; selection re-run with the same seed. N2-1 and N4-1 are chosen before the 5-6 bucket and
  are unchanged; the C recordings do not depend on N selection. All five other WAV files, their RTTM lines and UEM
  lines are byte-identical to v1.0.0. The 5-6 bucket rejected Btr001 3604.02-3810.08 (logged) and chose ICSI Bmr024
  2309.58-2519.46 (5 speakers, coverage 0.79) as N56-2; it takes N56-1's place in the queue. N56-1's reference,
  manifest entry and selection entry are kept in `data/withdrawn/N56-1/`; outputs already produced on it are kept in
  `runs/` and listed in `results/attempts.csv` as withdrawn, never scored. The rule is about signal presence only and
  uses no product output beyond the observation that led to the check.

## D-7 (2026-12-06): interim pilot publication before the consumer-app queue closes

Protocol section 9.1 says results are published only after all `auto` attempts allowed by the queue for a wave are
closed. On 2026-12-06 the three local open-source tools (pyannote community-1, pyannote 3.1, WhisperX; `auto` and
`known_count`, all six recordings) were closed, and consumer apps are blocked by free allowances (TurboScribe
about 2026-12-09, Descript after its reset, Rev January 2027). Decision: publish the closed local-tool results now
as a "pilot / preliminary" release (section 9.5), descriptive only, with no ranking. What 9.1 protects against, a
selective re-run after numbers are seen, does not apply: no local run is repeated, and consumer-app results will be
added as new versions and never replace published ones. The decision was recommended by an external methodology
check and taken after all local scores were known; it changes the timing of publication, not any recording, metric
or run.

## D-8 (2026-12-06): scoring uses reference times rounded to 1 ms

The first CI cross-check (Linux, MeetEval) found 17 of 30 rows where the library DER recomputed from the published
`data/reference.rttm` differed from `results/scores.csv` by up to 2.1e-5 (all on LibriSpeech mixtures, which carry
four-decimal reference times in the private reference; RTTM stores three). Both independent DER implementations agreed
with each other and disagreed with the published number, so the cause was the reference precision, not a metric bug.
Decision: `score.py` rounds reference start and duration to 1 ms, exactly as in `reference.rttm`, so every published
score can be reproduced from the public files. All runs were re-scored; DER and JER changed by at most 3e-5 per
recording (fourth decimal place at most in a macro mean), cpWER and WER are unchanged (text, not times). No tool
output, recording or metric definition changed, and no ranking exists.

## D-9 (recorded 2026-12-07): one consumer tool published before the queue closed

Protocol sections 9.1 and 10 allow early publication only for the `local_open_source` class, and D-7 covered only
those tools. The first release also published Riverside's free tool (`public_free_tool`). Its six `auto` attempts
were all closed before publication and none was repeated, so no selective re-run was possible. The results stay
published; the departure was found in an internal review and is recorded here after the fact.

## D-10 (recorded 2026-12-07): corrections from the internal review

No audio, reference, tool output or metric definition changed, and no DER, JER, cpWER or WER value changed.
- Riverside `run.json` outcome code `completed` -> `completed_no_speaker_labels` (the code section 5 defines).
- Speaker counts are no longer given for output without labels; its cpWER (all words on one speaker, section 5) is
  now shown on the report page with that status.
- The secondary speaker count of section 3 (speakers with at least 5 s) was announced in LIMITATIONS.md but missing
  from the results; added as `n_ref_speakers_5s`.
- Feature matrix: "not stated on the vendor page" had been coded `unavailable` (Rev, Microsoft Clipchamp); it is
  `unknown`. Run counts no longer include the withdrawn N56-1.
- tcpWER is computed by MeetEval in CI for the three controlled recordings only (D-5).
