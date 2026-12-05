# Pilot (PROTOCOL.md section 12), 2026-12-05

Pilot material never enters any comparison.

1. **P-1** (`data/pilot/P-1.reference.json`): controlled mixture of the three LibriSpeech dev speakers ranked last
   (7641, 1993, 4570), 20% overlapping turn changes, 2 interjections; built by `build_dataset.py pilot`.
2. **Runner, first try:** pyannote community-1 failed (`failed_processing`) because torchcodec could not load FFmpeg
   on the Windows run machine. Fix: the runner passes audio as an in-memory waveform (pyannote's documented input),
   read from the WAV with the standard library. This changes how bytes are read, not the model or its settings.
3. **Runner, second try:** completed in 361 s on CPU. Scored on P-1 only to test the scorer: pyannote.metrics and the
   independent frame-based implementation gave the same DER to 4 decimals (collar 0, overlap scored); the speaker
   count was 4 for 3 reference speakers. These P-1 numbers are not reported as results.
4. **Parser pilot on stored exports from earlier benchmarks** (format check only, no scoring, files not part of this
   benchmark): a paragraph format `Speaker N (mm:ss):` parsed as T2; a trial export with a file-name header, an English
   vendor line and `Speaker N: [hh:mm:ss] text` parsed as T3 with a spurious unlabelled segment; a TurboScribe export
   kept a Polish-language vendor line and an SRT vendor cue. Fixes: `Label: [timestamp]` paragraph header, file-name
   header lines dropped, vendor-line patterns for more languages, vendor cues removed from SRT/VTT. Re-run: T2 with the
   right labels; vendor lines removed. Two synthetic regression tests were added.
5. **Run time estimate:** about 6 minutes of CPU per 3.5-minute recording for pyannote; wave 1 needs about 40
   minutes per pipeline.
