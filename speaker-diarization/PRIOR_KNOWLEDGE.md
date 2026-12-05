# What was known before the protocol freeze

Written 2026-12-05, before any product or open-source tool processed any wave-1 recording.

1. **No wave-1 recording has been processed by any product or tool.** The six WAV files were built on 2026-12-05
   (SHA-256 in `data/dataset_manifest.csv`). Only the pilot file P-1 (different speakers) and stored exports of
   earlier benchmarks (format check only) were used to test the runner and parsers (PILOT.md).
2. **Earlier LongScribe benchmarks** (public30, free-tools incl. wave R and module S, YouTube, pricing) measured word
   error rate, not diarization. Some stored exports from those benchmarks carry speaker labels (Rev, Sonix,
   TurboScribe); none was scored for speaker attribution, and none of their recordings is used here. Free-tools
   module S (11 speakers per file in sequence) is still collecting under embargo until 2027-01-31; its exports have
   not been opened for speaker labels and are not part of this benchmark.
3. **Session and speaker overlap with earlier benchmarks.** Sessions used earlier are excluded
   (`data/excluded_sessions.txt`). Speakers can recur: AMI IS1009a has the same four participants as IS1009b (a
   public30 clip) and IS1009c; ICSI speakers recur across meetings of the same research groups.
4. **Published accuracy figures known to us** (vendor-reported, not reproduced here): pyannote
   speaker-diarization-community-1 DER 17.0% on AMI (IHM), 11.2% on VoxConverse, 20.2% on DIHARD 3, legacy 3.1 18.8% /
   11.2% / 21.4% (model card, no collar, overlap scored). Third-party DER tables exist for APIs (e.g. Argmax OpenBench)
   but not for the consumer apps in this study.
5. **Training-data contamination.** AMI train/dev meetings are used to train open diarization models; we use an AMI
   test meeting only. Whether commercial products trained on AMI, ICSI or LibriSpeech is unknown. LibriSpeech is a
   common ASR training corpus, which favours word recognition on C recordings for every system and can lower WER
   and cpWER there; this does not tell a model who is speaking on our constructed timelines.
6. **LongScribe's own pipeline** uses pyannote and NVIDIA Sortformer models through an internal router. LongScribe
   has internal quality checks on its own customer-like files; none of them used these recordings. Speaker labels
   are a Premium feature in LongScribe; the Free plan does not offer them (pricing FAQ, 2026-12-05).
