# Source licences, rights and what is redistributed

Checked 2026-12-05 against the publishers' pages and the licence files inside the exact archives pinned in
`data/selection.json` (SHA-256).

| Corpus | Exact source | Licence | Used for |
| --- | --- | --- | --- |
| LibriSpeech ASR corpus (OpenSLR SLR12) | `dev-clean.tar.gz`, `dev-other.tar.gz` | CC BY 4.0 (OpenSLR page and `LibriSpeech/LICENSE.TXT` in each archive), (c) 2014 Vassil Panayotov | C recordings (controlled synthetic mixtures of real read speech) and pilot file P-1 |
| AMI Meeting Corpus (University of Edinburgh) | `ami_public_manual_1.6.2.zip` (manual NXT annotations) and `IS1009a.Mix-Headset.wav` | CC BY 4.0 for signals and transcriptions ([licence](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml)); `LICENCE.txt` in the archive | N4-1 |
| ICSI Meeting Corpus (University of Edinburgh distribution) | `ICSI_core_NXT.zip` and `Bed013.interaction.wav`, `Bmr024.interaction.wav`, `Btr001.interaction.wav` (withdrawn N56-1) | CC BY 4.0 for signals and transcriptions ([licence](https://groups.inf.ed.ac.uk/ami/icsi/license.shtml)); `ICSI/LICENCE.txt` in the archive | N2-1, N56-2 (N56-1 withdrawn) |

Considered and not used: VoxConverse (annotations are CC BY 4.0 but the audio comes from YouTube videos whose
rights are not granted by the dataset; we do not treat public availability on YouTube as permission), Multilingual
LibriSpeech (single-speaker read speech; reserved for a separate multilingual module), DIHARD/CALLHOME/Fisher (LDC
licences, not redistributable).

## Uploading to transcription services

CC BY 4.0 permits copying and adapting the material for any purpose, including processing by third-party services.
AMI and ICSI participants consented to recording and distribution for research; the corpora are publicly
distributed by their publisher. Personality and privacy rights of meeting participants are outside the CC BY grant.
We therefore (a) upload only the excerpts listed in the manifest, only to the services in the eligibility matrix,
under accounts that are not used for anything else, and (b) do not redistribute meeting audio or meeting text
ourselves. Services may retain uploaded files under their own terms; this is a stated limitation.

## What this repository redistributes

- C recordings: reconstruction script and SHA-256; reference RTTM and text (LibriSpeech transcripts, CC BY 4.0).
  The WAV files can be rebuilt byte-exactly from the pinned archives (`scripts/build_dataset.py`).
- N recordings: reconstruction script, SHA-256, reference RTTM with anonymous speaker labels (timing only), UEM.
  **No meeting audio and no meeting text** are redistributed; `data/reference.public.json` has `text: null` for N
  segments. Full scoring of text metrics on N recordings needs the public corpus archives (rebuild the private
  reference with `build_dataset.py build --private-out`).
- Product exports: not redistributed (they contain transcribed corpus text and vendor promotional lines). Their
  SHA-256 is in each `run.json`. Local open-source outputs (RTTM, timing and anonymous labels only) are published.

## Attribution

- LibriSpeech ASR corpus, (c) 2014 Vassil Panayotov, OpenSLR SLR12, https://openslr.org/12, CC BY 4.0.
- AMI Meeting Corpus, AMI Consortium, distributed by the University of Edinburgh, https://groups.inf.ed.ac.uk/ami/corpus/, CC BY 4.0.
- ICSI Meeting Corpus, International Computer Science Institute, distributed by the University of Edinburgh,
  https://groups.inf.ed.ac.uk/ami/icsi/, CC BY 4.0.

Changes made: LongScribe selected utterances or excerpts, trimmed and levelled LibriSpeech utterances, placed them on
a timeline (with overlap, level differences or added synthetic pink noise as stated per recording), cut meeting
excerpts at silence points, and converted all audio to 16 kHz mono 16-bit PCM WAV. References were derived from the
publishers' transcripts and word timings as described in PROTOCOL.md section 3.
