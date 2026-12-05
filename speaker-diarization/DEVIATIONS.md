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
